"""Convierte tramas SBC mono (las de ffmpeg) en tramas de canal dual (las que espera el DS4)
copiando el canal, sin recodificar: en modo dual cada canal usa la misma asignación que un mono."""
from sbc_tone import _alloc_from_bitneed, crc8

OFFSET8 = {0: [-2, 0, 0, 0, 0, 0, 0, 1], 1: [-3, 0, 0, 0, 0, 0, 1, 2],
           2: [-4, 0, 0, 0, 0, 0, 1, 2], 3: [-4, 0, 0, 0, 0, 0, 1, 2]}
OFFSET4 = {0: [-1, 0, 0, 0], 1: [-2, 0, 0, 1], 2: [-2, 0, 0, 1], 3: [-2, 0, 0, 1]}


class BitReader:
    def __init__(self, data, pos=0):
        self.v = int.from_bytes(data, "big")
        self.n = len(data) * 8
        self.pos = pos

    def read(self, k):
        self.pos += k
        return (self.v >> (self.n - self.pos)) & ((1 << k) - 1)


class BitWriter:
    def __init__(self):
        self.v = 0
        self.n = 0

    def write(self, value, k):
        self.v = (self.v << k) | (value & ((1 << k) - 1))
        self.n += k

    def bytes(self, length):
        pad = length * 8 - self.n
        return (self.v << pad).to_bytes(length, "big")


def alloc(sfs, bitpool, snr, freq, nsb):
    if snr:
        bitneed = list(sfs)
    else:
        offs = (OFFSET8 if nsb == 8 else OFFSET4)[freq]
        bitneed = []
        for sb, sf in enumerate(sfs):
            if sf == 0:
                bitneed.append(-5)
            else:
                loud = sf - offs[sb]
                bitneed.append(loud // 2 if loud > 0 else loud)
    return _alloc_from_bitneed(bitneed, bitpool)


def mono_to_dual(frame):
    """Recibe una trama SBC mono y devuelve (trama_dual, largo_mono_consumido)."""
    if frame[0] != 0x9C:
        raise ValueError("sin sincronía SBC")
    h1, bitpool = frame[1], frame[2]
    freq = h1 >> 6
    blocks = [4, 8, 12, 16][(h1 >> 4) & 3]
    if (h1 >> 2) & 3 != 0:
        raise ValueError("la trama no es mono")
    snr = (h1 >> 1) & 1
    nsb = 8 if h1 & 1 else 4

    r = BitReader(frame, 32)
    sfs = [r.read(4) for _ in range(nsb)]
    bits = alloc(sfs, bitpool, snr, freq, nsb)
    samples = [[r.read(b) if b else 0 for b in bits] for _ in range(blocks)]
    mono_len = 4 + (4 * nsb) // 8 + -(-(blocks * bitpool) // 8)

    h1d = (h1 & ~0x0C) | (0b01 << 2)  # modo canal dual
    w = BitWriter()
    for _ch in range(2):
        for sf in sfs:
            w.write(sf, 4)
    sf_bits = [(w.v >> (w.n - 1 - i)) & 1 for i in range(w.n)]
    crc = crc8([(h1d >> (7 - i)) & 1 for i in range(8)] + [(bitpool >> (7 - i)) & 1 for i in range(8)] + sf_bits)
    for blk in samples:
        for _ch in range(2):
            for b, s in zip(bits, blk):
                if b:
                    w.write(s, b)
    dual_len = 4 + (4 * nsb * 2) // 8 + -(-(blocks * 2 * bitpool) // 8)
    return bytes([0x9C, h1d, bitpool, crc]) + w.bytes(dual_len - 4), mono_len


def iter_mono_frames(data):
    """Recorre un bloque de bytes con tramas mono consecutivas."""
    pos = 0
    while pos + 4 <= len(data):
        h1, bitpool = data[pos + 1], data[pos + 2]
        blocks = [4, 8, 12, 16][(h1 >> 4) & 3]
        nsb = 8 if h1 & 1 else 4
        n = 4 + (4 * nsb) // 8 + -(-(blocks * bitpool) // 8)
        if pos + n > len(data):
            break
        yield data[pos:pos + n]
        pos += n


if __name__ == "__main__":
    import sys
    src, dst = sys.argv[1], sys.argv[2]
    data = open(src, "rb").read()
    with open(dst, "wb") as f:
        count = 0
        for fr in iter_mono_frames(data):
            f.write(mono_to_dual(fr)[0])
            count += 1
    print(f"{count} tramas convertidas")
