#!/usr/bin/env python3
"""把「分镜草案」（只写卡点词，不写秒数）定成带时间的分镜数据，并生成引擎用的 index.tsx。
用法：python3 定卡点.py <项目目录>
输入：03-B_roll/分镜工程/分镜草案.json —— 列表，每点：
  title, form(整屏/模糊底/全透明), variant, 模板(BigNumber/IconTrio/Compare/Chart/Timeline/Relation/Callouts),
  卡点: [["词", 从第几秒找], ...]（按出现先后），可选 起前: 0.3（第一个卡点前多少秒进场）、止后: 1.5（最后一个卡点后多少秒收）、
  参数: 组件参数，时间字段（t/tLo/tHi/ring）写卡点词或「词+0.3」，desc, reason, hideSub(整屏默认 true)
输出：03-B_roll/分镜工程/src/分镜数据.json、src/index.tsx；找不到的词列出来并退出 1
"""
import json, os, sys
proj = sys.argv[1]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../项目"))
import 当前版本 as active
pj = active.load(os.path.join(proj, "项目.json"))
current = active.paths(proj, pj)
SB = current["草案"].parent; os.makedirs(os.path.join(SB, "src"), exist_ok=True)
chars = json.load(open(os.path.join(proj, "03-B_roll/草稿时间/字级.json")))
subs = json.load(open(os.path.join(proj, "03-B_roll/草稿时间/字幕.json")))
full = "".join(c[2] for c in chars)
def find(w, after):
    i = 0
    while True:
        i = full.find(w, i)
        if i < 0: return None
        if chars[i][0] >= after: return chars[i][0]
        i += 1
draft = json.load(open(current["草案"]))
out, miss = [], []
for n, p in enumerate(draft, 1):
    beats = []
    for w, after in p["卡点"]:
        t = find(w, max(after, beats[-1]["t"] if beats else 0))   # 后面的卡点词一定在前一个之后
        if t is None: miss.append(f"{n} {p['title']}：找不到「{w}」（{after}s 后）"); continue
        beats.append({"word": w, "t": round(t, 2)})
    if not beats: continue
    st = round(beats[0]["t"] - p.get("起前", 0.3), 2); en = round(beats[-1]["t"] + p.get("止后", 1.5), 2)
    for b in beats: b["rel"] = round(b["t"] - st, 2)
    key = round(min(en - 0.3, beats[-1]["t"] + 0.6), 2)
    sub = next((s[2] for s in subs if s[0] <= key < s[1]), "")
    q = "".join(s[2] for s in subs if s[1] > st and s[0] < en)
    out.append({"视觉类型": p.get("视觉类型", ""), "no": f"{n:02d}", "title": p["title"], "form": p["form"], "variant": p.get("variant", ""), "模板": p["模板"], "start": st, "end": en, "dur": round(en - st, 2),
                "key": key, "beats": beats, "hideSub": p.get("hideSub", p["form"] == "整屏"), "desc": p.get("desc", ""), "reason": p.get("reason", ""), "quote": q, "sub": sub, "参数": p["参数"]})
if miss:
    print("\n".join(miss)); sys.exit(1)
json.dump(out, open(os.path.join(SB, "src/分镜数据.json"), "w"), ensure_ascii=False, indent=1)
if os.path.exists(os.path.join(SB, "src/自定义.tsx")):   # 项目自己的模板
    open(os.path.join(SB, "src/index.tsx"), "w").write('// 由 定卡点.py 生成：分镜只写数据，画面由引擎模板 + 项目自定义模板（自定义.tsx）生成\nimport data from "./分镜数据.json";\nimport { buildPoints } from "../std/fromJson";\nimport { TEMPLATES } from "./自定义";\nexport const POINTS = buildPoints(data as any[], TEMPLATES);\n')
else:
    open(os.path.join(SB, "src/index.tsx"), "w").write('// 由 定卡点.py 生成：分镜只写数据，画面由引擎模板生成\nimport data from "./分镜数据.json";\nimport { buildPoints } from "../std/fromJson";\nexport const POINTS = buildPoints(data as any[]);\n')
tot = sum(p["dur"] for p in out)
print(f"{len(out)} 处，合计 {tot:.1f} 秒")
