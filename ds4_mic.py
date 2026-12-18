"""Micrófono de los audífonos del DS4 por Bluetooth.

Cómo funciona (descubierto con mic_probe.py):
  * Se arma enviando el reporte de control 0x11 con el byte 2 = 0xA1 (en vez de 0xA0) y ganancia
    de micrófono en el byte 23 (0x00-0x40). Hay que repetirlo (~cada 0.5 s); los reportes de audio
    que enviamos también deben llevar 0xA1 en el byte 2, o el control deja de mandar el micrófono.
  * El control responde con reportes de entrada 0x12..0x19 (tamaños 142..547). Byte 1 bit 7 = trae
    estado del control (bytes 3..73, como el 0x11); byte 2 bit 7 = trae audio.
  * Bloque de audio: [contador 2B LE][destino 0x01][tramas SBC]. Empieza en el byte 78 si hay
    estado, o en el 3 si no. Tramas SBC mono, 16 kHz, 16 bloques, 8 subbandas, bitpool 29 = 66 bytes
    (128 muestras = 8 ms). El contador avanza 1 por trama.
  * CRC32 de 0xA1 + reporte, en los últimos 4 bytes del largo propio de cada ID.

Prueba: python ds4_mic.py [segundos]  -> graba en mic_prueba.wav
"""
import ctypes
import subprocess
import sys
import threading
import time
import wave
import zlib
from ctypes import wintypes

import numpy as np

IN_SIZES = {0x11: 78, 0x12: 142, 0x13: 206, 0x14: 270, 0x15: 334, 0x16: 398, 0x17: 462, 0x18: 526, 0x19: 547}
MIC_RATE = 16000
SBC_SYNC = 0x9C
MIC_BIT = 0x40          # byte 32 de un reporte con estado: micrófono enchufado
MIC_MAX_GAIN = 0x40


def status_byte(raw):
    """Byte de estado (batería/cable/audífonos/micrófono) si el reporte trae estado; si no, None."""
    if len(raw) > 32 and raw[0] in IN_SIZES and raw[1] & 0x80:
        return raw[32]
    return None


def sbc_frame_len(hdr):
    """Largo de una trama SBC a partir de sus 3 primeros bytes."""
    b1, bitpool = hdr[1], hdr[2]
    blocks = (4, 8, 12, 16)[(b1 >> 4) & 3]
    mode = (b1 >> 2) & 3
    subbands = 8 if b1 & 1 else 4
    ch = 1 if mode == 0 else 2
    n = 4 + (4 * subbands * ch) // 8
    if mode in (0, 1):
        n += (blocks * ch * bitpool + 7) // 8
    else:
        n += ((subbands if mode == 3 else 0) + blocks * bitpool + 7) // 8
    return n


def parse_input(raw):
    """Devuelve (contador, [tramas]) si el reporte trae audio del micrófono; si no, None."""
    rid = raw[0]
    size = IN_SIZES.get(rid)
    if size is None or len(raw) < size or not raw[2] & 0x80:
        return None
    if zlib.crc32(b"\xA1" + raw[:size - 4]) != int.from_bytes(raw[size - 4:size], "little"):
        return None
    off = 78 if raw[1] & 0x80 else 3
    counter = int.from_bytes(raw[off:off + 2], "little")
    pos, frames = off + 3, []
    while pos + 3 <= size - 4 and raw[pos] == SBC_SYNC:
        n = sbc_frame_len(raw[pos:pos + 3])
        if pos + n > size - 4:
            break
        frames.append(raw[pos:pos + n])
        pos += n
    return (counter, frames) if frames else None


def read_mic(path, stop, on_frame, on_status=None):
    """Lee el micrófono con un handle propio hasta `stop`. Entrega tramas SBC en orden; si faltan
    unas pocas, repite la última para no cortar. `on_status(byte)` recibe el estado ~2 veces/s."""
    from ds4_audio import open_ds4
    from probe_ds4 import k32
    h = open_ds4(path)
    buf = ctypes.create_string_buffer(547)
    n = wintypes.DWORD()
    last_counter = last_frame = None
    next_status = 0.0
    stats = {"frames": 0, "lost": 0}
    try:
        while not stop.is_set():
            if not k32.ReadFile(h, buf, len(buf), ctypes.byref(n), None):
                break
            raw = buf.raw[:n.value]
            st = status_byte(raw)
            if st is not None and on_status and time.monotonic() >= next_status:
                next_status = time.monotonic() + 0.5
                on_status(st)
            got = parse_input(raw)
            if not got:
                continue
            counter, frames = got
            if last_counter is not None:
                gap = (counter - last_counter) & 0xFFFF
                if gap > 0x8000:                  # repetido o atrasado
                    continue
                if 0 < gap <= 8 and last_frame:
                    for _ in range(gap):
                        on_frame(last_frame)
                    stats["lost"] += gap
            for fr in frames:
                on_frame(fr)
            stats["frames"] += len(frames)
            last_counter = (counter + len(frames)) & 0xFFFF
            last_frame = frames[-1]
    finally:
        k32.CloseHandle(h)
    return stats


