"""Mide los cortes del parlante del DS4 grabándolo con el micrófono de la PC.

Para cada ajuste de ritmo (--speed-ppm) reproduce una melodía continua en el DS4, la graba con el
micrófono predeterminado y cuenta los huecos de sonido. Pon el control pegado al micrófono de la
notebook y evita ruidos durante la prueba.

Uso: python medir_cortes.py [segundos_por_valor] ppm1 ppm2 ...
"""
import os
import subprocess
import sys
import threading

import numpy as np
import soundcard as sc

HERE = os.path.dirname(os.path.abspath(__file__))
RATE = 32000
WIN = 0.01   # ventanas de 10 ms


def make_melody(seconds):
    """Melodía sin silencios: 4 notas de 0,5 s en bucle (no estacionaria, para que el supresor de
    ruido del micrófono no la atenúe)."""
    path = os.path.join(HERE, f"melodia_{int(seconds)}s.wav")
    if not os.path.exists(path):
        from ds4_audio import find_ffmpeg
        expr = "0.6*sin(2*PI*(392+98*mod(floor(t*2),4))*t)"
        subprocess.run([find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
                        "-i", f"aevalsrc='{expr}':s={RATE}:d={seconds}", path], check=True)
    return path


def band_energy(x):
    """Energía en 300-1000 Hz por ventana de 10 ms."""
    n = int(RATE * WIN)
    frames = x[: len(x) // n * n].reshape(-1, n)
    spec = np.abs(np.fft.rfft(frames * np.hanning(n), axis=1)) ** 2
    freqs = np.fft.rfftfreq(n, 1 / RATE)
    band = (freqs >= 300) & (freqs <= 1000)
    return spec[:, band].sum(axis=1)


def count_cuts(energy, skip_start=2.0, skip_end=1.5):
    e = energy[int(skip_start / WIN): len(energy) - int(skip_end / WIN)]
    if len(e) == 0:
        return 0, 0.0, 0.0
    ref = np.median(e)
    # Referencia local (mediana de ±250 ms) para no confundir notas más bajas con cortes.
    k = int(0.25 / WIN)
    padded = np.pad(e, k, mode="edge")
    local = np.array([np.median(padded[i:i + 2 * k + 1]) for i in range(len(e))])
    low = e < local * 0.1           # caída de más de 10 dB respecto a su entorno
    cuts, total, run = 0, 0, 0
    for v in low:
        if v:
            run += 1
        else:
            if run >= 2:            # al menos 20 ms seguidos
                cuts += 1
                total += run
            run = 0
    if run >= 2:
        cuts += 1
        total += run
    snr = 10 * np.log10(ref / max(np.percentile(e, 1), 1e-12))
    return cuts, total * WIN, snr


def run_one(extra_args, melody, seconds):
    mic = sc.default_microphone()
    recorded = []
    done = threading.Event()

    def rec():
        try:
            with mic.recorder(samplerate=RATE, channels=1, blocksize=1024) as r:
                while not done.is_set():
                    recorded.append(r.record(numframes=RATE // 10)[:, 0])
        except Exception as exc:  # noqa: BLE001 - mostrar cualquier falla de grabación
            print(f"  [error de grabación: {exc!r}]", flush=True)

    t = threading.Thread(target=rec, daemon=True)
    t.start()
    import time
    time.sleep(1.2)                   # 1 s de ruido de fondo, con el control en silencio
    subprocess.run([sys.executable, os.path.join(HERE, "ds4_audio.py"), "--file", melody,
                    "--rgb", "FFFFFF"] + extra_args, cwd=HERE, capture_output=True)
    done.set()
    t.join(timeout=2)
    x = np.concatenate(recorded) if recorded else np.zeros(1)
    e = band_energy(x)
    noise = np.median(e[10:int(1.0 / WIN)]) if len(e) > int(1.0 / WIN) else 0.0
    cuts, cut_time, _ = count_cuts(e, skip_start=3.2)
    play = e[int(3.2 / WIN):-int(1.5 / WIN)]
    snr = 10 * np.log10(np.median(play) / max(noise, 1e-12)) if len(play) else 0.0
    return x, (cuts, cut_time, snr)


def save_wav(path, x):
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def main():
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 40
    # Cada configuración: "etiqueta=opciones de ds4_audio.py", p. ej. "paso4=--counter-step 4"
    configs = [c.split("=", 1) for c in sys.argv[2:]] or [["base", ""]]
    melody = make_melody(seconds)
    print(f"Micrófono: {sc.default_microphone().name}")
    print(f"{'config':>14} {'cortes':>7} {'tiempo cortado':>15} {'contraste':>10}")
    for label, opts in configs:
        x, (cuts, cut_time, snr) = run_one(opts.split(), melody, seconds)
        os.makedirs(os.path.join(HERE, "grabaciones"), exist_ok=True)
        save_wav(os.path.join(HERE, "grabaciones", f"{label}.wav"), x)
        warn = "  <- NO CONFIABLE (contraste bajo)" if snr < 15 else ""
        print(f"{label:>14} {cuts:>7} {cut_time:>13.2f} s {snr:>8.1f} dB{warn}", flush=True)
    print("\n'contraste' = melodía frente al ruido de fondo; bajo 15 dB el micrófono no oye bien el control.")


if __name__ == "__main__":
    main()
