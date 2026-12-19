#!/usr/bin/env python3
"""自动粗剪（A roll 剪辑单），规则见 .claude/skills/口播剪辑-粗剪：不改顺序、不剪碎；
1) 片头：只认开头独立口令；对谈由选段稿定界。
2) 片尾：最后一句正文后 0.3 秒收；结尾停顿 ≥1.5 秒后剩下的短话（≤6 字，如「怎么样」）算无关话，剪掉。
3) 中间：停顿 ≥1.2 秒处断开，两边各留 0.15 秒（停顿压短）。
4) 说错重来：紧挨着重复的词组（2–10 字，两遍之间停顿 <0.5 秒，如「招生官招生官」）删掉前一遍；停顿 ≥0.5 秒算新的一句，不删。
6) AI 复核口误：02-A_roll/口误.json 里列出的片段删掉（模型读逐字稿判断，规则见粗剪 Skill）。
7) 剪点规矩（10-地基「剪点」）：删一处说错，两头剪口都要落在 ≥0.4 秒停顿里，做不到就不删；段落前留 50ms、后留 80ms 但不越过相邻停顿的一半；每个剪口 30ms 淡入淡出（写进方案，预览合成照做）。加 --不用剪点规矩 恢复 v2.0 做法。
5) 语速：统计保留部分的字/分钟，建议倍速 = 350 ÷ 语速，向上取到 0.05；语速低于 350 时不低于 1.1，上限 1.3。
用法：python3 自动粗剪.py <项目目录> [原素材路径]
输出：02-A_roll/A_roll方案.json；每条判断写进 02-A_roll/粗剪理由.md
"""
import json, os, re, sys
proj = sys.argv[1]
pj = json.load(open(os.path.join(proj, "项目.json")))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../项目"))
import 当前版本 as active
dialogue = active.conversation(pj) or "--对谈" in sys.argv
src = next((x for x in sys.argv[2:] if not x.startswith("--")), pj["原素材"][0]["路径"])
W = json.load(open(os.path.join(proj, "01-预处理/转写/字级.json")))["words"]
dur_src = max(w["e"] for w in W)
CUES = ["开始", "好了", "OK", "ok", "三二一", "来吧"]
log = []
text = "".join(w["w"] for w in W)
# 字符 → 词序号
c2w = []
for i, w in enumerate(W): c2w += [i] * len(w["w"])
# 1 片头
start_i = 0
for cue in ([] if dialogue else CUES):
    k = text.find(cue)
    if k == 0 and len(cue) < len(text):
        j = c2w[k + len(cue) - 1] + 1
        if j >= len(W) or c2w[len(cue)] != j or W[j]['s'] - W[j-1]['e'] < .4:
            continue
        while j < len(W) and W[j]["w"] in "嗯啊呃额":
            j += 1
        if j == len(W): continue
        start_i = j; log.append(f"片头：找到开拍口令「{cue}」（{W[c2w[k]]['s']:.1f}s），从「{W[j]['w']}」{W[j]['s']:.2f}s 起刀"); break
else:
    log.append("片头：没找到开拍口令，从第一个字起")
# 0 人/模型指定（02-A_roll/片头片尾.json：{"起":{"时间":"分:秒","词":"…"},"止":{"时间":"分:秒","词":"…"}}，）：自动规则判断不了的开场白、片尾告别语
def find_at(tm, sub):
    if not sub: return None
    t0 = 0.0
    for part in tm.split(":"): t0 = 60*t0 + float(part)
    hits = [(abs(W[c2w[m.start()]]['s']-t0), m.start())
            for m in re.finditer(re.escape(sub), text)]
    return min(hits)[1] if hits and min(hits)[0] <= 1.5 else None
HE = os.path.join(proj, "02-A_roll/片头片尾.json"); he = json.load(open(HE)) if os.path.exists(HE) else {}
if he.get("起"):
    k = find_at(he["起"]["时间"], he["起"]["词"])
    if k is None: sys.exit("指定起点在时间附近未找到，请复核原声时间和词")
    if k is not None: start_i = c2w[k]; log.append(f"片头（片头片尾.json 指定）：从「{he['起']['词']}」{W[start_i]['s']:.2f}s 起刀；理由：{he['起'].get('理由','')}")
# 2 片尾
end_i = len(W) - 1
for j in range(len(W) - 1, max(0, len(W) - 40), -1):
    gap = W[j]["s"] - W[j - 1]["e"]
    if not dialogue and gap >= 1.5 and len(W) - j <= 6 and not active.sensitive("".join(w["w"] for w in W[j:])):
        log.append(f"片尾：{W[j-1]['e']:.2f}s 后停顿 {gap:.1f}s，剩下「{''.join(w['w'] for w in W[j:])}」算无关话，剪掉")
        end_i = j - 1; break
if he.get("止"):
    k = find_at(he["止"]["时间"], he["止"]["词"])
    if k is None: sys.exit("指定止点在时间附近未找到，请复核原声时间和词")
    if k is not None: end_i = c2w[k + len(he["止"]["词"]) - 1]; log.append(f"片尾（片头片尾.json 指定）：到「{he['止']['词']}」{W[end_i]['e']:.2f}s 收；理由：{he['止'].get('理由','')}")
