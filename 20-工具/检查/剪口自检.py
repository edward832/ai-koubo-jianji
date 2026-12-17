#!/usr/bin/env python3
"""A roll 剪口自检（规矩见 10-地基/B-roll标准.json「剪点」，参考 video-use 硬规则 6、7）。
用法：20-工具/py 20-工具/检查/剪口自检.py <项目目录> [--方案 文件] [--参照 草稿json或A_roll方案json] [--json 输出]
查什么（按字级转写）：
- 剪口：相邻两段之间原片不连续的地方（片头片尾不算）。每个剪口两侧的停顿：≥0.4 秒干净，0.15–0.4 可疑，<0.15 危险
- 半字剪口：段落起止点落在某个字的发音时间里（按转写时间，会剪掉半个字）
- 有声剪口：剪点所在 10ms 实测音量高于阈值（按声音，比转写时间准）；需要 01-预处理/音频16k.raw
- 和参照比：误删 = 参照保留、我们剪掉的字；漏删 = 参照剪掉、我们保留的字（只算片头到片尾之间）
"""
import argparse, json, os
ap = argparse.ArgumentParser(); ap.add_argument("proj"); ap.add_argument("--方案"); ap.add_argument("--参照"); ap.add_argument("--json")
a = ap.parse_args()
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
R = json.load(open(os.path.join(ROOT, "10-地基/B-roll标准.json"))).get("剪点", {"停顿下限秒": 0.4, "危险停顿秒": 0.15})
W = json.load(open(os.path.join(a.proj, "01-预处理/转写/字级.json")))["words"]
plan = json.load(open(a.方案 or os.path.join(a.proj, "02-A_roll/A_roll方案.json")))
segs = [(x["s"], x["e"]) for x in plan["片段"]]

def kept_ranges(path):
    d = json.load(open(path))
    if "片段" in d: return [(x["s"], x["e"]) for x in d["片段"]]
    US = 1e6; main = d["tracks"][0]["segments"]
    return [(s["source_timerange"]["start"] / US, (s["source_timerange"]["start"] + s["source_timerange"]["duration"]) / US) for s in main]

def kept(ranges, w):
    m = (w["s"] + w["e"]) / 2
    return any(s <= m <= e for s, e in ranges)

K = [kept(segs, w) for w in W]
first = next(i for i, k in enumerate(K) if k); last = max(i for i, k in enumerate(K) if k)
res = {"段数": len(segs), "剪口": 0, "干净": 0, "可疑": 0, "危险": 0, "半字剪口": 0, "有声剪口": 0, "明细": []}
# 实测音量（自动粗剪生成的 01-预处理/音频16k.raw）：剪点所在 10ms 帧高于阈值 = 剪在有声处
DB = None; raw = os.path.join(a.proj, "01-预处理/音频16k.raw")
if os.path.exists(raw):
    import numpy as np
    x = np.fromfile(raw, dtype=np.int16).astype(np.float32) / 32768; nfr = len(x) // 160
    DB = 20 * np.log10(np.sqrt((x[:nfr * 160].reshape(nfr, 160) ** 2).mean(1) + 1e-12))
    fl, sp_ = np.percentile(DB, 10), np.percentile(DB, 70); THR = fl + 0.35 * (sp_ - fl)
# 剪口：两段之间，原片上跳过的地方（含停顿压短）
for (s0, e0), (s1, e1) in zip(segs, segs[1:]):
    if abs(s1 - e0) < 0.01: continue
    res["剪口"] += 1
    # 剪口左边：e0 之前最后一个字、之后第一个字；右边同理
    li = max((i for i, w in enumerate(W) if w["e"] <= e0 + 0.001), default=None)
    ri = min((i for i, w in enumerate(W) if w["s"] >= s1 - 0.001), default=None)
    gl = (W[li + 1]["s"] - W[li]["e"]) if li is not None and li + 1 < len(W) else 9
    gr = (W[ri]["s"] - W[ri - 1]["e"]) if ri is not None and ri > 0 else 9
    g = min(gl, gr)
    lvl = "干净" if g >= R["停顿下限秒"] else "可疑" if g >= R["危险停顿秒"] else "危险"
    res[lvl] += 1
    if DB is not None:
        for t in (e0, s1):
            k = min(len(DB) - 1, int(t * 100))
            if DB[k] > THR: res["有声剪口"] += 1; res["明细"].append({"秒": round(t, 2), "级别": "有声", "dB": round(float(DB[k]), 1)})
    if lvl != "干净": res["明细"].append({"秒": round(e0, 2), "左停顿": round(gl, 2), "右停顿": round(gr, 2), "级别": lvl,
                                         "上下文": "".join(w["w"] for w in W[max(0, li - 4):li + 1]) + " | " + "".join(w["w"] for w in W[ri:ri + 5])})
# 半字剪口：段落起止点落在字的发音时间里
for s, e in segs:
    for t in (s, e):
        hitw = [w for w in W if w["s"] + 0.02 < t < w["e"] - 0.02]
        if hitw: res["半字剪口"] += 1; res["明细"].append({"秒": round(t, 2), "级别": "半字", "字": hitw[0]["w"]})
if a.参照:
    ref = kept_ranges(a.参照)
    mis = [w["w"] for i, w in enumerate(W) if first <= i <= last and kept(ref, w) and not K[i]]
    lou = [w["w"] for i, w in enumerate(W) if first <= i <= last and not kept(ref, w) and K[i]]
    refcut = [w["w"] for i, w in enumerate(W) if first <= i <= last and not kept(ref, w)]
    res.update({"参照剪掉字数": sum(len(x) for x in refcut), "误删字数": sum(len(x) for x in mis), "漏删字数": sum(len(x) for x in lou),
                "和参照重合": f"{sum(len(x) for x in refcut) - sum(len(x) for x in lou)}/{sum(len(x) for x in refcut)}"})
out = {k: v for k, v in res.items() if k != "明细"}
print(json.dumps(out, ensure_ascii=False))
if a.json: json.dump(res, open(a.json, "w"), ensure_ascii=False, indent=1)
