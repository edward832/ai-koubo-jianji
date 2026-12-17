#!/usr/bin/env python3
"""按逐字稿节拍直接从镜头卡库选卡，生成分镜草案（不画关键帧；路线 2.2 全用它，路线 2.3 用它补整屏以外的点）。
用法：20-工具/py 20-工具/B-roll/选卡.py <项目目录> [--保留 已有草案.json]（--保留：先放进这些点（如 AI 画好关键帧的整屏），再在空档里自动选卡）
读：03-B_roll/草稿时间/字级.json、字幕.json；10-地基/镜头卡库.json；10-地基/素材库/5-真实页面
写：03-B_roll/分镜工程/分镜草案.json（之后照常跑 定卡点.py）、03-B_roll/分镜工程/选卡理由.md
规矩：卡点词就是触发它的那个词（误差 0）；一个节拍一张卡；点与点间隔 ≥6 秒；关键词弹出全片 ≤3 次；密度不超过 40%。
"""
import json, os, re, sys
proj = sys.argv[1]
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
LIB = json.load(open(os.path.join(ROOT, "10-地基/镜头卡库.json")))
STD = json.load(open(os.path.join(ROOT, "10-地基/B-roll标准.json")))
chars = json.load(open(os.path.join(proj, "03-B_roll/草稿时间/字级.json")))
subs = json.load(open(os.path.join(proj, "03-B_roll/草稿时间/字幕.json")))
full = "".join(c[2] for c in chars); T = [c[0] for c in chars]; total = chars[-1][1]
keepf = sys.argv[sys.argv.index("--保留") + 1] if "--保留" in sys.argv else None
R = LIB["节奏"]; why = []

def at(i): return T[i]
import jieba; jieba.setLogLevel(60)
def word_after(i, n=6):   # i 之后的短语：去掉开头的「呢/就是/是」，按词边界截到 ≤n 字
    s = re.sub(r"^(呢|就是|是|啊|这个|那个|他|它)+", "", full[i:i + 20]); out = ""
    for tok in jieba.cut(s):
        if len(out) + len(tok) > n: break
        out += tok
    return re.sub(r"[呢啊吧了的吗嘛呀哈哎呃嗯]+$", "", out)
CN = dict(zip("零一二两三四五六七八九", "0122345678 9".replace(" ", "")))
CN.update({"零": "0", "一": "1", "二": "2", "两": "2", "三": "3", "四": "4", "五": "5", "六": "6", "七": "7", "八": "8", "九": "9"})
def cn2(s):   # 中文数字转显示用的阿拉伯写法：三四万→3–4万，二十多→20多，一万五千→1.5万
    s = re.sub(r"一万五千?", "1.5万", s)
    s = re.sub(r"([一二两三四五六七八九])([一二两三四五六七八九])十", lambda m: CN[m[1]] + "0–" + CN[m[2]] + "0", s)
    s = re.sub(r"([一二两三四五六七八九])([一二两三四五六七八九])", lambda m: CN[m[1]] + "–" + CN[m[2]], s)
    s = re.sub(r"([一二两三四五六七八九])十", lambda m: CN[m[1]] + "0", s); s = re.sub(r"^十", "10", s)
    s = re.sub(r"([一二两三四五六七八九])百", lambda m: CN[m[1]] + "00", s)
    return "".join(CN.get(ch, ch) for ch in s)

cands = []   # (优先级, 起秒, 止秒, 草案点, 理由)
pri = {k: i for i, k in enumerate(LIB["优先级"])}
def add(kind, beats, point, reason):
    t0 = beats[0][1] - R["提前进场秒"]; t1 = beats[-1][1] + R["最后一拍后秒"]
    send = next((s_[1] for s_ in subs if s_[0] <= beats[-1][1] < s_[1]), t1)
    nxt = [s_ for s_ in subs if s_[0] >= send - 0.01][:1]          # 句子没说完就盖到下一句末（talkcraft：说完就让位）
    t1 = max(t1, (nxt[0][1] if nxt and nxt[0][0] - send < 0.4 else send) + 0.5)
    lo, hi = LIB["卡"][kind if kind in LIB["卡"] else "学校名卡"]["时长"]
    if t1 - t0 < lo: t1 = t0 + lo
    if t1 - t0 > hi: t1 = t0 + hi
    if t1 - beats[-1][1] < R["镜尾保护秒"]: return
    point.update({"卡点": [[w, round(max(0, t - 0.5), 2)] for w, t in beats], "止后": round(t1 - beats[-1][1], 2), "起前": R["提前进场秒"]})
    cands.append((pri.get(kind, pri["学校官网"]), t0, t1, point, reason))