# 02-A_roll/保留.json：[{时间, 留, 理由}]，这些地方是有意的重复（如「一包一包」「一步一步」），不按说错重来删
protect = set()
KP2 = os.path.join(proj, "02-A_roll/保留.json")
for it in (json.load(open(KP2)) if os.path.exists(KP2) else []):
    k = find_at(it["时间"], it["留"])
    if k is None: log.append(f"保留没找到：{it['时间']}「{it['留']}」"); continue
    protect |= set(c2w[k:k + len(it["留"])])
# 4 说错重来
drop = set()
for n in ([] if dialogue else range(10, 1, -1)):
    for k in range(len(text) - 2 * n):
        if text[k:k + n] == text[k + n:k + 2 * n] and not re.fullmatch(r"(.)\1*", text[k:k + n]):
            ids = set(c2w[k:k + n])
            if ids & drop or set(c2w[k:k+2*n]) & protect or active.sensitive(text[k:k+n]): continue
            if c2w[k] < start_i or c2w[k] > end_i: continue
            gap = W[c2w[k + n]]["s"] - W[c2w[k + n - 1]]["e"]
            if gap >= 0.5: continue   # 两遍之间停顿明显，是新的一句（如「…还有一个大捷径。大捷径呢…」），不是说错重来
            drop |= ids
            log.append(f"说错重来：{W[c2w[k]]['s']:.2f}s「{text[k:k+n]}」重复，删前一遍")
# 6 AI 复核出的口误（02-A_roll/口误.json：[{时间:"分:秒", 删:"原文子串", 理由}]，由粗剪 Skill 让模型读逐字稿判断；有就用）
kp = os.path.join(proj, "02-A_roll/口误.json"); subhide = []
if os.path.exists(kp):
    for it in json.load(open(kp)):
        hit = find_at(it["时间"], it["删"])
        if hit is None: log.append(f"口误没找到：{it['时间']}「{it['删']}」"); continue
        ids = set(c2w[hit:hit + len(it["删"])])
        if ids & protect or active.sensitive(it["删"]) or "".join(W[j]["w"] for j in sorted(ids)) != it["删"]:
            log.append(f"保留待复听：{it['时间']}「{it['删']}」涉及保护词或只命中词的一部分")
            continue
        if min(ids) <= start_i or max(ids) >= end_i: continue
        if len(it["删"]) < 2:   # 画面不剪（避免频繁跳切），字幕里不显示这个字（如「招招生官」→「招生官」）
            subhide.append({"s": W[c2w[hit]]["s"], "w": it["删"]}); log.append(f"口误只有 1 个字，画面不剪、字幕不显示：{it['时间']}「{it['删']}」"); continue
        drop |= ids; log.append(f"口误（{it.get('理由','')}）：{W[c2w[hit]]['s']:.2f}s「{it['删']}」")
# 7 剪点规矩（10-地基/B-roll标准.json「剪点」，参考 video-use）
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
CUT = json.load(open(os.path.join(ROOT, "10-地基/B-roll标准.json"))).get("剪点") if "--不用剪点规矩" not in sys.argv else None
MODE = ("严格" if "--严格" in sys.argv else CUT.get("模式", "放行+标记")) if CUT else None
DB = None
if CUT:   # 实测音量：16k 单声道，10ms 一帧（缓存在 01-预处理/音频16k.raw，不进 git）
    import numpy as np, subprocess
    raw = os.path.join(proj, "01-预处理/音频16k.raw")
    if not os.path.exists(raw): subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", "16000", "-f", "s16le", raw], check=True)
    x = np.fromfile(raw, dtype=np.int16).astype(np.float32) / 32768; nfr = len(x) // 160
    DB = 20 * np.log10(np.sqrt((x[:nfr * 160].reshape(nfr, 160) ** 2).mean(1) + 1e-12))
    fl, sp_ = np.percentile(DB, 10), np.percentile(DB, 70); THR = fl + 0.35 * (sp_ - fl)
def quiet_len(t0, t1):   # [t0,t1] 里最长的安静段（秒）
    a_, b_ = max(0, int(t0 * 100)), min(len(DB), int(t1 * 100) + 1); best = cur = 0
    for v in DB[a_:b_] < THR: cur = cur + 1 if v else 0; best = max(best, cur)
    return best / 100
def quietest(t0, t1):    # [t0,t1] 里最安静的 10ms 帧的中点
    a_, b_ = max(0, int(t0 * 100)), max(int(t0 * 100) + 1, min(len(DB), int(t1 * 100) + 1))
    return (a_ + int(np.argmin(DB[a_:b_]))) / 100 + 0.005
