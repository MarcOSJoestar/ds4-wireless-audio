"""Generador mínimo de tramas SBC con un tono, sin filtro de análisis.

Un valor constante en la subbanda k produce, tras el filtro de síntesis del decodificador,
un tono cerca de (2k+1) * fs / (4 * subbandas). Con fs=32 kHz, 8 subbandas y k=0: ~1 kHz.

Parámetros fijos (los del DS4 por Bluetooth): 32 kHz, 16 bloques, canal dual, SNR,
8 subbandas, bitpool 25 -> tramas de 112 bytes.
"""
import math

FS_CODE, BLOCKS_CODE, MODE_DUAL, ALLOC_SNR, SB8 = 0b01, 0b11, 0b01, 1, 1
BLOCKS, SUBBANDS, CHANNELS, BITPOOL = 16, 8, 2, 25


def frame_length(bitpool=BITPOOL, channels=CHANNELS):
    return 4 + (4 * SUBBANDS * channels) // 8 + math.ceil(BLOCKS * channels * bitpool / 8)


def crc8(data_bits):
    crc = 0x0F
    for bit in data_bits:
        top = ((crc >> 7) & 1) ^ bit
        crc = (crc << 1) & 0xFF
        if top:
            crc ^= 0x1D
    return crc


def byte_bits(b, n=8):
    return [(b >> (n - 1 - i)) & 1 for i in range(n)]


def bit_alloc_snr(scale_factors, bitpool):
    """Asignación SNR: bitneed = factor de escala (A2DP spec 12.6.3)."""
    return _alloc_from_bitneed(list(scale_factors), bitpool)


def bit_alloc_loudness(scale_factors, bitpool):
    """Asignación 'loudness' para 32 kHz, 8 subbandas."""
    offset8_32k = [-3, 0, 0, 0, 0, 0, 1, 2]
    bitneed = []
    for sb, sf in enumerate(scale_factors):
        if sf == 0:
            bitneed.append(-5)
        else:
            loud = sf - offset8_32k[sb]
            bitneed.append(loud // 2 if loud > 0 else loud)
    # Reutiliza el resto del algoritmo con bitneed ya calculado.
    return _alloc_from_bitneed(bitneed, bitpool)


def _alloc_from_bitneed(bitneed, bitpool):
    nsb = len(bitneed)
    bitcount = slicecount = 0
    bitslice = max(bitneed) + 1
    while True:
        bitslice -= 1
        bitcount += slicecount
        slicecount = 0
        for bn in bitneed:
            if bitslice + 1 < bn < bitslice + 16:
                slicecount += 1
            elif bn == bitslice + 1:
                slicecount += 2
        if bitcount + slicecount >= bitpool:
            break
    if bitcount + slicecount == bitpool:
        bitcount += slicecount
        bitslice -= 1
    bits = [0 if bn < bitslice + 2 else min(bn - bitslice, 16) for bn in bitneed]
    sb = 0
    while bitcount < bitpool and sb < nsb:
        if 2 <= bits[sb] < 16:
            bits[sb] += 1
            bitcount += 1
        elif bitneed[sb] == bitslice + 1 and bitpool > bitcount + 1:
            bits[sb] = 2
            bitcount += 2
        sb += 1
    sb = 0
    while bitcount < bitpool and sb < nsb:
        if bits[sb] < 16:
            bits[sb] += 1
            bitcount += 1
        sb += 1
    return bits


def build_frame(amplitude, subband=0, alloc_snr=True, bitpool=BITPOOL, channels=CHANNELS):
    """Trama SBC con un valor constante `amplitude` en `subband` en ambos canales."""
    values = [0.0] * SUBBANDS
    values[subband] = float(amplitude)
    sfs = []
    for v in values:
        sf = 0
        while abs(v) >= 2 ** (sf + 1) and sf < 15:
            sf += 1
        sfs.append(sf)
    alloc = bit_alloc_snr if alloc_snr else bit_alloc_loudness
    bits = alloc(sfs, bitpool)

    h1 = (FS_CODE << 6) | (BLOCKS_CODE << 4) | ((MODE_DUAL if channels == 2 else 0) << 2) | ((1 if alloc_snr else 0) << 1) | SB8
    sf_bits = []
    for _ch in range(channels):
        for sf in sfs:
            sf_bits += byte_bits(sf, 4)
    crc = crc8(byte_bits(h1) + byte_bits(bitpool) + sf_bits)

    out = byte_bits(0x9C) + byte_bits(h1) + byte_bits(bitpool) + byte_bits(crc) + sf_bits
    for _blk in range(BLOCKS):
        for _ch in range(channels):
            for sb in range(SUBBANDS):
                nb = bits[sb]
                if not nb:
                    continue
                levels = (1 << nb) - 1
                scale = 2.0 ** (sfs[sb] + 1)
                q = round(((values[sb] / scale + 1.0) * levels - 1.0) / 2.0)
                out += byte_bits(max(0, min(levels, q)), nb)
    while len(out) % 8:
        out.append(0)
    data = bytes(int("".join(map(str, out[i:i + 8])), 2) for i in range(0, len(out), 8))
    length = frame_length(bitpool, channels)
    assert len(data) <= length, (len(data), length)
    return data + bytes(length - len(data))


if __name__ == "__main__":
    f = build_frame(3000)
    print(f"Trama de {len(f)} bytes (esperado {frame_length()}):", f[:16].hex(" "))
