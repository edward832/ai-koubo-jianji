#!/usr/bin/env python3
"""从草稿里移除指定时段内的字幕句子（CapCut 会重置文字的不透明度，所以用移除），先完整备份。
用法：python3 remove_subs_during.py <草稿文件夹> <时段json：[[开始秒,结束秒],...]> <备份json路径> <快照目录> <快照前缀>
- 句子与某时段重叠超过自身一半就移除；连同它引用的 texts / material_animations 等素材
- 备份里有完整片段和素材；恢复：把 segments 加回字幕轨、materials 加回对应列表，或用「前」快照整份覆盖
"""
import json, glob, os, sys, time
draft, wins, bk_path, snap, prefix = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4], sys.argv[5]
root = os.path.join(draft, "draft_info.json"); tls = glob.glob(os.path.join(draft, "Timelines", "*", "draft_info.json"))
raw = open(root, "rb").read(); ts = time.strftime("%Y%m%d_%H%M%S")
open(os.path.join(snap, f"{prefix}前_{ts}.json"), "wb").write(raw)
d = json.loads(raw); M = d["materials"]
sub = next(t for t in d["tracks"] if t["type"] == "text" and t.get("name", "").startswith("字幕"))
idx = {o["id"]: (k, o) for k, l in M.items() if isinstance(l, list) for o in l if isinstance(o, dict) and "id" in o}
keep, gone, mats = [], [], {}
for s in sub["segments"]:
    a = s["target_timerange"]["start"] / 1e6; b = a + s["target_timerange"]["duration"] / 1e6
    if max((min(b, w[1]) - max(a, w[0]) for w in wins), default=0) > 0.5 * (b - a):
        gone.append(s)
        for rid in [s["material_id"]] + s.get("extra_material_refs", []):
            if rid in idx: k, o = idx[rid]; mats.setdefault(k, []).append(o)
    else:
        keep.append(s)
sub["segments"] = keep
rm = {o["id"] for l in mats.values() for o in l}
for k, l in M.items():
    if isinstance(l, list): M[k] = [o for o in l if not (isinstance(o, dict) and o.get("id") in rm)]
json.dump({"说明": f"整屏期间从草稿移除的字幕。恢复：segments 加回字幕轨「{sub['name']}」（按时间排序），materials 各类加回 draft_info.json 的 materials 对应列表；或用 {prefix}前_{ts}.json 整份覆盖。",
           "字幕轨名": sub["name"], "segments": gone, "materials": mats,
           "句子": [(round(s["target_timerange"]["start"] / 1e6, 2), json.loads(idx[s["material_id"]][1]["content"])["text"]) for s in gone]},
          open(bk_path, "w"), ensure_ascii=False, indent=1)
out = json.dumps(d, ensure_ascii=False).encode()
for p in [root] + tls: open(p, "wb").write(out)
open(os.path.join(snap, f"{prefix}.json"), "wb").write(out)
print(f"移除 {len(gone)} 句，字幕轨剩 {len(keep)} 句；备份 {bk_path}")
