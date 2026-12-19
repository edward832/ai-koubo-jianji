#!/usr/bin/env python3
"""复听：把项目指定的现行成片用 Paraformer 和 whisper 各识别一遍，和字幕逐字比，查吞字、剪口吃字、字幕错字。
两个模型都听出同一处差异 → 「要看」（多半是真问题：吞字或字幕写错）；单模型的否定、数字、限定词差异也优先复听。
用法：<venv python> 复听.py <项目目录>...   报告写 06-成片/复听报告.md，并打印「要看」的条目
依赖：项目 02-A_roll/字幕预演.txt（建草稿.py --只看字幕 生成）；识别用 20-工具/转写/listen.py。
"""
import difflib, glob, json, os, re, subprocess, sys, tempfile
LISTEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../转写/listen.py")
norm = lambda s: re.sub(r"[^\w]", "", s.lower())
FILL = set("嗯呃额啊哦哎吧呢的了")
def diffs(exp, heard):
    a, b = norm(exp), norm(heard); out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal" or set(a[i1:i2] + b[j1:j2]) <= FILL: continue
        out.append({"位置": i1, "字幕": a[i1:i2], "听到": b[j1:j2], "上下文": a[max(0, i1 - 6):i1] + "[" + a[i1:i2] + "]" + a[i2:i2 + 6]})
    return out, difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../项目")); import 步骤
import 当前版本 as active


def triage(res):
    first = res["paraformer"][0]
    if "whisper" not in res:
        return [("paraformer", d) for d in first], []
    second = res["whisper"][0]
    review, other = [], []
    for engine, dif, peers in (("paraformer", first, second), ("whisper", second, first)):
        for d in dif:
            both = any(abs(d["位置"] - e["位置"]) <= 2 for e in peers)
            urgent = both or active.sensitive(d["字幕"] + d["听到"])
            (review if urgent else other).append((engine, d))
    return review, other

def listen(proj):
    proj = 步骤.find(proj)
    pj = active.load(os.path.join(proj, "项目.json"))
    v = active.video(proj, pj)
    exp = "".join(active.captions(proj, pj))
    res = {}
    for e in ("paraformer", "whisper"):
        with tempfile.TemporaryDirectory() as t:
            r = subprocess.run([sys.executable, LISTEN, str(v), t, "--engine", e], capture_output=True, text=True)
            if not os.path.exists(os.path.join(t, "字级.json")):
                if e == "paraformer": sys.exit(f"复听失败（paraformer）：{r.stderr[-400:]}")
                print(f"第二个模型（{e}）没跑成，这次只用一个模型复听：{(r.stderr.strip().splitlines() or ['原因不明'])[-1][:200]}"); continue   # 多半是模型没下下来
            heard = "".join(w["w"] for w in json.load(open(os.path.join(t, "字级.json")))["words"])
        res[e] = diffs(exp, heard)
    review, other = triage(res)
    def fmt(pair):
        engine, d = pair
        return f"- [{engine}] 字幕「{d['上下文']}」 听到「{d['听到']}」"
    lines = [f"# 复听报告 · {v.name}", "", "，".join(f"{e} {r[1]:.3f}" for e, r in res.items())]
    if len(res) == 1: lines.append("本次仅一个模型可用，交付时说明并逐项复听。")
    lines += ["", f"## 要看（含两模型共同提示及单模型关键差异，共 {len(review)} 条模型记录）",
              *map(fmt, review), "", "## 其他单模型差异", *map(fmt, other)]
    with open(os.path.join(proj, "06-成片/复听报告.md"), "w") as f:
        f.write("\n".join(lines))
    print(f"== {v.name}：要看 {len(review)} 条模型记录")
    for pair in review: print(fmt(pair))


if __name__ == "__main__":
    for proj in sys.argv[1:]:
        listen(proj)
