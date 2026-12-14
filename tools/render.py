"""Render a Morning Brief script to MP3.

Usage: python3 render.py SCRIPT.txt OUT.mp3 MODEL_DIR
Paragraphs are separated by blank lines; a line "[PAUSE]" inserts a longer pause.
Voice: Kokoro af_sarah, slightly slowed, pitch lowered ~1.4 semitones.
"""
import re, subprocess, sys, tempfile, os
import numpy as np, soundfile as sf, onnxruntime as ort
from kokoro_onnx import Kokoro

VOICE, SPEED, SR = "af_sarah", 0.95, 24000
script, out, model_dir = sys.argv[1], sys.argv[2], sys.argv[3]
so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 2
sess = ort.InferenceSession(os.path.join(model_dir, "kokoro-v1.0.onnx"), so, providers=["CPUExecutionProvider"])
k = Kokoro.from_session(sess, os.path.join(model_dir, "voices-v1.0.bin"))

def silence(sec): return np.zeros(int(SR * sec), dtype=np.float32)

blocks = [b.strip() for b in re.split(r"\n\s*\n", open(script, encoding="utf-8").read()) if b.strip()]
parts = [silence(0.6)]
for i, b in enumerate(blocks):
    if b == "[PAUSE]":
        parts.append(silence(0.9)); continue
    # synthesise sentence groups to keep chunks short
    sents = re.split(r"(?<=[.!?])\s+", b)
    for s in sents:
        if not s.strip(): continue
        audio, sr = k.create(s, voice=VOICE, speed=SPEED, lang="en-us")
        parts.append(audio.astype(np.float32)); parts.append(silence(0.18))
    parts.append(silence(0.45))
    print(f"{i+1}/{len(blocks)}", flush=True)
parts.append(silence(1.0))

with tempfile.TemporaryDirectory() as td:
    wav = os.path.join(td, "raw.wav")
    sf.write(wav, np.concatenate(parts), SR)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-af",
                    "asetrate=24000*0.92,aresample=44100,atempo=1.087,loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ac", "1", "-b:a", "64k", out], check=True)
print("done", out)
