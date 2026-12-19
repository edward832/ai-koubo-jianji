#!/usr/bin/env python3
"""分镜自检：按 10-地基/B-roll标准.json 检查分镜数据，出问题清单（不改文件）。
用法：python3 分镜自检.py <项目目录> [成片总秒数]
查：段落重叠；间隔（低于最低值算错，低于目标值提示）；单段时长；整屏要隐藏字幕；卡点词都在段内；
    密度（给了成片总秒数时）；分镜代码里有没有箭头终点落进按钮列（x>860 且 y>900）。
退出码：有错 1，没错 0。
"""
import glob, json, os, re, sys
proj = sys.argv[1]; total = float(sys.argv[2]) if len(sys.argv) > 2 else None
HERE = os.path.dirname(os.path.abspath(__file__))
SIG = json.load(open(os.path.join(HERE, "../../10-地基/B-roll标准.json")))
R = SIG["节奏"]; F = SIG["三种形式"]
sys.path.insert(0, os.path.join(HERE, "../项目"))
import 当前版本 as active
pj = active.load(os.path.join(proj, '项目.json'))
paths = active.paths(proj, pj)
profile = active.profile_for(pj)
plan = sorted(active.load(paths['分镜']), key=lambda p: p["start"])
if total is None and paths['草稿'].is_file():
    total = active.load(paths['草稿'])['duration'] / 1e6
err, warn = [], []
for a, b in zip(plan, plan[1:]):
    g = b["start"] - a["end"]
    if g < 0: err.append(f"{a['no']}→{b['no']} 重叠 {g:.2f} 秒")
large = [s for s in plan if active.kind(s) in profile["大画面"]] if profile else plan
for a,b in zip(large,large[1:]):
    g = b["start"] - a["end"]
    if g < R["间隔最低秒"]: err.append(f"{a['no']}→{b['no']} 间隔 {g:.1f} 秒，低于最低 {R['间隔最低秒']} 秒")
    elif g < R["间隔目标秒"]: warn.append(f"{a['no']}→{b['no']} 间隔 {g:.1f} 秒，低于目标 {R['间隔目标秒']} 秒")
for p in plan:
    if not 0 <= p['start'] < p['end'] or (total and p['end'] > total+.034): err.append(f"{p['no']} 超出片长或时间无效")
    if profile and active.kind(p) not in profile['计入画面']+profile['非画面']: err.append(f"{p['no']} 请标注视觉类型")
    lo, hi = F[p["form"]]["单段秒"]
    if p["dur"] > hi + 0.05: err.append(f"{p['no']} {p['title']} 时长 {p['dur']} 秒，超过{p['form']}上限 {hi} 秒")
    if not profile and p["dur"] < lo - 0.05: warn.append(f"{p['no']} {p['title']} 时长 {p['dur']} 秒，短于{p['form']}建议 {lo} 秒")
    if not active.square(pj) and p["form"] == "整屏" and not p.get("hideSub"): warn.append(f"{p['no']} 整屏没标隐藏字幕")
    for b in p.get("beats", []):
        if not (p["start"] - 0.01 <= b["t"] <= p["end"] + 0.01): err.append(f"{p['no']} 卡点词「{b['word']}」{b['t']} 不在段内")
if total:
    d = active.coverage(plan, total, profile) if profile else sum(p["dur"] for p in plan) / total
    lo, hi = (profile or R)["密度目标"]
    print(f"画面占比 {d:.1%}")
    (warn if d < lo or d > hi else []).append(f"密度 {d:.0%}，目标 {lo:.0%}–{hi:.0%}")
for f in paths["分镜"].parent.glob("*.tsx"):
    for m in re.finditer(r'k:\s*"arrow",\s*pts:\s*(\[\[.*?\]\])', open(f).read()):
        x, y = json.loads(m.group(1))[-1]
        if x > 860 and y > 900: err.append(f"{os.path.basename(f)} 有箭头终点 ({x},{y}) 落在按钮列附近（平台禁令）")
print(f"分镜 {len(plan)} 处：错误 {len(err)}，提示 {len(warn)}")
for e in err: print("  ✗", e)
for w in warn: print("  ·", w)
sys.exit(1 if err else 0)
