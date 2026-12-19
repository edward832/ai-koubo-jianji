#!/bin/bash
# 一条龙：渲染成片 → 复听 → 出封面候选 → 打开审片台，全程不等 AI。
# 用法：bash 出片到审片.sh <项目目录或编号>     自己转到后台跑，关掉对话也不影响；日志在 <项目>/06-成片/出片日志.txt
# 做完或出错都会弹一条系统通知。切条的父项目会把子项目一起出片。
R="$(cd "$(dirname "$0")/../.." && pwd)"
P="$(python3 -c "import sys;sys.path.insert(0,'$R/20-工具/项目');import 步骤;print(步骤.find(sys.argv[1]))" "$1")" || exit 1
say() { osascript -e "display notification \"$1\" with title \"口播剪辑 $(basename "$P" | cut -d_ -f1)\" sound name \"Glass\"" >/dev/null 2>&1; echo "$(date '+%H:%M:%S') $1"; }
LIST=$(python3 "$R/20-工具/项目/当前版本.py" "$P") || exit 1
PS=()
while IFS= read -r d; do PS+=("$d"); done <<< "$LIST"
if [ "$2" != "--前台" ]; then
  for d in "${PS[@]}"; do python3 "$R/20-工具/项目/步骤.py" "$d" --关 9 || exit 1; done
  mkdir -p "$P/06-成片"; nohup bash "$0" "$P" --前台 "${@:2}" > "$P/06-成片/出片日志.txt" 2>&1 &
  echo "已转到后台，进度看总进度页；日志 $P/06-成片/出片日志.txt"; exit 0
fi
cd "$R"; PY="20-工具/py"; J="20-工具/出片/进度.py"
"$PY" 20-工具/出片/批量预览.py "${PS[@]}" || { say "出片失败，等 AI 处理"; exit 1; }
for d in "${PS[@]}"; do
  python3 "$J" "$d" 复听 >/dev/null; "$PY" 20-工具/检查/复听.py "$d" || { say "复听没跑成，等 AI 处理"; exit 1; }; python3 "$J" "$d" 复听 --完成 >/dev/null
  if ! python3 -c "import json,sys;sys.exit(0 if json.load(open(sys.argv[1])).get('封面',{}).get('定稿') else 1)" "$d/项目.json" && [ ! -f "$d/07-封面/候选/候选.json" ]; then
    python3 "$J" "$d" 封面 --说明 "挑照片、出 4 张候选" >/dev/null; "$PY" 20-工具/封面/挑封面.py "$d" || { say "封面候选生成失败，待补"; exit 1; }; python3 "$J" "$d" 封面 --完成 >/dev/null
  fi
done
"$PY" 20-工具/检查/交付自检.py "${PS[@]}" || { say "成片文件检查失败"; exit 1; }
case " $* " in
  *" --不打开 "*)
    for d in "${PS[@]}"; do python3 20-工具/检查/流程核对.py "$d" || exit 1; done
    say "出片完成，请继续复听核对、看片与封面"; exit 0;;
esac
bash 20-工具/出片/开审片台.sh "$P" || { say "流程核对没过，审片台没打开，等 AI 补"; exit 1; }
python3 "$J" "$P" 审片台 --说明 "在审片台看片、选封面" >/dev/null; say "片子好了，审片台已打开"
