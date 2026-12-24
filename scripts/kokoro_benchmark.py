import sys, time
import numpy as np
from kokoro import KPipeline

texto = open(sys.argv[1], encoding="utf-8").read().strip()
pipe = KPipeline(lang_code="p", repo_id="hexgrad/Kokoro-82M")
list(pipe("Aquecimento.", voice="pm_santa"))
t0 = time.time()
audio = np.concatenate([a for _, _, a in pipe(texto, voice="pm_santa", speed=1.0)])
dt = time.time() - t0
dur = len(audio) / 24000
print(f"palavras={len(texto.split())} audio={dur:.1f}s geracao={dt:.1f}s fator={dur/dt:.2f}x tempo_real")
