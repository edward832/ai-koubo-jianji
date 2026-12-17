#!/usr/bin/env python3
"""由分镜数据生成插草稿用的点位表和整屏时段（给 add_broll_batch.py、remove_subs_during.py 用）。
用法：python3 写点位表.py <项目目录>
输出：03-B_roll/B-roll成品/点位表.json、整屏时段.json
"""
import json, os, sys
proj = sys.argv[1]
plan = json.load(open(os.path.join(proj, "03-B_roll/分镜工程/src/分镜数据.json")))
out = os.path.join(proj, "03-B_roll", os.environ.get("BROLL_DIR", "B-roll成品")); os.makedirs(out, exist_ok=True)
segs = [dict(id=f"S{p['no']}", title=p["title"], form="贴片" if p["form"] == "全透明" else "整屏", 形式=p["form"], start=p["start"], end=p["end"], dur=p["dur"]) for p in plan]
json.dump({"说明": "form 只决定轨道：整屏/模糊底→B-roll，全透明→B-roll_贴片", "segments": segs}, open(os.path.join(out, "点位表.json"), "w"), ensure_ascii=False, indent=1)
json.dump([[p["start"], p["end"]] for p in plan if p["form"] == "整屏"], open(os.path.join(out, "整屏时段.json"), "w"))
print(f"{len(segs)} 段，整屏 {sum(1 for p in plan if p['form']=='整屏')} 段 → {out}")
