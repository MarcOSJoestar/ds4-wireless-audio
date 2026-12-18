"""Envía un pitido de 1 kHz al parlante del DS4 por Bluetooth.

Uso: python tone_test.py [segundos] [--headset] [--loudness] [--mode 17|15] [--vol 0-79] [--amp N]
"""
import argparse
import ctypes
import sys
import time
import zlib
from ctypes import wintypes

from probe_ds4 import FILE_SHARE_RW, GENERIC_READ, GENERIC_WRITE, INVALID, OPEN_EXISTING, find_ds4_path, k32
from sbc_tone import build_frame

OUT_LEN = 547          # OutputReportByteLength que informa Windows
ERROR_INVALID_PARAMETER = 87
winmm = ctypes.WinDLL("winmm")


def with_crc(report):
    """Los últimos 4 bytes: CRC32 de 0xA2 + resto del reporte (little-endian)."""
    body = bytes(report[:-4])
    return body + zlib.crc32(b"\xA2" + body).to_bytes(4, "little")


def control_block(speaker_vol, rgb):
    """Bytes 1..77 del reporte 0x11 (sin ID)."""
    r = bytearray(78)
    r[0] = 0x11
    r[1], r[2], r[3], r[4] = 0xC0, 0xA0, 0xF3, 0x04
    r[8], r[9], r[10] = rgb
    r[21], r[22], r[23], r[24], r[25] = 0x43, 0x43, 0x00, speaker_vol, 0x85
    return r


class Writer:
    def __init__(self, handle):
        self.h = handle
        self.padded = False

    def send(self, report):
        for attempt in range(2):
            data = bytes(report) + (bytes(OUT_LEN - len(report)) if self.padded else b"")
            written = wintypes.DWORD()
            if k32.WriteFile(self.h, data, len(data), ctypes.byref(written), None):
                return True
            err = ctypes.get_last_error()
            if err == ERROR_INVALID_PARAMETER and not self.padded:
                self.padded = True
                print("  (Windows exige buffer de 547 bytes; relleno activado)")
                continue
            print(f"  WriteFile falló, error {err}")
            return False
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("seconds", nargs="?", type=float, default=3)
    ap.add_argument("--headset", action="store_true", help="enviar a auriculares (0x24) en vez de parlante (0x02)")
    ap.add_argument("--loudness", action="store_true", help="asignación loudness en vez de SNR")
    ap.add_argument("--mode", choices=["17", "15"], default="17")
    ap.add_argument("--vol", type=int, default=0x40, help="volumen del parlante (0-79)")
    ap.add_argument("--amp", type=float, default=3000, help="amplitud del tono en la subbanda")
    a = ap.parse_args()

    path = find_ds4_path()
    if not path:
        sys.exit("No encontré el DS4.")
    h = k32.CreateFileW(path[0], GENERIC_READ | GENERIC_WRITE, FILE_SHARE_RW, None, OPEN_EXISTING, 0, None)
    if h == INVALID:
        sys.exit(f"No se pudo abrir, error {ctypes.get_last_error()}")
    w = Writer(h)

    route = 0x24 if a.headset else 0x02
    beep = build_frame(a.amp, alloc_snr=not a.loudness)
    silence = build_frame(0, alloc_snr=not a.loudness)

    # 1) Control: volumen + barra de luz violeta como confirmación visual.
    print("Enviando reporte de control 0x11 (volumen, luz violeta)...")
    if not w.send(with_crc(control_block(a.vol, (0x80, 0x00, 0xFF)))):
        sys.exit("No se pudo escribir el reporte de control.")

    frames_per_report = 4 if a.mode == "17" else 2
    period = frames_per_report * 128 / 32000     # 16 ms (0x17) u 8 ms (0x15)
    total = int(a.seconds / period)
    counter = 0
    winmm.timeBeginPeriod(1)
    print(f"Enviando pitidos (0x{a.mode}, destino {'auriculares' if a.headset else 'parlante'}) "
          f"durante {a.seconds:.0f} s...")
    t_next = time.perf_counter()
    errors = 0
    try:
        for i in range(total):
            # Patrón: 250 ms sonando / 250 ms silencio.
            on = (i * period) % 0.5 < 0.25
            audio = (beep if on else silence) * frames_per_report
            if a.mode == "17":
                rep = bytearray(462)
                rep[0:3] = b"\x17\x40\xA0"
                rep[3:5] = (counter & 0xFFFF).to_bytes(2, "little")
                rep[5] = route
                rep[6:6 + len(audio)] = audio
            else:
                rep = bytearray(334)
                rep[0:78] = control_block(a.vol, (0x80, 0x00, 0xFF))
                rep[0] = 0x15
                rep[78:80] = (counter & 0xFFFF).to_bytes(2, "little")
                rep[80] = route
                rep[81:81 + len(audio)] = audio
            counter += frames_per_report
            if not w.send(with_crc(rep)):
                errors += 1
                if errors > 5:
                    break
            t_next += period
            delay = t_next - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
    finally:
        winmm.timeEndPeriod(1)
        k32.CloseHandle(h)
    print(f"Listo: {total} reportes, {errors} errores, relleno={'sí' if w.padded else 'no'}.")


if __name__ == "__main__":
    main()