# 学校
schools = LIB["学校"]; done_sch = {}
for sch, info in schools.items():
    for m in re.finditer(re.escape(sch), full):
        i = m.start(); line = next((s for s in subs if s[0] <= at(i) + 0.01 < s[1]), None)
        if not line or not line[2].startswith(sch): continue
        feats = []
        for fw in LIB["特色词"]:
            k = full.find(fw, i + len(sch), i + 120)
            if k > 0 and at(k) - at(i) < 11: feats.append((fw, at(k)))
        feats = sorted(feats, key=lambda x: x[1])[:3]
        if not feats: continue
        best = done_sch.get(sch)
        if best and len(best[1]) >= len(feats): continue        # 同一所学校只要特色词最多的那一段
        done_sch[sch] = (i, feats)
for sch, (i, feats) in done_sch.items():
        info = schools[sch]
        beats = [(sch, at(i))] + feats
        if info.get("截图"):
            pt = {"title": f"{sch} 官网", "form": "模糊底", "variant": "长页慢滚", "模板": "PageScroll",
                  "参数": {"src": info["截图"], "texH": info["texH"], "t0": sch, "keys": [{"t": 0, "y": 676}] + ([{"t": feats[0][0], "y": min(info["texH"] - 700, int(info["texH"] * 0.55))}] if feats else []),
                          "labels": [{"text": sch, "t": sch, "serif": True, "tone": "gold"}] + [{"text": fw, "t": fw} for fw, _ in feats]}}
            add("学校官网", beats, pt, f"字幕行以「{sch}」开头，有官网截图 → 长页慢滚；特色词：{'、'.join(f for f, _ in feats) or '无'}")
        else:
            items = [{"k": "mark", "x": 80, "y": 450, "t": sch, "text": sch, "size": 120, "serif": True}] + [{"k": "sticker", "x": 80, "y": 620 + 140 * j, "t": fw, "text": fw, "tone": "white", "size": 62} for j, (fw, _) in enumerate(feats)]
            add("学校名卡", beats, {"title": f"{sch} 名卡", "form": "全透明", "variant": "标签贴纸", "模板": "Callouts", "参数": {"items": items}}, f"字幕行以「{sch}」开头，没有官网截图（{sch} 被拦）→ 校名 + 特色词贴纸")
# 学校叠卡：「三所」后 10 秒内说到 ≥2 所
for m in re.finditer(r"三所|这三个", full):
    i = m.start(); seen = []
    for sch in schools:
        k = full.find(sch, i, i + 60)
        if k > 0 and at(k) - at(i) < 10: seen.append((sch, at(k)))
    if len(seen) >= 2:
        seen.sort(key=lambda x: x[1]); beats = [(m.group(), at(i))] + seen
        cards = [{"t": s, "name": s, **({"src": schools[s]["截图"], "texH": schools[s]["texH"], "y": 0} if schools[s].get("截图") else {})} for s, _ in seen]
        add("学校叠卡", beats, {"title": "三所学校", "form": "模糊底", "variant": "多页叠卡", "模板": "PageStack", "参数": {"kicker": {"text": "这次来的学校", "t": m.group()}, "cards": cards}}, f"「{m.group()}」后 10 秒内说到 {len(seen)} 所学校 → 官网叠卡")
# 数字（带单位）
UNIT = r"(?:多?万?美金|美元|多万|万|分(?!钟)|个床位|个申请|多万粉丝|万粉丝|届|多年|年级)"
NUM = r"[0-9零一二两三四五六七八九十百千]{1,5}"
used = set()
for m in re.finditer(NUM + UNIT, full):
    raw = m.group(); disp = cn2(raw)
    if disp in used or not re.search(r"\d", disp) or raw in ("一个", "一年"): continue
    used.add(disp); i = m.start()
    kick = re.sub(r"^[，。呢啊吧就是那这个]+", "", full[max(0, i - 6):i])
    add("数字", [(raw, at(i))], {"title": f"数字 {disp}", "form": "模糊底", "variant": "大数字", "模板": "BigNumber",
        "参数": {"kicker": {"text": kick, "t": raw}, "steps": [{"text": disp, "t": raw}]}}, f"带单位的数「{raw}」→ 大数字")
