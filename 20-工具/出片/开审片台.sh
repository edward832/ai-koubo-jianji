#!/bin/bash
# 一条命令开审片台：没开批注服务就在后台开（只听本机 127.0.0.1:8730），重新生成审片页，用 Chrome 打开。
# 用法：bash 开审片台.sh <项目目录> [--选题] [--不打开]   （切条的给父项目；--选题 打开切条候选的选题台）
# 打开后 AI 在后台跑 等批完.sh，使用者点「全部批完」AI 就自动接着干。
set -e
R="$(cd "$(dirname "$0")/../.." && pwd)"; P="$(cd "$1" && pwd)"; PORT=8730
if ! lsof -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; then
  nohup python3 "$R/20-工具/检查/批注服务.py" $PORT >/dev/null 2>&1 &
  sleep 1
fi
MODE=""; for x in "$@"; do [ "$x" = "--选题" ] && MODE="--选题"; done
# 开审片台前先过流程核对，有漏步就不开（选题台不查，那时还没出片）
if [ -z "$MODE" ]; then
  LIST=$(python3 "$R/20-工具/项目/当前版本.py" "$P")
  while IFS= read -r d; do
    python3 "$R/20-工具/检查/流程核对.py" "$d" >&2 || { echo "流程核对没过，审片台没有打开。" >&2; exit 1; }
  done <<< "$LIST"
fi
PAGE=$(python3 "$R/20-工具/出片/审片台.py" "$P" $MODE)
URL="http://localhost:$PORT/$(python3 -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))" "${PAGE#$R/02-项目/}")"
echo "$URL"
case " $* " in *" --不打开 "*) exit 0;; esac; open -a "Google Chrome" "$URL" 2>/dev/null || open "$URL"
