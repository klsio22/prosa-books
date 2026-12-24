import sys
import numpy as np
import soundfile as sf
from kokoro import KPipeline

texto_path, saida_dir = sys.argv[1], sys.argv[2]
texto = open(texto_path, encoding="utf-8").read().strip()
pipe = KPipeline(lang_code="p", repo_id="hexgrad/Kokoro-82M")
for voz in ["pf_dora", "pm_alex", "pm_santa"]:
    partes = [audio for _, _, audio in pipe(texto, voice=voz, speed=1.0)]
    sf.write(f"{saida_dir}/{voz}.wav", np.concatenate(partes), 24000)
    print("ok", voz)
