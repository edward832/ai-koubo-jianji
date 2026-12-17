#!/usr/bin/env python3
"""有声无字幕自检：按字级转写，把主轨上每个保留的字换算到成片时间，看那一刻有没有字幕。
用法：python3 有声无字幕自检.py <项目目录> <草稿文件夹> [--json 输出]
- 字幕轨 = 名字含「字幕」的文字轨；标题轨不算字幕
- 只算主轨里真的保留下来的字（字中点落在某段素材里）；单独的语气词（嗯啊呃哎哈）不算
- 输出：缺字幕的区间（成片秒、原片秒、原文）和总数；0 才算通过
"""
import argparse, json, os
ap = argparse.ArgumentParser(); ap.add_argument("proj"); ap.add_argument("draft"); ap.add_argument("--json"); a = ap.parse_args()
W = json.load(open(os.path.join(a.proj, "01-预处理/转写/字级.json")))["words"]
d = json.load(open(os.path.join(a.draft, "draft_info.json"))); US = 1e6
main = d["tracks"][0]["segments"]
subs = sorted((s["target_timerange"]["start"] / US, (s["target_timerange"]["start"] + s["target_timerange"]["duration"]) / US)
              for t in d["tracks"] if t.get("type") == "text" and "字幕" in (t.get("name") or "") for s in t["segments"])
FILL = set("嗯啊呃哎哈额")
miss = []
for w in W:
    m = (w["s"] + w["e"]) / 2
    for s in main:
        ss = s["source_timerange"]["start"] / US; sd = s["source_timerange"]["duration"] / US
        if ss <= m <= ss + sd:
            sp = s.get("speed", 1.0) or 1.0
            t = s["target_timerange"]["start"] / US + (m - ss) / sp
            if w["w"] in FILL: break
            if not any(a0 - 0.02 <= t <= a1 + 0.02 for a0, a1 in subs):
                if miss and t - miss[-1]["成片止"] < 1.0: miss[-1]["成片止"] = round(t, 2); miss[-1]["原文"] += w["w"]; miss[-1]["字数"] += 1
                else: miss.append({"成片起": round(t, 2), "成片止": round(t, 2), "原片秒": round(m, 2), "原文": w["w"], "字数": 1})
            break
res = {"缺字幕区间": len(miss), "缺字幕字数": sum(x["字数"] for x in miss), "明细": miss}
print(json.dumps({k: v for k, v in res.items() if k != "明细"}, ensure_ascii=False))
for x in miss: print(f"  {x['成片起']:7.2f}–{x['成片止']:7.2f}s（原片 {x['原片秒']}）{x['原文']}")
if a.json: json.dump(res, open(a.json, "w"), ensure_ascii=False, indent=1)
