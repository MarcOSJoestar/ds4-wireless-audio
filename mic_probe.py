"""Sonda del micrófono: registra qué reportes de entrada manda el DS4 en distintas situaciones.

Uso: python mic_probe.py      (con los audífonos con micrófono enchufados al control)
Guarda volcados en mic_probe_dump.txt.
"""
import collections
import ctypes
import threading
import time
from ctypes import wintypes

from ds4_audio import enable_full_mode, open_ds4
from probe_ds4 import find_ds4_path, k32
from sbc_tone import build_frame
from tone_test import control_block, with_crc

winmm = ctypes.WinDLL("winmm")


class Reader(threading.Thread):
    def __init__(self, path):
        super().__init__(daemon=True)
        self.h = open_ds4(path)
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.counts = collections.Counter()
        self.samples = collections.defaultdict(list)
        self.status = None

    def take(self):
        with self.lock:
            c, s = self.counts, self.samples
            self.counts, self.samples = collections.Counter(), collections.defaultdict(list)
        return c, s

    def run(self):
        buf = ctypes.create_string_buffer(547)
        n = wintypes.DWORD()
        while not self.stop.is_set():
            if not k32.ReadFile(self.h, buf, len(buf), ctypes.byref(n), None):
                break
            raw = buf.raw[:n.value]
            rid = raw[0]
            # Último byte distinto de cero: tamaño "real" del contenido.
            last = max((i for i, b in enumerate(raw) if b), default=0)
            with self.lock:
                self.counts[rid] += 1
                if rid == 0x11:
                    self.status = raw[32]
                    if last > 80:          # ¿hay datos más allá del reporte normal de 78 bytes?
                        self.counts["0x11 con datos extra"] += 1
                        if len(self.samples["0x11x"]) < 3:
                            self.samples["0x11x"].append(raw[:last + 1])
                elif len(self.samples[rid]) < 5:
                    self.samples[rid].append(raw[:last + 1])
        k32.CloseHandle(self.h)


def main():
    paths = find_ds4_path()
    if not paths:
        raise SystemExit("No encontré el DS4 por Bluetooth.")
    h = open_ds4(paths[0])
    enable_full_mode(h)

    def send(rep):
        data = with_crc(rep)
        w = wintypes.DWORD()
        return k32.WriteFile(h, data, len(data), ctypes.byref(w), None)

    rd = Reader(paths[0])
    rd.start()
    time.sleep(0.5)
    st = rd.status
    print(f"Estado: {st if st is None else hex(st)}  audífonos={bool(st and st & 0x20)}  micrófono={bool(st and st & 0x40)}")
    dump = open("mic_probe_dump.txt", "w", encoding="utf-8")

    def report(name, secs):
        c, s = rd.take()
        rates = ", ".join(f"{k if isinstance(k, str) else hex(k)}: {v / secs:.0f}/s" for k, v in c.items())
        print(f"[{name}] {rates}")
        dump.write(f"=== {name}: {rates}\n")
        for k, lst in s.items():
            for raw in lst:
                dump.write(f"{k if isinstance(k, str) else hex(k)} ({len(raw)}B): {raw.hex(' ')}\n")
        dump.flush()

    ctrl = control_block(0x40, (0x30, 0x00, 0x40))
    ctrl[1] = 0xC0 | 8

    ctrl[23] = 0x40                      # ganancia del micrófono (máximo 0x40)
    silence = build_frame(0, bitpool=25, channels=2)
    period = 2 * 128 / 32000
    winmm.timeBeginPeriod(1)

    def phase(name, secs, mode, audio):
        """mode = byte 2 (0xA0 normal, 0xA1 = micrófono armado). Reenvía el control cada 0.5 s."""
        ctrl[2] = mode
        send(ctrl)
        rd.take()
        counter, t0 = 0, time.perf_counter()
        t_next, next_ctrl = t0, t0 + 0.5
        while time.perf_counter() - t0 < secs:
            if time.perf_counter() >= next_ctrl:
                send(ctrl)
                next_ctrl += 0.5
            if audio:
                rep = bytearray(270)
                rep[0:3] = bytes([0x14, 0x40 | 8, mode])
                rep[3:5] = (counter & 0xFFFF).to_bytes(2, "little")
                rep[5] = 0x24
                rep[6:6 + 2 * len(silence)] = silence * 2
                send(rep)
                counter += 2
                t_next += period
            else:
                t_next += 0.05
            d = t_next - time.perf_counter()
            if d > 0:
                time.sleep(d)
        report(name, secs)

    phase("A control 0xA0", 3, 0xA0, False)
    phase("B control 0xA1 (mic armado)", 4, 0xA1, False)
    phase("C audio a audífonos con 0xA1", 5, 0xA1, True)
    phase("D audio a audífonos con 0xA0", 3, 0xA0, True)
    winmm.timeEndPeriod(1)
    ctrl[2] = 0xA0

    rd.stop.set()
    ctrl[23] = 0x00
    ctrl[8:11] = b"\x00\x00\x20"
    send(ctrl)
    k32.CloseHandle(h)
    dump.close()
    print("Volcado en mic_probe_dump.txt")


if __name__ == "__main__":
    main()
