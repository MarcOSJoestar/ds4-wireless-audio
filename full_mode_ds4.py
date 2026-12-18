"""Activa el modo completo del DS4 por Bluetooth (leyendo el feature 0x02, como la PS4)
y registra qué reportes de entrada manda el control durante unos segundos."""
import collections
import ctypes
import sys
import time
from ctypes import wintypes

from probe_ds4 import (FILE_SHARE_RW, GENERIC_READ, GENERIC_WRITE, HIDP_CAPS, INVALID, OPEN_EXISTING,
                       find_ds4_path, hid, k32)

SECONDS = float(sys.argv[1]) if len(sys.argv) > 1 else 6


def main():
    paths = find_ds4_path()
    if not paths:
        sys.exit("No encontré el DS4.")
    h = k32.CreateFileW(paths[0], GENERIC_READ | GENERIC_WRITE, FILE_SHARE_RW, None, OPEN_EXISTING, 0, None)
    if h == INVALID:
        sys.exit(f"No se pudo abrir, error {ctypes.get_last_error()}")

    pp = ctypes.c_void_p()
    hid.HidD_GetPreparsedData(h, ctypes.byref(pp))
    caps = HIDP_CAPS()
    hid.HidP_GetCaps(pp, ctypes.byref(caps))
    hid.HidD_FreePreparsedData(pp)

    feat = ctypes.create_string_buffer(caps.FeatureReportByteLength)
    feat[0] = 0x02
    ok = hid.HidD_GetFeature(h, feat, len(feat))
    print("Feature 0x02 (calibración):", "OK" if ok else f"falló, error {ctypes.get_last_error()}")
    if ok:
        print("  ", feat.raw[:37].hex(" "))

    counts = collections.Counter()
    samples = {}
    buf = ctypes.create_string_buffer(caps.InputReportByteLength)
    read = wintypes.DWORD()
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < SECONDS:
        if not k32.ReadFile(h, buf, len(buf), ctypes.byref(read), None):
            print("ReadFile falló, error", ctypes.get_last_error())
            break
        data = buf.raw[: read.value]
        rid = data[0]
        counts[rid] += 1
        if rid not in samples or (rid != 0x01 and rid != 0x11 and counts[rid] <= 3):
            samples.setdefault(rid, []).append(data)
    elapsed = time.perf_counter() - t0
    k32.CloseHandle(h)

    print(f"\nReportes recibidos en {elapsed:.1f} s:")
    for rid, n in sorted(counts.items()):
        print(f"  0x{rid:02X}: {n} ({n / elapsed:.0f}/s)")
    for rid, lst in sorted(samples.items()):
        for d in lst:
            nz = len(d.rstrip(b"\0"))
            print(f"\n  Muestra 0x{rid:02X} (datos útiles hasta byte {nz}):")
            print("   ", d[:min(max(nz, 16), 96)].hex(" "))


if __name__ == "__main__":
    main()
