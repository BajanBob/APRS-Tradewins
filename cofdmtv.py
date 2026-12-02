# Tradewind - Copyright (c) 2026 Brandon St Rose (8P5DG) and Kammie Holder (8P5AB)
# Released under the MIT License - see LICENSE
"""COFDMTV pictures: send and receive images in the COFDMTV format used by the Shredpix (send) and
Assempix (receive) apps, so Tradewind interoperates with them over SSB, FM or AM.

This is a Python port of the open-source COFDMTV encoder and decoder by Ahmet Inan / aicodix GmbH
(https://github.com/aicodix/shredpix and https://github.com/aicodix/assempix, 0BSD licence).

The format: 160 ms OFDM symbols (6.25 Hz carrier spacing, 1/8 guard), a Schmidl & Cox sync symbol, a
BPSK preamble carrying the mode and callsign (BCH(255,71) + CRC-16), a pilot symbol, then differentially
encoded QPSK or 8PSK data carrying a 5380-byte payload (the picture file, JPEG/PNG/WebP) protected by a
rate-2/3 systematic polar code with a CRC-32 (decoded here with a CA-SCL list decoder).

  mode  modulation  bandwidth  time   |  mode  modulation  bandwidth  time
   6    8PSK        2700 Hz    ~10 s  |   10   8PSK        3200 Hz    ~9 s
   7    8PSK        2500 Hz    ~11 s  |   11   8PSK        2400 Hz    ~11 s
   8    QPSK        2500 Hz    ~16 s  |   12   QPSK        2400 Hz    ~16 s
   9    QPSK        2250 Hz    ~18 s  |   13   QPSK        1600 Hz    ~24 s
"""
import base64
import zlib

try:
    import numpy as np
except ImportError:                 # Android build: no numpy - pictures are off there
    np = None

PAYLOAD_BYTES = 5380
DATA_BITS = 43040
CRC_BITS = DATA_BITS + 32
MODES = {   # mode: (carriers, symbols, bits per symbol, code bits, message bits, frozen table)
    6: (432, 50, 3, 64800, 43808, "a"), 7: (400, 54, 3, 64800, 43808, "a"),
    8: (400, 81, 2, 64800, 43808, "a"), 9: (360, 90, 2, 64800, 43808, "a"),
    10: (512, 42, 3, 64512, 44096, "b"), 11: (384, 56, 3, 64512, 44096, "b"),
    12: (384, 84, 2, 64512, 44096, "b"), 13: (256, 126, 2, 64512, 44096, "b"),
}
MODE_INFO = {6: "8PSK 2700 Hz ~10 s", 7: "8PSK 2500 Hz ~11 s", 8: "QPSK 2500 Hz ~16 s", 9: "QPSK 2250 Hz ~18 s",
             10: "8PSK 3200 Hz ~9 s", 11: "8PSK 2400 Hz ~11 s", 12: "QPSK 2400 Hz ~16 s", 13: "QPSK 1600 Hz ~24 s"}