# 列举
for m in re.finditer(r"第([一二三])(?!次|批|天|届|手)(?:个|呢|方面)?", full):
    i = m.start(); kw = word_after(m.end(), 6)
    if len(kw) < 2: continue
    n = "①②③"["一二三".index(m.group(1))]
    add("列举", [(m.group(), at(i))], {"title": f"列举 {n}{kw}", "form": "全透明", "variant": "标签贴纸", "模板": "Callouts",
        "参数": {"items": [{"k": "sticker", "x": 80, "y": 470, "t": m.group(), "text": f"{n} {kw}", "tone": "gold", "size": 64}]}}, f"「{m.group()}」→ 列举贴纸「{n} {kw}」")
# 人物
for name, disp in LIB["人物"].items():
    k = full.lower().find(name.lower())
    if k < 0: continue
    add("人物", [(full[k:k + len(name)], at(k))], {"title": f"人物 {disp}", "form": "全透明", "variant": "小人头像+气泡", "模板": "Callouts",
        "参数": {"items": [{"k": "avatar", "x": 80, "y": 450, "t": full[k:k + len(name)], "size": 140, "tone": "gold"}, {"k": "mark", "x": 240, "y": 480, "t": full[k:k + len(name)], "text": disp, "size": 80, "serif": True}]}}, f"人物「{name}」第一次出现 → 头像 + 名字")
# 关键词（全片 ≤3）
nk = 0
for kw in LIB["关键词"]:
    k = full.find(kw)
    if k < 0 or nk >= 3: continue
    nk += 1
    add("关键词", [(kw, at(k))], {"title": f"关键词 {kw}", "form": "全透明", "variant": "标签贴纸", "模板": "Callouts",
        "参数": {"items": [{"k": "sticker", "x": 540, "y": 1110, "t": kw, "text": kw, "tone": "gold", "size": 76, "center": True, "rot": -2}]}}, f"关键词「{kw}」第一次出现 → 胸前弹出（全片第 {nk} 次）")
# 号召
for m in re.finditer(r"留言六六六|留言666", full):
    i = m.start()
    add("号召", [("留言", at(i))], {"title": "报名号召", "form": "全透明", "variant": "标签贴纸", "模板": "Callouts",
        "参数": {"items": [{"k": "sticker", "x": 540, "y": 1110, "t": "留言", "text": "留言 666", "tone": "gold", "size": 84, "center": True, "rot": -2}]}}, "号召 → 只写「留言 666」（不画指向按钮的箭头）")

# 选：先放保留的点，再按优先级放候选；和已选的点间隔 ≥6 秒，密度不超过上限
chosen = []
if keepf:
    for p in json.load(open(keepf)):
        bt, prev = [], 0               # 和 定卡点.py 一样按顺序找卡点词，得到真实起止
        for w, after in p["卡点"]:
            k = full.find(w); 
            while k >= 0 and at(k) < max(after, prev): k = full.find(w, k + 1)
            if k >= 0: prev = at(k); bt.append(prev)
        t0 = bt[0] - p.get("起前", 0.3); t1 = bt[-1] + p.get("止后", 1.5)
        chosen.append((-1, t0, t1, p, "AI 画关键帧的整屏（保留）"))
gap = R["间隔最低秒"]
for c in sorted(cands, key=lambda x: (x[0], x[1])):
    if any(not (c[2] + gap <= o[1] or c[1] >= o[2] + gap) for o in chosen): continue
    if (sum(o[2] - o[1] for o in chosen) + c[2] - c[1]) / total > R["密度上限"]: continue
    chosen.append(c)
chosen.sort(key=lambda x: x[1])
out = [c[3] for c in chosen]
os.makedirs(os.path.join(proj, "03-B_roll/分镜工程"), exist_ok=True)
DF = os.path.join(proj, "03-B_roll/分镜工程/分镜草案.json")
if os.path.exists(DF):   # 已有草案（可能是人工写的）先留底，不直接覆盖
    import time; old = DF.replace(".json", time.strftime("_旧_%m%d%H%M%S.json")); os.replace(DF, old); print("原来的分镜草案留底：", old)
json.dump(out, open(DF, "w"), ensure_ascii=False, indent=1)
dens = sum(c[2] - c[1] for c in chosen) / total
with open(os.path.join(proj, "03-B_roll/分镜工程/选卡理由.md"), "w") as fh:
    fh.write(f"# 选卡理由（自动，选卡.py）\n\n候选 {len(cands)} 张，选中 {len(chosen)} 张，密度 {dens:.0%}\n\n" + "\n".join(f"- {c[1]:.1f}s {c[3]['title']}（{c[3]['form']}）：{c[4]}" for c in chosen) + "\n")
print(f"候选 {len(cands)}，选中 {len(chosen)}，密度 {dens:.0%}")
