#!/usr/bin/env python3
"""FunASR Paraformer-zh（+fsmn-vad +ct-punc）本地转写 -> 和 listen.py 同格式的 字级.json / 逐字稿.md。对比测试用。

用法：$PY paraformer_asr.py 视频 输出目录 [--no-hotword]
平时用 listen.py（默认引擎就是它）；本文件也可单独跑。热词 = 专有名词词典「正确写法」一列。
"""
import re, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import listen  # noqa: E402

PUNC = re.compile(r"[，。？！、,.?!；;：:]")


def hotwords():
    """词典「正确写法」一列（去重），空格分隔，作为 SeACo-Paraformer 热词。"""
    return " ".join(dict.fromkeys(r for _, r in listen.load_dict()))


def transcribe(src, use_hotword=True, hotword_file=None):
    """返回 (segments, 识别耗时秒, 模型说明)；segments 为 whisper 格式。"""
    import logging
    logging.disable(logging.WARNING)
    from funasr import AutoModel
    m = AutoModel(model="paraformer-zh", vad_model="fsmn-vad", punc_model="ct-punc", device="cpu",
                  disable_update=True, disable_pbar=True, log_level="ERROR")
    t0 = time.time()
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "a.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000",
                        "-c:a", "pcm_s16le", str(wav)], check=True)
        words = hotwords().split() if use_hotword else []
        if use_hotword and hotword_file:          # 追加外部热词表（一行一个），如 学校宝典热词.txt
            words += [x.strip() for x in Path(hotword_file).read_text(encoding="utf-8").splitlines() if x.strip()]
        kw = {}
        if words:                                  # 一行一个写进文件再传，含空格的英文校名也不会被拆开
            hwf = Path(td) / "hotword.txt"
            hwf.write_text("\n".join(dict.fromkeys(words)), encoding="utf-8")
            kw["hotword"] = str(hwf)
        res = m.generate(input=str(wav), batch_size_s=300, sentence_timestamp=True, **kw)
    cost = time.time() - t0
    segs = []
    for s in res[0].get("sentence_info", []):
        toks = [t for t in re.findall(r"[一-鿿]|[A-Za-z']+|\d+", PUNC.sub(" ", s["text"]))]
        ts = s.get("timestamp") or []
        n = min(len(toks), len(ts))
        ws = [{"word": toks[i], "start": ts[i][0] / 1000, "end": ts[i][1] / 1000, "probability": 1.0} for i in range(n)]
        if ws:
            segs.append({"start": s["start"] / 1000, "end": s["end"] / 1000, "text": s["text"], "words": ws})
    return segs, cost, "funasr paraformer-zh(SeACo)+fsmn-vad+ct-punc" + ("，热词" if use_hotword else "")


def main():
    src, out = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser()
    hw = "--no-hotword" not in sys.argv
    segs, cost, model = transcribe(src, hw)
    listen.write_outputs(src, out, segs, cost, model, f"Paraformer 本地{'，热词开' if hw else '，热词关'}",
                         {"engine": "paraformer", "hotword": hw})


if __name__ == "__main__":
    main()
