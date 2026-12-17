#!/usr/bin/env python3
"""草稿自检（只读）：素材路径都在（含 CapCut 素材库登记）、各轨不重叠、两份 draft_info.json 一致；
可选：和快照比主轨是否一致；给了整屏时段就查整屏期间还有没有字幕。
用法：python3 草稿自检.py <草稿文件夹> [--主轨对照 <快照或草稿draft_info.json>] [--整屏时段 <json>]
"""
import argparse, glob, json, os, sys
ap = argparse.ArgumentParser(); ap.add_argument("draft"); ap.add_argument("--主轨对照"); ap.add_argument("--整屏时段")
a = ap.parse_args()
root = os.path.join(a.draft, "draft_info.json"); raw = open(root, "rb").read(); d = json.loads(raw)
err = []
for p in glob.glob(os.path.join(a.draft, "Timelines", "*", "draft_info.json")):
    if open(p, "rb").read() != raw: err.append(f"{p} 和根目录 draft_info.json 不一致")
miss = [v["path"] for v in d["materials"]["videos"] if not os.path.exists(v["path"])]
try:
    m = json.load(open(os.path.join(a.draft, "draft_meta_info.json")))
    miss += [v["file_Path"] for x in m.get("draft_materials", []) for v in x.get("value", []) if v.get("file_Path") and not os.path.exists(v["file_Path"])]
except FileNotFoundError: pass
err += [f"缺素材：{p}" for p in miss]
for t in d["tracks"]:
    segs = sorted((s["target_timerange"]["start"], s["target_timerange"]["start"] + s["target_timerange"]["duration"]) for s in t["segments"])
    n = sum(1 for x, y in zip(segs, segs[1:]) if x[1] > y[0] + 1000)
    if n: err.append(f"轨「{t.get('name')}」有 {n} 处重叠")
if a.主轨对照:
    o = json.load(open(a.主轨对照))
    sig = lambda dd: [(s["material_id"], s["target_timerange"], s["source_timerange"]) for s in dd["tracks"][0]["segments"]]
    if sig(o) != sig(d): err.append("主轨和对照不一致")
if a.整屏时段:
    wins = json.load(open(a.整屏时段)); texts = {t["id"]: t for t in d["materials"]["texts"]}
    sub = next(t for t in d["tracks"] if t["type"] == "text" and t.get("name", "").startswith("字幕"))
    for s in sub["segments"]:
        x = s["target_timerange"]["start"] / 1e6; y = x + s["target_timerange"]["duration"] / 1e6
        if any(min(y, w[1]) - max(x, w[0]) > 0.5 * (y - x) for w in wins): err.append(f"整屏期间还有字幕：{x:.2f}s {json.loads(texts[s['material_id']]['content'])['text']}")
print("轨道：", "、".join(f"{t.get('name')}({len(t['segments'])})" for t in d["tracks"]), f"；时长 {d['duration']/1e6:.2f} 秒")
print(f"错误 {len(err)}"); [print("  ✗", e) for e in err]
sys.exit(1 if err else 0)
