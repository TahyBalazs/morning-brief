"""Render a bilingual Morning Brief script to MP3.

Usage: python3 render.py SCRIPT.txt OUT.mp3 MODEL_DIR

Script format: paragraphs separated by blank lines.
  [HU]     switch to Hungarian (Piper voice hu_HU-berta-medium)
  [EN]     switch to English  (Kokoro voice af_sarah)
  [PAUSE]  longer pause
The script starts in Hungarian unless the first marker says otherwise.

MODEL_DIR must contain:
  kokoro-v1.0.onnx, voices-v1.0.bin
  vits-piper-hu_HU-berta-medium/hu_HU-berta-medium.onnx (+ .onnx.json)
"""
import os, re, subprocess, sys, tempfile, wave
import numpy as np, soundfile as sf, onnxruntime as ort
from kokoro_onnx import Kokoro
from piper import PiperVoice, SynthesisConfig

script, out, model_dir = sys.argv[1], sys.argv[2], sys.argv[3]
SR = 24000
# per-language voice settings: (pitch factor, tempo compensation)
FILTERS = {"EN": "asetrate={sr}*0.92,aresample=24000,atempo=1.087",
           "HU": "asetrate={sr}*0.94,aresample=24000,atempo=1.064"}

so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 2
kokoro = Kokoro.from_session(ort.InferenceSession(os.path.join(model_dir, "kokoro-v1.0.onnx"), so,
                             providers=["CPUExecutionProvider"]), os.path.join(model_dir, "voices-v1.0.bin"))
hu_voice = PiperVoice.load(os.path.join(model_dir, "vits-piper-hu_HU-berta-medium", "hu_HU-berta-medium.onnx"))
HU_SR = hu_voice.config.sample_rate

def silence(sec, sr): return np.zeros(int(sr * sec), dtype=np.float32)

def synth(lang, text):
    if lang == "EN":
        a, _ = kokoro.create(text, voice="af_sarah", speed=0.95, lang="en-us")
        return a.astype(np.float32)
    chunks = [c.audio_float_array for c in hu_voice.synthesize(text, syn_config=SynthesisConfig(length_scale=1.05))]
    return np.concatenate(chunks).astype(np.float32) if chunks else silence(0.1, HU_SR)

td = tempfile.mkdtemp()
segments, run, lang = [], [], "HU"

def flush():
    global run
    if not run: return
    sr = SR if lang == "EN" else HU_SR
    raw, done = os.path.join(td, f"r{len(segments)}.wav"), os.path.join(td, f"s{len(segments)}.wav")
    sf.write(raw, np.concatenate(run), sr)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-af", FILTERS[lang].format(sr=sr), "-ac", "1", done], check=True)
    segments.append(done); run = []

blocks = [b.strip() for b in re.split(r"\n\s*\n", open(script, encoding="utf-8").read()) if b.strip()]
for i, b in enumerate(blocks):
    sr = SR if lang == "EN" else HU_SR
    if b in ("[HU]", "[EN]"):
        flush(); lang = b[1:3]; continue
    if b == "[PAUSE]":
        run.append(silence(0.9, sr)); continue
    for s in re.split(r"(?<=[.!?])\s+", b):
        if s.strip():
            run.append(synth(lang, s)); run.append(silence(0.18, sr))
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
