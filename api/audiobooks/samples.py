"""Make one short sample per Kokoro pt-BR voice, from a neutral sentence (never book text).

Run once (offline, the model must be in the models volume):
    docker compose run --rm worker python -m audiobooks.samples
"""

import logging
import os
from pathlib import Path

SENTENCE = (
    "Olá! Esta é uma amostra da minha voz. Posso ler o seu livro do começo ao fim, um capítulo de cada vez."
)
VOICES = ("pf_dora", "pm_alex", "pm_santa")
RATE = 24000

log = logging.getLogger("audiobooks.samples")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # Heavy imports only here, so the API never loads torch.
    import numpy as np
    import soundfile as sf
    from kokoro import KPipeline

    out = Path(os.environ.get("SAMPLES_DIR", "/models/samples"))
    out.mkdir(parents=True, exist_ok=True)
    pipe = KPipeline(lang_code="p", repo_id="hexgrad/Kokoro-82M")
    for voice in VOICES:
        audio = np.concatenate([a for _, _, a in pipe(SENTENCE, voice=voice, speed=1.0)])
        target = out / f"{voice}.wav"
        sf.write(target, audio, RATE)
        log.info("sample %s: %.1f s", voice, len(audio) / RATE)


if __name__ == "__main__":
    main()
