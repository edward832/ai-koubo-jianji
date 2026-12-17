#!/usr/bin/env python3
"""在字级时间里找词的出现时刻（写分镜时给每个卡点词取时间）。
用法：python3 找卡点.py <字级.json> <词> [从第几秒起找=0] ...   可一次给多组：词 起点 词 起点
"""
import json, sys
chars = json.load(open(sys.argv[1])); full = "".join(c[2] for c in chars)
args = sys.argv[2:]
pairs = [(args[i], float(args[i + 1]) if i + 1 < len(args) and args[i + 1].replace('.', '', 1).isdigit() else 0) for i in range(0, len(args), 2)]
for w, after in pairs:
    i = 0; hit = None
    while True:
        i = full.find(w, i)
        if i < 0: break
        if chars[i][0] >= after: hit = (chars[i][0], chars[i + len(w) - 1][1]); break
        i += 1
    print(w, after, hit if hit else "没找到")
