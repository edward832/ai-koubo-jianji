#!/usr/bin/env python3
"""Step 1 预处理：原素材 -> 字级逐字稿（保留嗯啊、标停顿、词典纠错）。

用法：
  20-工具/py 20-工具/转写/listen.py 视频 输出目录 [--engine paraformer|whisper] [--no-hotword] [--hotword-file 热词.txt] [--prompt]
引擎（实测对比后定的）：
  paraformer（默认）本地 FunASR SeACo-Paraformer，字级时间最准，专有名词词典作热词；
  whisper   本地 mlx-whisper turbo（复听时当第二个模型用）；--prompt 只对它有效且实测会漏话，见 PROMPT 注释。

产出（输出目录/）：
  字级.json   每个字/词 {w,s,e,p}，s/e 秒，p 置信度；含 segments 原始结果
  逐字稿.md   按句一行 [分:秒] 文本；停顿≥0.6秒插〔停1.2s〕；置信度<0.5 的字标成 ⟨字?⟩
  纠错记录.md 词典替换了哪些
"""
import json, re, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # 开放版根目录
DICT = ROOT / "10-地基" / "专有名词词典.md"
MODEL = "mlx-community/whisper-large-v3-turbo"
# 提示词带口头禅，本意诱导 whisper 逐字保留嗯啊。默认不用，只在加 --prompt 时开。
# 实测：开提示词会漏掉整段讲话，语气词反而更少，所以默认关。
PROMPT = "嗯，啊，这个，那个，呃，就是说，对吧，然后呢。我们聊聊美高、寄宿学校、私校申请。"
PAUSE = 0.6      # 秒，≥ 这个值标停顿
LOWP = 0.5


def whisper_model():
    """找本机已下好的 whisper 模型（安装.sh 从 ModelScope 下；以前从 HuggingFace 下过的也能用）。没有就直说，不在剪片时偷偷下 1.6 GB。"""
    from huggingface_hub import snapshot_download as hf
    from modelscope import snapshot_download as ms
    for get in (ms, hf):
        try:
            p = Path(get(MODEL, local_files_only=True))
        except Exception:
            continue
        if any((p / n).exists() for n in ("weights.safetensors", "weights.npz")):   # 下到一半的不算
            return str(p)
    raise SystemExit("复听模型还没下载好：在仓库文件夹里再运行一次 bash 安装.sh")


def load_dict():
    pairs = []
    if not DICT.exists():
        return pairs
    for line in DICT.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or cells[0] in ("正确写法", "") or set(cells[0]) <= set("-: "):
            continue
        for wrong in re.split(r"[、/,，;；]", cells[1]):
            wrong = wrong.strip()
            if wrong and wrong != cells[0]:
                pairs.append((wrong, cells[0]))
    return sorted(pairs, key=lambda x: -len(x[0]))


def mmss(t):
    m, s = divmod(t, 60)
    return f"{int(m):02d}:{s:04.1f}"


def main():
    video, out = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser()
    engine = sys.argv[sys.argv.index("--engine") + 1] if "--engine" in sys.argv else "paraformer"
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if engine == "paraformer":
        import paraformer_asr
        hw = "--no-hotword" not in sys.argv
        hf = sys.argv[sys.argv.index("--hotword-file") + 1] if "--hotword-file" in sys.argv else None
        segs, cost, model = paraformer_asr.transcribe(video, hw, hf)
        write_outputs(video, out, segs, cost, model, f"引擎 Paraformer，热词{'开' if hw else '关'}",
                      {"engine": "paraformer", "hotword": hw})
        return
    use_prompt = "--prompt" in sys.argv
    out.mkdir(parents=True, exist_ok=True)
    import mlx_whisper
    t0 = time.time()
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "a.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(video), "-vn", "-ac", "1",
                        "-ar", "16000", "-c:a", "pcm_s16le", str(wav)], check=True)
        res = mlx_whisper.transcribe(str(wav), path_or_hf_repo=whisper_model(), language="zh", word_timestamps=True,
                                     initial_prompt=PROMPT if use_prompt else None,
                                     condition_on_previous_text=True,
                                     hallucination_silence_threshold=2.0, verbose=False)
    cost = time.time() - t0
    write_outputs(video, out, res["segments"], cost, MODEL, f"引擎 whisper，提示词 {'开' if use_prompt else '关'}",
                  {"engine": "whisper", "prompt": use_prompt})


def write_outputs(video, out, segments, cost, model, note, extra=None):
    """segments: [{words:[{word,start,end,probability}]}]（whisper 格式）。写 字级.json / 逐字稿.md / 纠错记录.md。
    其他转写引擎把结果转成这个格式后调用，保证产出一致。"""
    video, out = Path(video), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    pairs, fixes = load_dict(), []
    lines, words = [], []
    prev_end = 0.0
    for seg in segments:
        ws = seg.get("words") or []
        if not ws:
            continue
        parts = []
        for w in ws:
            gap = w["start"] - prev_end
            if gap >= PAUSE and prev_end > 0:
                parts.append(f"〔停{gap:.1f}s〕")
            txt = w["word"].strip()
            parts.append(f"⟨{txt}?⟩" if w.get("probability", 1) < LOWP else txt)
            words.append({"w": txt, "s": round(w["start"], 2), "e": round(w["end"], 2),
                          "p": round(w.get("probability", 1), 3)})
            prev_end = w["end"]
        text = "".join(parts)
        for wrong, right in pairs:
            if wrong in text:
                fixes.append(f"- [{mmss(ws[0]['start'])}] {wrong} → {right}")
                text = text.replace(wrong, right)
        lines.append(f"[{mmss(ws[0]['start'])}] {text}")
    # 词典替换同步到字级（只在单个词内能匹配时）
    for w in words:
        for wrong, right in pairs:
            if wrong in w["w"]:
                w["w"] = w["w"].replace(wrong, right)

    dur = words[-1]["e"] if words else 0
    fillers = sum(1 for w in words if re.fullmatch(r"[嗯啊呃额哦唉诶哎嘛呢吧]+", w["w"]))
    pauses = sum(1 for l in lines for _ in re.finditer("〔停", l))
    (out / "字级.json").write_text(json.dumps({"video": str(video), "model": model, **(extra or {}),
                                               "words": words, "segments": segments},
                                              ensure_ascii=False, indent=1), encoding="utf-8")
    head = [f"# 逐字稿：{video.name}", "",
            f"时长 {mmss(dur)}，{len(words)} 个字词，单独语气词 {fillers} 个，停顿(≥{PAUSE}s) {pauses} 处，"
            f"低置信 ⟨?⟩ {sum(1 for w in words if w['p'] < LOWP)} 处；转写耗时 {cost:.0f} 秒；{note}。", ""]
    (out / "逐字稿.md").write_text("\n".join(head + lines) + "\n", encoding="utf-8")
    (out / "纠错记录.md").write_text("# 词典纠错\n\n" + ("\n".join(fixes) or "无") + "\n", encoding="utf-8")
    print(f"完成 {Path(video).name}：{cost:.0f}s，语气词 {fillers}，停顿 {pauses}", flush=True)


if __name__ == "__main__":
    main()
