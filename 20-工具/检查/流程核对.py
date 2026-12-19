#!/usr/bin/env python3
"""流程核对：开审片台前的硬关卡，防止 AI 静默跳步。
步骤和「算不算做完」都在 20-工具/项目/步骤.py 定义，这里只负责拦和出报告。
规矩：要么有成果文件，要么在 项目.json「跳过」里有使用者本人同意的记录
      。「一路剪到底」只管关卡放行，不管跳步。
用法：python3 流程核对.py <项目目录> [--只看]     前 9 步有「没做」就退出 1；--只看 只打印不拦。
"""
import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../项目")); import 步骤
proj = 步骤.find(sys.argv[1]); rows = 步骤.check(proj); MARK = {"做了": "✓", "没做": "✗", "跳过": "→", "提醒": "!", "不适用": "–"}
bad = [r for r in rows if r[2] == "没做" and r[0] <= 9 and r[1] != "成片放行"]
print(f"流程核对 · {os.path.basename(proj)}")
for n, s, st, why in rows:
    later = st == "没做" and (n > 9 or s == "成片放行")   # 审片之后的步，还没轮到
    print(f"  {'·' if later else MARK[st]} {n:>2} {s}：{'还没到' if later else st}" + (f"　{why}" if why else ""))
if "--只看" not in sys.argv:
    os.makedirs(os.path.join(proj, "06-成片"), exist_ok=True)
    json.dump({"时间": time.strftime("%Y-%m-%d %H:%M:%S"), "结果": [{"步": n, "步骤": s, "状态": st, "说明": w} for n, s, st, w in rows], "通过": not bad}, open(os.path.join(proj, "06-成片", "流程核对.json"), "w"), ensure_ascii=False, indent=1)
if bad:
    print(f"\n有 {len(bad)} 项没做：补做，或请使用者本人同意跳过后写进 项目.json「跳过」（要有使用者的原话）。不能开审片台。")
    if "--只看" not in sys.argv: sys.exit(1)
else: print("\n审片前没有漏步。「跳过 / 提醒」的几项在交给使用者时要原样说明。")
