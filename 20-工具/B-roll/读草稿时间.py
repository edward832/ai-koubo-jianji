#!/usr/bin/env python3
"""从 CapCut 草稿读出 B-roll 分镜要用的时间资料（只读，不改草稿）。
用法：python3 读草稿时间.py <草稿文件夹> <输出目录>
输出：
- 字级.json     [[开始秒, 结束秒, 字], ...]   成片时间轴（已含变速），英文单词拆成单字母对齐
- 字幕.json     [[开始秒, 结束秒, 一句字幕], ...]
- 主轨映射.json [[时间轴起点, 时长, 素材起点, 素材时长], ...]  用来从原片取同一时刻的画面
"""
import json, os, sys
draft, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
d = json.load(open(os.path.join(draft, "draft_info.json")))
texts = {t["id"]: t for t in d["materials"]["texts"]}
sub = next(t for t in d["tracks"] if t["type"] == "text" and t.get("name", "").startswith("字幕"))
chars, subs = [], []
for s in sub["segments"]:
    t = texts[s["material_id"]]; st = s["target_timerange"]["start"] / 1e6; du = s["target_timerange"]["duration"] / 1e6
    subs.append([round(st, 2), round(st + du, 2), json.loads(t["content"])["text"]])
    w = t.get("words") or {}
    for a, b, c in zip(w.get("start_time", []), w.get("end_time", []), w.get("text", [])):
        for ch in c:
            chars.append([round(st + a / 1000, 2), round(st + b / 1000, 2), ch])
main = d["tracks"][0]
m = [[s["target_timerange"]["start"] / 1e6, s["target_timerange"]["duration"] / 1e6, s["source_timerange"]["start"] / 1e6, s["source_timerange"]["duration"] / 1e6] for s in main["segments"]]
for name, obj in [("字级.json", chars), ("字幕.json", subs), ("主轨映射.json", m)]:
    json.dump(obj, open(os.path.join(out, name), "w"), ensure_ascii=False)
print(f"字 {len(chars)}，字幕 {len(subs)} 句，主轨 {len(m)} 段，成片 {d['duration']/1e6:.2f} 秒 → {out}")
