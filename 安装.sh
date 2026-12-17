#!/bin/bash
# 口播剪辑开放版 · 一键安装（Mac，Apple 芯片）
# 用法：在本文件夹里运行  bash 安装.sh
# 会装：FFmpeg、Python 3.11、Node.js（用 Homebrew）；本文件夹里的 .venv（转写、字幕用）；Remotion（B-roll 用）；转写模型（约 1 GB）和复听模型（约 1.6 GB）。
# 可以重复运行：已经装好的会跳过。
set -u
R="$(cd "$(dirname "$0")" && pwd)"; cd "$R"
ok()   { echo "  ✓ $*"; }
bad()  { echo "  ✗ $*"; }
step() { echo; echo "== $* =="; }

step "1/6 检查电脑"
if [ "$(uname)" != "Darwin" ]; then bad "这套工具只在 Mac 上测过（抠像、人脸打分用的是 macOS 自带功能）。"; exit 1; fi
[ "$(uname -m)" = "arm64" ] && ok "Apple 芯片 Mac" || echo "  ! 不是 Apple 芯片：转写能用但会慢，复听的第二个模型装不了。"

step "2/6 Homebrew"
if ! command -v brew >/dev/null 2>&1; then
  for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)"; done
fi
if ! command -v brew >/dev/null 2>&1; then
  bad "没有 Homebrew。它要你输入电脑开机密码，所以得你自己装："
  echo '    打开「终端」，粘贴下面这行回车，按提示输入开机密码：'
  echo '    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
  echo '    （国内网络慢的话，搜「Homebrew 国内镜像 安装」换镜像源。）装完再运行一次 bash 安装.sh'
  exit 1
fi
ok "Homebrew $(brew --version | head -1 | awk '{print $2}')"

step "3/6 FFmpeg、Python、Node"
for pkg in ffmpeg python@3.11 node; do
  if brew list --versions "$pkg" >/dev/null 2>&1; then ok "$pkg 已装"; else echo "  安装 $pkg …"; brew install "$pkg" || { bad "$pkg 装失败"; exit 1; }; fi
done
PY311="$(brew --prefix python@3.11)/bin/python3.11"

step "4/6 Python 环境（.venv）"
[ -x .venv/bin/python ] || "$PY311" -m venv .venv || { bad "建 .venv 失败"; exit 1; }
.venv/bin/pip install -q -U pip setuptools wheel
if ! .venv/bin/pip install -q -r requirements.txt; then
  echo "  默认源失败，换清华镜像再试 …"
  .venv/bin/pip install -q -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple || { bad "Python 依赖装失败"; exit 1; }
fi
ok "Python 依赖"

step "5/6 Remotion（B-roll 动画）"
cd "$R/20-工具/Remotion引擎"
if [ ! -d node_modules ]; then
  npm ci --no-audit --no-fund || npm ci --no-audit --no-fund --registry=https://registry.npmmirror.com || { bad "Remotion 装失败"; exit 1; }
fi
ok "Remotion $(node -e 'console.log(require("./node_modules/remotion/package.json").version)')"
cd "$R"

step "6/6 下载转写模型（第一次约 1 GB，之后不用再下）"
.venv/bin/python - <<'PY' || { bad "模型下载失败：检查网络后再运行一次"; exit 1; }
import logging; logging.disable(logging.WARNING)
from funasr import AutoModel
AutoModel(model="paraformer-zh", vad_model="fsmn-vad", punc_model="ct-punc", device="cpu", disable_update=True, disable_pbar=True, log_level="ERROR")
print("  ✓ 转写模型就绪")
PY

if [ "$(uname -m)" = "arm64" ]; then   # 复听用的第二个模型；下不到不影响剪片，复听时会只用一个模型
  echo "  下载复听用的第二个模型（约 1.6 GB，网络慢时要几十分钟；中断了再运行一次会接着下）…"
  .venv/bin/python -c "from modelscope import snapshot_download; snapshot_download('mlx-community/whisper-large-v3-turbo')" && ok "复听模型就绪" || echo "  ! 复听模型没下到：不影响剪片，网络好的时候再运行一次 bash 安装.sh"
fi

echo; echo "== 自检 =="
FAIL=0
ffmpeg -hide_banner -filters 2>/dev/null | grep -q loudnorm && ok "ffmpeg 有 loudnorm" || { bad "ffmpeg 缺 loudnorm"; FAIL=1; }
.venv/bin/python -c "import jieba, numpy, PIL, funasr" 2>/dev/null && ok "Python 库齐全" || { bad "Python 库不全"; FAIL=1; }
command -v swift >/dev/null 2>&1 && ok "swift（做封面用）" || echo "  ! 没有 swift：做封面要先在终端运行 xcode-select --install"
MISS=""; for f in SourceHanSansCN-Heavy SourceHanSansCN-Medium SourceHanSansCN-Light SourceHanSerifCN-Heavy; do [ -f "20-工具/Remotion引擎/public/fonts/$f.otf" ] || MISS="$MISS $f.otf"; done
[ -z "$MISS" ] && ok "字体" || { bad "缺字体文件：$MISS"; FAIL=1; }
echo
if [ $FAIL = 0 ]; then echo "装好了。把口播原片放进 01-素材收件箱/，然后对 AI 说：帮我剪这条视频。"; else echo "有几项没装好，看上面的 ✗。"; exit 1; fi
