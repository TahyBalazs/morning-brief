"""Render a bilingual Morning Brief script to MP3.

Usage: python3 render.py SCRIPT.txt OUT.mp3 MODEL_DIR

Script format: paragraphs separated by blank lines.
  [HU]     switch to Hungarian (Supertonic 3, HU_VOICE below)
  [EN]     switch to English  (Kokoro voice af_sarah)
  [PAUSE]  soft two-note chime between news items
The script starts in Hungarian unless the first marker says otherwise.

MODEL_DIR must contain:
  kokoro-v1.0.onnx, voices-v1.0.bin
  sherpa-onnx-supertonic-3-tts-int8-2026-05-11/
"""
import json, os, re, subprocess, sys, tempfile, wave
import numpy as np, soundfile as sf, onnxruntime as ort
from kokoro_onnx import Kokoro
import sherpa_onnx

script, out, model_dir = sys.argv[1], sys.argv[2], sys.argv[3]
SR = 24000
HU_VOICE = 0       # Supertonic speaker 0-9 (0 = female, 5 = male)
HU_SPEED = 0.90    # lower = slower
EN_SPEED = 0.86
GAP = {"HU": 0.40, "EN": 0.35}   # silence between sentences, seconds
EN_FILTER = "asetrate={sr}*0.92,aresample=44100,atempo=1.087"

so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 2
kokoro = Kokoro.from_session(ort.InferenceSession(os.path.join(model_dir, "kokoro-v1.0.onnx"), so,
                             providers=["CPUExecutionProvider"]), os.path.join(model_dir, "voices-v1.0.bin"))
_d = os.path.join(model_dir, "sherpa-onnx-supertonic-3-tts-int8-2026-05-11", "")
hu_tts = sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
    supertonic=sherpa_onnx.OfflineTtsSupertonicModelConfig(
        duration_predictor=_d + "duration_predictor.int8.onnx", text_encoder=_d + "text_encoder.int8.onnx",
        vector_estimator=_d + "vector_estimator.int8.onnx", vocoder=_d + "vocoder.int8.onnx",
        tts_json=_d + "tts.json", unicode_indexer=_d + "unicode_indexer.bin", voice_style=_d + "voice.bin"),
    num_threads=os.cpu_count() or 2)))
HU_SR = hu_tts.sample_rate

def silence(sec, sr): return np.zeros(int(sr * sec), dtype=np.float32)

# English pronunciation of foreign names: {"Name": "IPA"} in names.json next to this file
_nf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "names.json")
NAMES = json.load(open(_nf, encoding="utf-8")) if os.path.exists(_nf) else {}
NAME_RE = re.compile("(" + "|".join(re.escape(n) for n in sorted(NAMES, key=len, reverse=True)) + r")(?!\w)") if NAMES else None

def phonemes(text):
    out = []
    for part in (NAME_RE.split(text) if NAME_RE else [text]):
        if part in NAMES: out.append(NAMES[part])
        elif part.startswith("'s") and out: out.append("z " + kokoro.tokenizer.phonemize(part[2:], "en-us").strip())
        elif part.strip():
            p = kokoro.tokenizer.phonemize(part, "en-us").strip()
            if p[:1] not in ".,;:!?'" and out: out.append(" ")
            out.append(p + (" " if part[-1:].isspace() else ""))
    return re.sub(r"\s+", " ", "".join(out)).strip()

# Optional check of each Hungarian sentence with Whisper: the voice occasionally
# stutters (doubles a word), in which case another take is recorded.
_w = os.path.join(model_dir, "sherpa-onnx-whisper-turbo", "turbo-")
asr = sherpa_onnx.OfflineRecognizer.from_whisper(
    encoder=_w + "encoder.int8.onnx", decoder=_w + "decoder.int8.onnx", tokens=_w + "tokens.txt",
    language="hu", num_threads=os.cpu_count() or 2) if os.path.exists(_w + "tokens.txt") else None

def stutters(audio, text):
    st = asr.create_stream()
    st.accept_waveform(HU_SR, np.concatenate([audio, silence(0.5, HU_SR)])); asr.decode_stream(st)
    clean = lambda t: re.sub(r"[^\w]+", " ", t.lower())
    dup = lambda t: len(re.findall(r"\b([^\W\d]+) (?=\1\b)", clean(t))) + len(re.findall(r"(\w{3,})(?=\1)", clean(t)))
    return dup(st.result.text) > dup(text)

def synth(lang, text):
    if lang == "EN":
        a, _ = kokoro.create(phonemes(text), voice="af_sarah", speed=EN_SPEED, lang="en-us", is_phonemes=True)
        return a.astype(np.float32)
    g = sherpa_onnx.GenerationConfig()
    g.sid, g.num_steps, g.speed = HU_VOICE, 12, HU_SPEED
    g.extra["lang"] = "hu"
    for take in range(4):
        a = np.asarray(hu_tts.generate(text, g).samples, dtype=np.float32)
        if asr is None or not stutters(a, text): return a
        print("retake:", text[:60], flush=True)
    return a

def chime(sr):
    """Soft rising two-note bell, with silence either side."""
    t = np.arange(int(sr * 1.5)) / sr
    out = np.zeros_like(t)
    for start, f in ((0.0, 659.26), (0.20, 987.77)):
        u = np.clip(t - start, 0, None)
        env = np.minimum(u / 0.008, 1) * np.exp(-u * 4.0)
        out += env * (np.sin(2*np.pi*f*u) + 0.25*np.sin(4*np.pi*f*u) * np.exp(-u * 5))
    out *= 0.11 * np.minimum((t[-1] - t) / 0.1, 1)
    return np.concatenate([silence(0.45, sr), out.astype(np.float32), silence(0.25, sr)])

td = tempfile.mkdtemp()
segments, run, lang = [], [], "HU"

def flush():
    global run
    if not run: return
    sr = SR if lang == "EN" else HU_SR
    raw, done = os.path.join(td, f"r{len(segments)}.wav"), os.path.join(td, f"s{len(segments)}.wav")
    sf.write(raw, np.concatenate(run), sr)
    af = EN_FILTER.format(sr=sr) if lang == "EN" else "aresample=44100"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-af", af, "-ar", "44100", "-ac", "1", done], check=True)
    segments.append(done); run = []

blocks = [b.strip() for b in re.split(r"\n\s*\n", open(script, encoding="utf-8").read()) if b.strip()]
for i, b in enumerate(blocks):
    sr = SR if lang == "EN" else HU_SR
    if b in ("[HU]", "[EN]"):
        flush(); lang = b[1:3]; continue
    if b == "[PAUSE]":
        run.append(chime(sr)); continue
    for s in re.split(r"(?<=[.!?])\s+", b):
        if s.strip():
            run.append(synth(lang, s)); run.append(silence(GAP[lang], sr))
    run.append(silence(0.45, sr))
    print(f"{i+1}/{len(blocks)} {lang}", flush=True)
flush()

lst = os.path.join(td, "list.txt")
with open(lst, "w") as f:
    for s in segments: f.write(f"file '{s}'\n")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                "-af", "adelay=600,apad=pad_dur=1,loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100",
                "-ac", "1", "-b:a", "64k", out], check=True)
print("done", out)
