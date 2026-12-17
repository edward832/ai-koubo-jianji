#!/usr/bin/env python3
"""审片批注换轮：使用者说「批注好了」后先跑。
1. 把当前 06-成片/批注.json 存成 批注_第N轮.json（不覆盖已有轮次）；
2. 打印要处理的条目：要改 / 不要 / 没点状态但写了意见的，附整体意见和按时间点的批注；通过的列出来但不动；
3. --开新轮：改完出新预览后跑，批注.json 只保留「通过」，其余清空，等下一轮（审片台会显示 改稿说明.json 的「上一轮你说 / 这次改了」）。
用法：python3 批注换轮.py <项目目录> [--开新轮] [--选题]（--选题 处理选题台的 选题批注.json：「要这条」的就是要剪的）
"""
import glob, json, os, sys
par = os.path.abspath(sys.argv[1]); d = os.path.join(par, "06-成片"); NM = "选题批注" if "--选题" in sys.argv else "批注"; cur = os.path.join(d, NM + ".json")
OKW = "要这条" if NM == "选题批注" else "通过"
if not os.path.exists(cur): raise SystemExit("还没有批注.json：先用 开审片台.sh 打开审片台让使用者批")
B = json.load(open(cur)); n = len(glob.glob(os.path.join(d, NM + "_第*轮.json")))
if "--开新轮" in sys.argv:
    for k, v in B["条"].items():
        if v.get("状态") != OKW: v.update({"状态": "", "整体意见": "", "批注": []})
    B["批完"] = ""; json.dump(B, open(cur, "w"), ensure_ascii=False, indent=1); print(f"已开第 {n + 1} 轮：只保留{OKW}的状态"); sys.exit()
arc = os.path.join(d, f"{NM}_第{n + 1}轮.json")
same = n and json.load(open(os.path.join(d, f"{NM}_第{n}轮.json"))) == B
if not same: json.dump(B, open(arc, "w"), ensure_ascii=False, indent=1); print(f"已存档 {os.path.basename(arc)}（保存时间 {B.get('保存时间', '?')}）\n")
todo, ok = [], []
for k, v in B["条"].items():
    has = v.get("整体意见", "").strip() or v.get("批注")
    (ok if v.get("状态") == OKW and not has else todo if v.get("状态") in ("要改", "不要") or has else []).append(k)
    if k in todo and todo[-1] == k:
        print(f"【{k}】{v.get('标题', '')} · {v.get('状态') or '没点状态'}")
        if v.get("整体意见", "").strip(): print("  整体：" + v["整体意见"].strip().replace("\n", " "))
        for c in v.get("批注", []): print(f"  {c.get('秒', c.get('t', ''))}s：{c.get('文字', c.get('内容', c.get('text', '')))}")
for k, v in B["条"].items():
    if v.get("封面"): print(f"【{k}】封面选了 {int(v['封面'])} 号 → 20-工具/py 20-工具/封面/挑封面.py <{k} 的项目> --定 {int(v['封面'])} --原话 \"审片台里选了 {int(v['封面'])} 号\"")
print(f"\n{OKW}不动：{' '.join(ok) or '无'}；没看：{' '.join(k for k, v in B['条'].items() if k not in todo + ok) or '无'}")