COR_SEQ_LEN, COR_SEQ_OFF, COR_SEQ_POLY = 127, 1 - 127, 0b10001001
PRE_SEQ_LEN, PRE_SEQ_OFF, PRE_SEQ_POLY = 255, -(255 // 2), 0b100101011
PILOT_POLY = 0b100101011
BCH_MINPOLYS = [0b100011101, 0b101110111, 0b111110011, 0b101101001, 0b110111101, 0b111100111, 0b100101011,
                0b111010111, 0b000010011, 0b101100101, 0b110001011, 0b101100011, 0b100011011, 0b100111111,
                0b110001101, 0b100101101, 0b101011111, 0b111111001, 0b111000011, 0b100111001, 0b110101001,
                0b000011111, 0b110000111, 0b110110001]
_TABLES = {'frozen_64800_43072': 'eNrtWFmOwyAMBfHBEfzJUTiaj55hC8SsSYgm0zJIFaIuYPs9L3Tb/seiAzdEWM7mNAMC8IfOOyl3/vZ+Nx/knPV3R3ww7BNuNnpb3SHtT/bYc6OcsbBmKDgzS6a4n+3Hji/BsyWGCt/NrPhG/Xfz9mb8BLwiv9DqkuMjS/9j1Dv8jvDFYGh1t3pDwNHLdbRn58Uuz9cwhz8W9tT8vesLIuiHctN1/ar4KMLvA5/pfqd/xncESezDzN59ZtT+RvzwdL5sxI+R645/YXS/7uMz2j+S52tWt/9T6g+S+Crzdz9+HJ5N/p3JLzV+j/JLk7+c8i/Y0+CfyeHC8lmU/LPfqbv8O4eP1087f1L9/FCV/Ob0dWvZ1q/wJyL1zyB/jfLbCft9XVX38mdNTuJzEH9xf1iLi/E7krNr8b/zXZP8HvEBi49URf2xcl+Xtuv1h/QzY//X/MeYvJ3/sBKf6by8nuTn4WT+nc3f0/jHePV24i/Xn7ftf/v+2f3s2fj/6+8fm480Vt8/2Hn/yMjrwfvn2F+o1N8e+onsPVX2F+pS/cr7hfn6Q/GVl/DP8JE89e+q2b9oPJm/a/Uw77fdfKiDtifoxaee7X/j/f4evVj+G/+/0K+Po/5Ujfqvyf51+v2TxSushj/AR9vPHq7/q42i37/6fpuMn7f5hw/ff4d/b44z9nf1n7xfvMz/VeO+hn8NT/Hl75/V8V/d/tXHD3Ow9Wg=', 'frozen_64512_43072': 'eNrtV1muhSAMhfjBEvrZpbC0Lt0no0wKiMZ7H5fEmAYrHU5Py7r+1qSLViKYzmf/JiAAftP/2vZNvE3ciRbknDXmh4yMyl5tt3pg19/9IfL7gjGmZcGZ3L7lmwz2rR61PiQfz+jH+CYff8zid3f9mHzt+EKXlz0/Queg7I/Gh8Onw4vQeJHGbpdHs799Z/1xfrn9VHZv1pZ/OpBD+8LtEN9AJr6bLA/ti/Ft9SN8U4R3r+/sT/CusB7iGxO8h76z6Py8fsD/XzA6qh+iYnzdPtTORxjSr+2nMiv7/y39J+DvFQv8Tb7u8/oxfItF/DXiv4jvGr+U8ct5gr81x5/S9/Ki7ZU5/kCO4K+n/+h4Uqn/QM5vxt6afVE8F+UvxvmB8/ogGKsf31c7+fP4/Pj/olJ/Rn//rrd+a/usr/7L/O7racn4zuZPuLrqjd+mL4/qI9Yvx9Px/mX+o7y/iCi/yyl+5CD/jvL3cP4r/PJ0/3nb/7fPH9Vn99b/v73/YNv9h7J+nM7jlgdlzH/7fI7d/EdqpqeL83uNH/vmv0vzOzbxtz1vqfOv/sbz73Jenzg6/7rz7b0BJ+O/uL4kT/NZ6o8Q5HG0f4zOr8P3H/nu/evt/I/Oz0/7//RK+XS21XJ/o7P+RWP4eRt/d51/HX/v5r82X9TsE+y759+Za/+O+ZH/8v/Va3b/Z19/xPXPmw=='}
_FROZEN = {}


def frozen(which):
    """Frozen-bit mask (bool[65536]) of the polar code: 'a' = (64800, 43072), 'b' = (64512, 43072)."""
    if which not in _FROZEN:
        name = "frozen_64800_43072" if which == "a" else "frozen_64512_43072"
        v = np.frombuffer(zlib.decompress(base64.b64decode(_TABLES[name])), dtype="<u4")
        _FROZEN[which] = np.unpackbits(v.view(np.uint8), bitorder="little").astype(bool)
    return _FROZEN[which]


# ---------------------------------------------------------------- small helpers
def mls(poly, n):
    """n bits of the maximum-length sequence for this polynomial (as in the aicodix code)."""
    test = (1 << (poly.bit_length() - 1)) >> 1
    reg, out = 1, []
    for _ in range(n):
        fb = 1 if reg & test else 0
        reg = (reg << 1) ^ (poly if fb else 0)
        out.append(fb)
    return out


def nrz(b):
    return 1 - 2 * np.asarray(b, dtype=float)


def _crc_table(poly, width):
    t = []
    for j in range(256):
        c = j
        for _ in range(8):
            c = (c >> 1) ^ (poly if c & 1 else 0)
        t.append(c)
    return t


_CRC16 = _crc_table(0xA8F4, 16)
_CRC32 = _crc_table(0xD419CC15, 32)


def crc_bytes(data, table, crc=0):
    for b in data:
        crc = (crc >> 8) ^ table[(crc ^ b) & 255]
    return crc


def xorshift32_bytes(n):
    y, out = 2463534242, bytearray(n)
    for i in range(n):
        y ^= (y << 13) & 0xFFFFFFFF
        y ^= y >> 17
        y ^= (y << 5) & 0xFFFFFFFF
        out[i] = y & 255
    return bytes(out)


_SCRAMBLE = None


def scramble(data):
    global _SCRAMBLE
    if _SCRAMBLE is None:
        _SCRAMBLE = np.frombuffer(xorshift32_bytes(DATA_BITS // 8), dtype=np.uint8)
    return (np.frombuffer(bytes(data), dtype=np.uint8) ^ _SCRAMBLE).tobytes()


_B37 = " 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def base37(call):
    acc = 0
    for ch in str(call).upper()[:9]:
        acc = 37 * acc + (_B37.index(ch) if ch in _B37 else 0)
    return acc


def call_for_air(call):
    """COFDMTV carries 9 characters of A-Z, 0-9 and space: 8P5AB-10 is sent as '8P5AB 10'."""
    return "".join(ch if ch in _B37 else " " for ch in str(call).upper())[:9]


def call_from_air(s):
    s = s.strip()
    return s.replace(" ", "-") if " " in s and s.rsplit(" ", 1)[1].isdigit() else s


def default_carrier(mode):
    """Centre frequency (Hz) that keeps the mode inside a normal 300-2700 Hz SSB/FM audio passband where it fits."""
    return 1700 if mode == 10 else 1500


def base37_str(v):
    s = ""
    for _ in range(9):
        s = _B37[v % 37] + s
        v //= 37
    return s.strip()


# ---------------------------------------------------------------- BCH(255,71) for the preamble
_BCH_GEN = None


def _bch_gen():
    global _BCH_GEN
    if _BCH_GEN is None:
        NP = 255 - 71
        g = [0] * 192
        g[NP] = 1
        deg = 1
        for m in BCH_MINPOLYS:
            md = m.bit_length() - 1
            for i in range(deg, -1, -1):
                if not g[NP - i]:
                    continue
                g[NP - i] = m & 1
                for j in range(1, md + 1):
                    g[NP - (i + j)] ^= (m >> j) & 1
            deg += md
        g = g[1:NP + 1]
        _BCH_GEN = np.array(g, dtype=np.uint8)
    return _BCH_GEN


def bch_encode(bits71):
    """71 data bits -> 255-bit codeword (data then 184 parity bits)."""
    g = _bch_gen()
    p = np.zeros(184, dtype=np.uint8)
    for d in bits71:
        fb = int(d) ^ int(p[0])
        p = np.concatenate([p[1:], [0]])
        if fb:
            p ^= g
    return np.concatenate([np.asarray(bits71, dtype=np.uint8), p])


_BCH_G = None


def _bch_matrix():
    global _BCH_G
    if _BCH_G is None:
        _BCH_G = np.array([bch_encode(np.eye(71, dtype=np.uint8)[i]) for i in range(71)], dtype=np.uint8)
    return _BCH_G


def osd_decode(soft, order=2, keep=6):
    """Ordered-statistics soft decoding of BCH(255,71). soft > 0 means bit 0.
    Returns a list of (metric, 255-bit codeword) best first."""
    G = _bch_matrix()
    hard = (soft < 0).astype(np.uint8)
    rel = np.abs(soft)
    perm = np.argsort(-rel, kind="stable")
    M = G[:, perm].copy()
    pivots, row = [], 0
    for col in range(255):
        if row == 71:
            break
        r = np.nonzero(M[row:, col])[0]
        if not len(r):
            continue
        r = r[0] + row
        if r != row:
            M[[row, r]] = M[[r, row]]
        others = np.nonzero(M[:, col])[0]
        others = others[others != row]
        M[others] ^= M[row]
        pivots.append(col)
        row += 1
    if row < 71:
        return []
    hp, rp = hard[perm], rel[perm]
    base = hp[pivots] @ M % 2
    cands = [np.zeros(71, dtype=np.uint8)]
    flips = [base]
    rows = M
    flips.append(base[None, :] ^ rows)
    if order >= 2:
        i, j = np.triu_indices(71, 1)
        flips.append(base[None, :] ^ rows[i] ^ rows[j])
    cw = np.vstack([np.atleast_2d(f) for f in flips]).astype(np.uint8)
    metric = ((cw != hp[None, :]) * rp[None, :]).sum(1)
    best = np.argsort(metric)[:keep]
    inv = np.argsort(perm)
    out, seen = [], set()
    for b in best:
        c = cw[b][inv]
        k = c.tobytes()
        if k not in seen:
            seen.add(k)
            out.append((float(metric[b]), c))
    return out


def _meta_bits(meta):
    cs = crc_bytes(((meta << 9) & 0xFFFFFFFFFFFFFFFF).to_bytes(8, "little"), _CRC16)
    return [(meta >> i) & 1 for i in range(55)] + [(cs >> i) & 1 for i in range(16)]


def _meta_from_bits(bits):
    md = sum(int(bits[i]) << i for i in range(55))
    cs = sum(int(bits[55 + i]) << i for i in range(16))
    if crc_bytes(((md << 9) & 0xFFFFFFFFFFFFFFFF).to_bytes(8, "little"), _CRC16) != cs:
        return None
    return md


# ---------------------------------------------------------------- polar code
def polar_transform(u):
    """x = u F^(n) over GF(2), natural order (works on the last axis of a uint8 array)."""
    x = np.array(u, dtype=np.uint8)
    n = x.shape[-1]
    h = 1
    while h < n:
        y = x.reshape(x.shape[:-1] + (n // (2 * h), 2, h))
        y[..., 0, :] ^= y[..., 1, :]
        h *= 2
    return x


def polar_sys_encode(msg_bits, fz):
    u = np.zeros(len(fz), dtype=np.uint8)
    u[~fz] = msg_bits
    x = polar_transform(u)
    x[fz] = 0
    return polar_transform(x)


def _psk_map(bits, mod_bits):
    b = 1 - 2 * bits.reshape(-1, mod_bits).astype(float)
    if mod_bits == 2:
        return (b[:, 0] + 1j * b[:, 1]) / np.sqrt(2)
    c, s = np.cos(np.pi / 8), np.sin(np.pi / 8)
    re = np.where(b[:, 0] < 0, s, c)
    im = np.where(b[:, 0] < 0, c, s)
    return re * b[:, 1] + 1j * im * b[:, 2]


def polar_encode_payload(payload, mode):
    """5380 payload bytes -> constellation points for the mode (scrambled, CRC-32, systematic polar)."""
    cnt, nsym, mb, cons_bits, mesg_bits, tab = MODES[mode]
    fz = frozen(tab)
    data = scramble(bytes(payload).ljust(PAYLOAD_BYTES, b"\0")[:PAYLOAD_BYTES])
    bits = np.unpackbits(np.frombuffer(data, dtype=np.uint8), bitorder="little")
    cs = crc_bytes(data, _CRC32)
    msg = np.concatenate([bits, [(cs >> i) & 1 for i in range(32)],
                          np.zeros(mesg_bits - CRC_BITS, dtype=np.uint8)]).astype(np.uint8)
    code = polar_sys_encode(msg, fz)
    info_rank = np.cumsum(~fz) - 1
    keep = fz | (~fz & (info_rank < CRC_BITS))
    code = code[keep]
    assert len(code) == cons_bits
    return _psk_map(code, mb)


class _SCL:
    """CA-SCL decoder (min-sum, list size L) for one length-2^16 polar code; port of aicodix PolarListDecoder."""

    def __init__(self, fz, L=8):
        self.fz, self.L = fz, L
        n = len(fz)
        # all-frozen flags per node (level m, index) for quick rate-0 handling
        self.allfz = {}
        f = fz.copy()
        m = 0
        while True:
            self.allfz[m] = f
            if len(f) == 1:
                break
            f = f.reshape(-1, 2).all(1)
            m += 1
        self.nlev = m

    def decode(self, llr):
        L = self.L
        self.metric = np.zeros(L)
        self.metric[1:] = 1e9
        self.msg, self.maps = [], []
        soft = np.repeat(np.asarray(llr, dtype=float)[:, None], L, axis=1)
        self._node(self.nlev, 0, soft)
        acc = self.maps[-1]
        out = [None] * len(self.msg)
        out[-1] = self.msg[-1]
        for i in range(len(self.msg) - 2, -1, -1):
            out[i] = self.msg[i][acc]
            acc = self.maps[i][acc]
        return np.array(out)      # (info bits, L) as +1/-1, lane 0 = best metric

    def _node(self, m, idx, soft):
        L = self.L
        ident = np.arange(L)
        if self.allfz[m][idx]:
            self.metric -= np.minimum(soft, 0).sum(0)
            return np.ones_like(soft), ident
        if m == 0:
            s = soft[0]
            fork = np.empty(2 * L)
            fork[0::2] = self.metric - np.minimum(s, 0)
            fork[1::2] = self.metric + np.maximum(s, 0)
            perm = np.argsort(fork, kind="stable")[:L]
            self.metric = fork[perm]
            mp = perm >> 1
            hrd = 1.0 - 2 * (perm & 1)
            self.msg.append(hrd)
            self.maps.append(mp)
            return hrd[None, :], mp
        h = soft.shape[0] // 2
        a, b = soft[:h], soft[h:]
        left = np.sign(a) * np.sign(b) * np.minimum(np.abs(a), np.abs(b))
        hl, lmap = self._node(m - 1, 2 * idx, left)
        right = hl * a[:, lmap] + b[:, lmap]
        hr, rmap = self._node(m - 1, 2 * idx + 1, right)
        hard = np.concatenate([hl[:, rmap] * hr, hr])
        return hard, lmap[rmap]


_DEC = {}


def polar_decode(code_llr, mode, L=8):
    """Soft code bits (positive = 0) -> (5380-byte payload, bit flips) or (None, -1)."""
    cnt, nsym, mb, cons_bits, mesg_bits, tab = MODES[mode]
    fz = frozen(tab)
    info_rank = np.cumsum(~fz) - 1
    keep = fz | (~fz & (info_rank < CRC_BITS))
    full = np.full(len(fz), 9000.0)
    full[keep] = code_llr[:cons_bits]
    key = (tab, L)
    if key not in _DEC:
        _DEC[key] = _SCL(fz, L)
    u = _DEC[key].decode(full)                       # (info bits, L)
    for k in range(L):
        uk = np.zeros(len(fz), dtype=np.uint8)
        uk[~fz] = (u[:, k] < 0)
        x = polar_transform(uk)
        msg = x[~fz][:CRC_BITS]
        by = np.packbits(msg, bitorder="little").tobytes()
        if crc_bytes(by, _CRC32) == 0:
            rec = (full[~fz][:DATA_BITS] < 0).astype(np.uint8)
            flips = int((rec != msg[:DATA_BITS]).sum())
            return scramble(by[:DATA_BITS // 8]), flips
    return None, -1


# ---------------------------------------------------------------- modulator
def encode(payload, call, mode=8, rate=48000, carrier=None, level=1.0):
    """Picture file bytes (<= 5380) -> float32 audio for the transmitter."""
    if mode not in MODES:
        raise ValueError("COFDMTV mode must be 6-13")
    if len(payload) > PAYLOAD_BYTES:
        raise ValueError(f"picture too big for COFDMTV: {len(payload)} bytes (max {PAYLOAD_BYTES})")
    if carrier is None:
        carrier = default_carrier(mode)
    N = 1280 * rate // 8000
    G = N // 8
    coff = carrier * N // rate
    cnt, nsym, mb = MODES[mode][:3]
    half = cnt * rate / N / 2
    if not half + 50 <= carrier <= rate / 2 - half - 50:
        raise ValueError(f"COFDMTV mode {mode} is {2 * half:.0f} Hz wide: centre frequency must be "
                         f"{half + 50:.0f}-{rate / 2 - half - 50:.0f} Hz")
    cons = polar_encode_payload(payload, mode)

    def b(c):
        return (c + coff + N) % N

    syms = []
    # Schmidl & Cox
    f = np.zeros(N, complex)
    seq = nrz(mls(COR_SEQ_POLY, COR_SEQ_LEN))
    f[b(COR_SEQ_OFF - 2)] = np.sqrt(2 * N / COR_SEQ_LEN)
    prev = f[b(COR_SEQ_OFF - 2)]
    for i in range(COR_SEQ_LEN):
        prev = prev * seq[i]
        f[b(2 * i + COR_SEQ_OFF)] = prev
    syms.append(f)
    # preamble: mode + callsign
    meta = (base37(call_for_air(call)) << 8) | mode
    cw = bch_encode(_meta_bits(meta))
    f = np.zeros(N, complex)
    prev = np.sqrt(N / PRE_SEQ_LEN)
    f[b(PRE_SEQ_OFF - 1)] = prev
    pseq = nrz(mls(PRE_SEQ_POLY, PRE_SEQ_LEN))
    vals = []
    for i in range(PRE_SEQ_LEN):
        prev = prev * (1 - 2 * int(cw[i]))
        vals.append(prev)
    for i in range(PRE_SEQ_LEN):
        f[b(i + PRE_SEQ_OFF)] = vals[i] * pseq[i]
    syms.append(f)
    # pilot + data
    off = -cnt // 2
    car = (np.arange(cnt) + off + coff + N) % N
    p = np.sqrt(N / cnt) * nrz(mls(PILOT_POLY, cnt)).astype(complex)
    f = np.zeros(N, complex)
    f[car] = p
    syms.append(f)
    for j in range(nsym):
        p = p * cons[cnt * j:cnt * (j + 1)]
        f = np.zeros(N, complex)
        f[car] = p
        syms.append(f)
    syms.append(None)                                  # silence
    out, guard = [], np.zeros(G, complex)
    x = np.arange(G) / (G - 1)
    y = 0.5 * (1 - np.cos(np.pi * x))
    for f in syms:
        t = np.zeros(N, complex) if f is None else np.fft.ifft(f) * N / np.sqrt(8 * N)
        out.append((1 - y) * guard + y * t[N - G:])
        guard = t[:G]
        out.append(t)
    sig = np.concatenate(out).real
    return np.clip(sig * level, -1, 1).astype(np.float32)


def duration_s(mode):
    return (MODES[mode][1] + 4) * 1.125 * 0.16


# ---------------------------------------------------------------- receiver
def analytic(x):
    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    n = len(x)
    X = np.fft.fft(x)
    h = np.zeros(n)
    h[0] = 1
    if n % 2 == 0:
        h[n // 2] = 1
        h[1:n // 2] = 2
    else:
        h[1:(n + 1) // 2] = 2
    return np.fft.ifft(X * h)


class Receiver:
    """Feed audio with process(); it returns decoded pictures as dicts
    {call, mode, payload, cfo_hz, flips, snr_db}. Works at any sound card rate (8000-48000)."""

    def __init__(self, rate=48000, list_size=8):
        self.rate = rate
        self.N = 1280 * rate // 8000
        self.G = self.N // 8
        self.E = self.N + self.G
        self.L = list_size
        self.buf = np.zeros(0)
        self.base = 0                  # absolute index of buf[0]
        self.searched = 0              # absolute index up to which sync was searched
        self.pending = None            # (abs start, w, mode, call) waiting for the rest of the frame
        self.status = "listening"
        self.last_snr = None
        seq = nrz(mls(COR_SEQ_POLY, COR_SEQ_LEN))
        self._cor = seq
        self._pre = nrz(mls(PRE_SEQ_POLY, PRE_SEQ_LEN))
        self._pilot = nrz(mls(PILOT_POLY, 512))

    # -- sync search over a block of analytic signal
    def _find_sync(self, r, start, stop):
        N, G = self.N, self.G
        Lh = N // 2
        if stop - start < 1:
            return []
        seg = r[start:stop + 2 * Lh]
        if len(seg) < 2 * Lh + G:
            return []
        c = seg[:-Lh] * np.conj(seg[Lh:])
        cs = np.concatenate([[0], np.cumsum(c)])
        P = cs[Lh:] - cs[:-Lh]
        e = np.abs(seg[Lh:]) ** 2
        es = np.concatenate([[0], np.cumsum(e)])
        R = es[Lh:] - es[:-Lh]
        R = np.maximum(R, 1e-12 + 1e-4 * Lh * np.mean(e))
        M = np.abs(P) ** 2 / R ** 2
        k = G | 1
        Mf = np.convolve(M, np.ones(k) / k, mode="same")
        cands = []
        i = 0
        n = min(len(Mf), stop - start)
        while i < n:
            if Mf[i] > 0.2:
                j = min(i + 2 * G, len(Mf))
                best = i + int(np.argmax(Mf[i:j]))
                cands.append((start + best, P[best]))
                i = j + N
            else:
                i += 1
        return cands

    def _sym(self, r, pos, w):
        n = np.arange(pos, pos + self.N)
        return np.fft.fft(r[pos - self.rbase:pos - self.rbase + self.N] * np.exp(-1j * w * n))

    def _try_sync(self, r, pos, P):
        """Refine a Schmidl-Cox candidate; returns (useful start, w rad/sample, mode, call) or None."""
        N, G = self.N, self.G
        Lh = N // 2
        w_frac = -np.angle(P) / Lh
        t0 = pos + G // 2
        if t0 - self.rbase < 0 or t0 - self.rbase + 2 * self.E + N > len(r):
            return None
        X = self._sym(r, t0, w_frac)
        D = X * np.conj(np.roll(X, 2))
        t = np.zeros(N, complex)
        for i in range(COR_SEQ_LEN):
            t[(2 * i + COR_SEQ_OFF) % N] = self._cor[i]
        S = np.fft.ifft(np.fft.fft(D) * np.conj(np.fft.fft(t)))
        a = np.abs(S)
        s = int(np.argmax(a))
        nxt = np.max(np.delete(a, [s, (s - 1) % N, (s + 1) % N]))
        if a[s] < 2 * nxt:
            return None
        tau = np.angle(S[s]) * N / (4 * np.pi)
        t0 = int(round(t0 - tau))
        sb = s if s < N // 2 else s - N
        w = w_frac + 2 * np.pi * sb / N
        # preamble
        Y = self._sym(r, t0 + self.E, w)
        idx = (np.arange(-1, PRE_SEQ_LEN) + PRE_SEQ_OFF) % N
        v = Y[idx].copy()
        v[1:] *= self._pre
        prev, cur = v[:-1], v[1:]
        with np.errstate(divide="ignore", invalid="ignore"):
            cons = np.where(np.abs(prev) > 0, cur / prev, 0)
        cons = np.where(np.abs(cons) ** 2 > 4, 0, cons)
        rot = np.angle(np.sum(cons ** 2)) / 2
        cons = cons * np.exp(-1j * rot)
        soft = cons.real
        for _, cw in osd_decode(soft):
            md = _meta_from_bits(cw[:71])
            if md is None:
                continue
            mode, call = md & 255, md >> 8
            if mode not in MODES or call == 0 or call >= 129961739795077:
                return None
            return t0, w, mode, call_from_air(base37_str(call))
        return None

    def _decode_frame(self, r, t0, w, mode):
        cnt, nsym, mb = MODES[mode][:3]
        N = self.N
        off = -cnt // 2
        car = (np.arange(cnt) + off) % N
        prev = self._sym(r, t0 + 2 * self.E, w)[car]
        llr = np.zeros(cnt * nsym * mb)
        snrs = []
        for j in range(nsym):
            X = self._sym(r, t0 + (3 + j) * self.E, w)[car]
            with np.errstate(divide="ignore", invalid="ignore"):
                c = np.where(np.abs(prev) > 0, X / prev, 0)
            c = np.where(np.abs(c) ** 2 > 4, 0, c)
            prev = X
            c = self._compensate(c, mb)
            hard = self._hard(c, mb)
            err = np.sum(np.abs(c - hard) ** 2)
            prec = np.sum(np.abs(hard) ** 2) / max(err, 1e-9)
            snrs.append(prec)
            llr[mb * cnt * j:mb * cnt * (j + 1)] = self._soft(c, mb, prec).ravel()
        self.last_snr = float(10 * np.log10(np.mean(snrs)))
        return polar_decode(llr, mode, self.L)

    @staticmethod
    def _hard(c, mb):
        if mb == 2:
            return (np.sign(c.real) + 1j * np.sign(c.imag)) / np.sqrt(2)
        b0 = np.where(np.abs(c.real) < np.abs(c.imag), -1.0, 1.0)
        cc, ss = np.cos(np.pi / 8), np.sin(np.pi / 8)
        re = np.where(b0 < 0, ss, cc) * np.sign(c.real)
        im = np.where(b0 < 0, cc, ss) * np.sign(c.imag)
        return re + 1j * im

    @staticmethod
    def _soft(c, mb, prec):
        if mb == 2:
            d = np.sqrt(2) * prec
            return np.stack([d * c.real, d * c.imag], 1)
        d = 2 * np.sin(np.pi / 8) * prec
        return np.stack([d * (np.abs(c.real) - np.abs(c.imag)) / np.sqrt(2), d * c.real, d * c.imag], 1)

    def _compensate(self, c, mb):
        ok = (c.real != 0) & (c.imag != 0)
        idx = np.nonzero(ok)[0]
        if len(idx) < 4:
            return c
        ph = np.angle(c[idx] * np.conj(self._hard(c[idx], mb)))
        rng = np.random.default_rng(len(idx))
        a = rng.integers(0, len(idx), 3000)
        b = rng.integers(0, len(idx), 3000)
        m = idx[a] != idx[b]
        slope = np.median((ph[a[m]] - ph[b[m]]) / (idx[a[m]] - idx[b[m]])) if m.any() else 0.0
        icpt = np.median(ph - slope * idx)
        return c * np.exp(-1j * (slope * np.arange(len(c)) + icpt))

    def process(self, audio):
        """Add audio (float, any length). Returns a list of decoded pictures (often empty)."""
        self.buf = np.concatenate([self.buf, np.asarray(audio, dtype=float)])
        maxlen = (max(m[1] for m in MODES.values()) + 6) * self.E
        out = []
        r = analytic(self.buf)
        self.rbase = self.base
        end = self.base + len(self.buf)
        if self.pending:
            t0, w, mode, call = self.pending
            if t0 + (MODES[mode][1] + 3) * self.E + self.N <= end:
                self.status = f"decoding mode {mode} from {call}"
                try:
                    payload, flips = self._decode_frame(r, t0, w, mode)
                except Exception:
                    payload, flips = None, -1
                if payload is not None:
                    out.append({"call": call, "mode": mode, "payload": payload, "flips": flips,
                                "cfo_hz": round(w * self.rate / (2 * np.pi), 1), "snr_db": round(self.last_snr, 1)})
                    self.status = f"picture from {call} (mode {mode})"
                else:
                    self.status = f"picture from {call} could not be decoded (SNR {self.last_snr:.1f} dB)"
                self.searched = t0 + self.E
                self.pending = None
        if not self.pending:
            lo = max(self.searched, self.base)
            hi = end - 3 * self.E - self.N
            for pos, P in self._find_sync(r, lo - self.base, hi - self.base):
                res = self._try_sync(r, pos + self.base, P)
                if res:
                    self.pending = res
                    self.status = f"receiving mode {res[2]} ({MODE_INFO[res[2]]}) from {res[3]}"
                    break
            if self.pending:
                self.searched = self.pending[0]
            else:
                self.searched = max(lo, hi)
        keep = maxlen if self.pending else 4 * self.E + self.N
        if len(self.buf) > keep:
            cut = len(self.buf) - keep
            if self.pending:
                cut = min(cut, self.pending[0] - self.E - self.base)
            if cut > 0:
                self.buf = self.buf[cut:]
                self.base += cut
        if self.pending and self.pending[0] + (MODES[self.pending[2]][1] + 3) * self.E + self.N <= self.base + len(self.buf):
            out += self.process(np.zeros(0))
        return out


def decode_audio(audio, rate=48000):
    """Decode every COFDMTV picture in a recording (float array)."""
    rx = Receiver(rate)
    out = []
    step = rate
    for i in range(0, len(audio), step):
        out += rx.process(audio[i:i + step])
    out += rx.process(np.zeros(12 * rx.E))
    return out


def picture_kind(payload):
    p = bytes(payload)
    if p.startswith(b"\xff\xd8"):
        return "jpg"
    if p.startswith(b"\x89PNG"):
        return "png"
    if p[:4] == b"RIFF" and p[8:12] == b"WEBP":
        return "webp"
    if p[4:12] in (b"ftypavif", b"ftypavis"):
        return "avif"
    return "bin"


def fit_picture(img_bytes_or_path, max_side=320, budget=PAYLOAD_BYTES):
    """Shrink and compress a picture so it fits one COFDMTV transmission. Needs Pillow."""
    from io import BytesIO
    from PIL import Image
    im = Image.open(img_bytes_or_path if not isinstance(img_bytes_or_path, (bytes, bytearray))
                    else BytesIO(img_bytes_or_path)).convert("RGB")
    im.thumbnail((max_side, max_side))
    best = None
    for side in (max_side, int(max_side * 0.8), int(max_side * 0.64), int(max_side * 0.5)):
        im2 = im.copy()
        im2.thumbnail((side, side))
        lo, hi = 5, 95
        while lo <= hi:
            q = (lo + hi) // 2
            b = BytesIO()
            im2.save(b, "JPEG", quality=q, optimize=True)
            if b.tell() <= budget:
                best, lo = b.getvalue(), q + 1
            else:
                hi = q - 1
        if best:
            return best
    raise ValueError("picture could not be made small enough")
