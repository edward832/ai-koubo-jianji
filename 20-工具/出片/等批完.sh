#!/bin/bash
# 等使用者在审片台/选题台点「全部批完」：AI 打开审片台后用后台任务跑它，点了就退出，AI 被唤醒接着改。
# 用法：bash 等批完.sh <项目目录> [--选题]   最长等 7 天；每 10 秒看一次批注文件里的「批完」。
F="$1/06-成片/批注.json"; [ "$2" = "--选题" ] && F="$1/06-成片/选题批注.json"
for i in $(seq 1 60480); do
  if [ -f "$F" ] && python3 -c "import json,sys;sys.exit(0 if json.load(open(sys.argv[1])).get('批完') else 1)" "$F" 2>/dev/null; then
    echo "使用者已点「全部批完」：$F"; exit 0; fi
  sleep 10
done
echo "等了 7 天还没批完"; exit 1