if CUT:
    runs, cur_ = [], []
    for i in sorted(x for x in drop if start_i < x < end_i):
        if cur_ and i != cur_[-1] + 1: runs.append(cur_); cur_ = []
        cur_.append(i)
    if cur_: runs.append(cur_)
    for r in runs:
        a_, b_ = r[0], r[-1]
        gl = quiet_len(W[a_ - 1]["e"] - 0.12, W[a_]["s"] + 0.12); gr = quiet_len(W[b_]["e"] - 0.12, W[b_ + 1]["s"] + 0.12)
        txt_ = "".join(W[i]["w"] for i in r)
        if min(gl, gr) >= CUT["停顿下限秒"]: continue
        if MODE == "严格":
            drop -= set(r); log.append(f"剪点规矩（严格）：{W[a_]['s']:.2f}s「{txt_}」两头实测停顿 {gl:.2f}/{gr:.2f} 秒，不够 {CUT['停顿下限秒']} 秒，不删")
        else:
            log.append(f"剪点可疑（照剪，请听一下）：{W[a_]['s']:.2f}s「{txt_}」两头实测停顿 {gl:.2f}/{gr:.2f} 秒")
keep = [i for i in range(start_i, end_i + 1) if i not in drop]
# 3 按停顿和删除处断开
if not keep: sys.exit("没有可用的顺序片段，请核对首尾时间")
segs = []; cur = [keep[0]]
for a, b in zip(keep, keep[1:]):
    if b != a + 1 or (not dialogue and W[b]["s"] - W[a]["e"] >= 1.2):
        segs.append(cur); cur = [b]
    else:
        cur.append(b)
segs.append(cur)
out = []; t = 0.0
for n, sg in enumerate(segs, 1):
    if CUT:   # 剪口放在实测最安静的点：字边界 ±0.04 秒里找；停顿够长的地方前留 50ms、后留 80ms，都不越过停顿的一半
        w_ = CUT["找点窗口秒"]; f0, f1 = sg[0], sg[-1]
        pre_gap = W[f0]["s"] - W[f0 - 1]["e"] if f0 > 0 else 9; post_gap = W[f1 + 1]["s"] - W[f1]["e"] if f1 + 1 < len(W) else 9
        if pre_gap >= 2 * CUT["前留秒"]: s = W[f0]["s"] - min(CUT["前留秒"], pre_gap / 2)
        else: s = quietest(W[f0]["s"] - pre_gap / 2 - w_ / 2, W[f0]["s"] + min(w_, (W[f0]["e"] - W[f0]["s"]) / 4))
        if n == len(segs): e = W[f1]["e"] + 0.3
        elif post_gap >= 2 * CUT["后留秒"]: e = W[f1]["e"] + min(CUT["后留秒"], post_gap / 2)
        else: e = quietest(W[f1]["e"] - min(w_, (W[f1]["e"] - W[f1]["s"]) / 4), W[f1]["e"] + post_gap / 2 + w_ / 2)
        s = max(0, s); e = min(dur_src, e)
    else:
        s = max(0, W[sg[0]]["s"] - (0.1 if n == 1 else 0.15)); e = min(dur_src, W[sg[-1]]["e"] + (0.3 if n == len(segs) else 0.15))
    out.append({"id": f"A{n:03d}", "源文件": src, "s": round(s, 3), "e": round(e, 3), "t0": round(t, 3), "t1": round(t + e - s, 3)}); t += e - s
chars = sum(len(W[i]["w"]) for i in keep); rate = chars / (t / 60)
import math
spd = min(1.3, max(1.1 if rate < 350 else 1.0, math.ceil(round((350 / rate) / 0.05, 3)) * 0.05))  # 常规口播 1.1–1.2 倍，向上取到 0.05
spd = 1.0 if dialogue else round(spd, 2)
plan = {"版本": "自动粗剪 v1", "规则": "不改顺序；片头从开拍口令后第一句起；片尾剪无关话；停顿 ≥1.2 秒压短；说错重来删前一遍",
        "来源": "20-工具/A_roll/自动粗剪.py", "原片时长秒": round(dur_src, 2), "成片时长秒": round(t, 2), "语速字每分": round(rate), "建议倍速": spd, "片段": out, "字幕不显示": subhide, "淡入淡出秒": CUT["淡入淡出秒"] if CUT else 0, "剪点规矩": MODE or "无"}
os.makedirs(os.path.join(proj, "02-A_roll"), exist_ok=True)
if dialogue:
    plan["规则"] = "按指定边界保留问答、停顿和重复，原速。口误只按人工复核表处理。"
preview = dialogue or os.path.exists(os.path.join(proj, "02-A_roll/A_roll方案.json"))
dst = "自动初筛.json" if preview else "A_roll方案.json"
reason = "自动初筛说明.md" if preview else "粗剪理由.md"
if preview: print("候选写入自动初筛.json，未更改现行 A_roll方案.json")
json.dump(plan, open(os.path.join(proj, "02-A_roll", dst), "w"), ensure_ascii=False, indent=1)
open(os.path.join(proj, "02-A_roll", reason), "w").write("# 自动粗剪理由\n\n" + "\n".join(f"- {l}" for l in log) + f"\n- 共 {len(out)} 段，成片（1 倍速）{t:.1f} 秒，语速 {rate:.0f} 字/分，建议倍速 {spd}\n")
print(f"{len(out)} 段，{t:.1f} 秒，语速 {rate:.0f} 字/分，建议 {spd} 倍"); print("\n".join(log))