def find_ffmpeg():
    from ds4_audio import find_ffmpeg as f
    return f()


class MicDecoder:
    """Decodifica tramas SBC a PCM 16 kHz con ffmpeg; entrega bloques float32 a `on_pcm`."""

    def __init__(self, on_pcm):
        self.on_pcm = on_pcm
        self.proc = subprocess.Popen(
            [find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-f", "sbc", "-i", "pipe:0",
             "-f", "s16le", "-ac", "1", "-ar", str(MIC_RATE), "-flush_packets", "1", "pipe:1"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        threading.Thread(target=self._read, daemon=True).start()

    def feed(self, frame):
        try:
            self.proc.stdin.write(frame)
        except (BrokenPipeError, OSError, ValueError):   # ValueError: ya cerrado al terminar
            pass

    def _read(self):
        rest = b""
        while True:
            try:
                chunk = self.proc.stdout.read(512)
            except (OSError, ValueError):
                break
            if not chunk:
                break
            chunk = rest + chunk
            cut = len(chunk) & ~1
            rest = chunk[cut:]
            self.on_pcm(np.frombuffer(chunk[:cut], "<i2").astype(np.float32) / 32768)

    def close(self):
        try:
            self.proc.stdin.close()
        except OSError:
            pass
        try:
            self.proc.wait(2)
        except subprocess.TimeoutExpired:
            self.proc.kill()


class Ds4Mic:
    """Arma el micrófono por su cuenta (cuando no está corriendo el envío de audio)."""

    def __init__(self, path, on_frame, on_status=None, gain=0x20, rgb=(0x30, 0x00, 0x40), poll=8):
        from ds4_audio import enable_full_mode, open_ds4
        from tone_test import control_block
        self.path, self.on_frame, self.on_status = path, on_frame, on_status
        self.h_w = open_ds4(path)
        enable_full_mode(self.h_w)
        self.ctrl = control_block(0x40, rgb)
        self.ctrl[1] = 0xC0 | poll
        self.ctrl[2] = 0xA1
        self.set_gain(gain)
        self.stop = threading.Event()
        self.lock = threading.Lock()

    def set_gain(self, gain):
        self.ctrl[23] = max(0, min(MIC_MAX_GAIN, int(gain)))

    def _send_ctrl(self):
        from probe_ds4 import k32
        from tone_test import with_crc
        data = with_crc(self.ctrl)
        w = wintypes.DWORD()
        with self.lock:
            return k32.WriteFile(self.h_w, data, len(data), ctypes.byref(w), None)

    def start(self):
        self._send_ctrl()
        threading.Thread(target=self._keepalive, daemon=True).start()
        threading.Thread(target=read_mic, args=(self.path, self.stop, self.on_frame, self.on_status),
                         daemon=True).start()

    def _keepalive(self):
        while not self.stop.wait(0.5):
            if not self._send_ctrl():
                self.stop.set()

    def close(self, restore_rgb=(0, 0, 0x20)):
        from probe_ds4 import k32
        self.stop.set()
        self.ctrl[2] = 0xA0
        self.ctrl[23] = 0
        self.ctrl[8:11] = bytes(restore_rgb)
        self._send_ctrl()
        k32.CloseHandle(self.h_w)


def main():
    from probe_ds4 import find_ds4_path
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 5
    gain = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x20
    paths = find_ds4_path()
    if not paths:
        sys.exit("No encontré el DS4 por Bluetooth.")
    pcm, frames = [], [0]

    def count(fr):
        frames[0] += 1
        dec.feed(fr)

    dec = MicDecoder(pcm.append)
    mic = Ds4Mic(paths[0], count, gain=gain)
    mic.start()
    print(f"Grabando {secs:.0f} s del micrófono del DS4 (ganancia 0x{gain:02X})...")
    t0 = time.time()
    while time.time() - t0 < secs:
        time.sleep(0.5)
        if pcm:
            x = np.concatenate(pcm[-20:])
            print(f"  nivel {20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9):6.1f} dBFS, tramas {frames[0]}")
    mic.close()
    dec.close()
    x = np.concatenate(pcm) if pcm else np.zeros(0, np.float32)
    with wave.open("mic_prueba.wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(MIC_RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    print(f"Listo: {len(x) / MIC_RATE:.1f} s en mic_prueba.wav; tramas {frames[0]} (esperadas ~{secs * 125:.0f}), "
          f"saturadas {int((np.abs(x) > 0.99).sum())}")


if __name__ == "__main__":
    main()
