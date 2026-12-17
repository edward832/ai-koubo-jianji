#!/usr/bin/env python3
"""复听：把最新预览成片用 Paraformer 和 whisper 各识别一遍，和字幕逐字比，查吞字、剪口吃字、字幕错字。
两个模型都听出同一处差异 → 「要看」（多半是真问题：吞字或字幕写错）；只有一个模型听出 → 「可忽略」（多半是识别误差）。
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
for proj in sys.argv[1:]:
    proj = os.path.abspath(proj); v = sorted(glob.glob(os.path.join(proj, "06-成片/*_预览.mp4")))
    if not v: print(f"{proj}：没有预览成片"); continue
    exp = open(os.path.join(proj, "02-A_roll/字幕预演.txt")).read().replace("\n", "")
    res = {}
    for e in ("paraformer", "whisper"):
        with tempfile.TemporaryDirectory() as t:
            subprocess.run([sys.executable, LISTEN, v[-1], t, "--engine", e], capture_output=True)
            heard = "".join(w["w"] for w in json.load(open(os.path.join(t, "字级.json")))["words"])
        res[e] = diffs(exp, heard)
    P, Wh = res["paraformer"][0], res["whisper"][0]
    both = [d for d in P if any(abs(d["位置"] - x["位置"]) <= 2 for x in Wh)]
    lines = [f"# 复听报告：{os.path.basename(v[-1])}", "", f"相似度：Paraformer {res['paraformer'][1]:.3f}，whisper {res['whisper'][1]:.3f}", "",
             f"## 要看（两个模型都听出差异，{len(both)} 处）", *[f"- 字幕「{d['上下文']}」 Paraformer 听到「{d['听到']}」" for d in both], "",
             "## 可忽略（只有一个模型听出）", *[f"- [{e}] 「{d['上下文']}」 听到「{d['听到']}」" for e in res for d in res[e][0] if d not in both]]
    open(os.path.join(proj, "06-成片/复听报告.md"), "w").write("\n".join(lines))
    print(f"== {os.path.basename(proj)}：要看 {len(both)} 处"); [print("  ", l) for l in lines[5:5 + len(both)]]
