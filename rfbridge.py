# Tradewind - Copyright (c) 2026 Brandon St Rose (8P5DG) and Kammie Holder (8P5AB)
# Released under the MIT License - see LICENSE
"""RF bridge (v3.29): an HF <-> VHF APRS gateway on one radio with MAIN and SUB receivers (IC-9100 and similar).

MAIN stays on the VHF APRS channel (144.390 FM-D) and works as usual. SUB listens on an HF APRS frequency
(default 10.1476 MHz USB-D, 300 baud). The radio's USB sound card must send MAIN on the left channel and SUB on
the right (Windows: set the IC-9100 'USB Audio CODEC' microphone to 2 channels).

HF -> VHF   packets heard on HF are repeated once on VHF, marked with this station's call, so local 2 m stations
            see the boats and islands that only HF reaches.
VHF -> HF   only what HF needs: APRS messages (and their acks) for a station heard on HF in the last 2 hours,
            and this station's own position. HF at 300 baud carries little, so it is never flooded with VHF.

The radio transmits on MAIN only: for an HF packet MAIN and SUB are exchanged by CI-V, the packet is sent, and
they are exchanged back. It is store-and-forward: while sending on one band, packets on that band are missed.
Never: internet (TCPIP / qA) traffic, packets already bridged, duplicates within 60 s, more than the hourly limits.
Check your licence conditions for unattended / automatic HF operation before leaving it running.
"""
import collections
import queue
import threading
import time

import afsk
import digi

HF_DEFAULT_MHZ = "10.1476"
HEARD_HF_S = 2 * 3600        # a station counts as "on HF" this long after it was heard there
DUP_S = 60


def check_hf(mhz):
    """(Hz, '') for an HF APRS frequency, or (None, reason)."""
    try:
        f = float(str(mhz).replace(",", "."))
    except ValueError:
        return None, "RF bridge HF frequency must be in MHz, e.g. 10.1476"
    if not 1.8 <= f <= 30.0:
        return None, "RF bridge HF frequency must be on HF (1.8-30 MHz), e.g. 10.1476 (30 m APRS)"
    return int(round(f * 1e6)), ""


def bridge_path(path, mycall):
    """Mark a bridged packet: the hops it has used, then this station (used). No further hops are asked for."""
    used = [p for p in path if p.endswith("*")]
    return (used + [mycall.upper() + "*"])[-7:]


def is_bridged(path, mycall):
    me = mycall.upper()
    return any(p.rstrip("*").upper() == me for p in path)


class Bridge:
    """Decides what crosses between HF and VHF, and runs the HF receiver on the SUB audio channel."""

    def __init__(self, mycall, hf_modem="300", rate=48000, hf_per_hour=20, vhf_per_hour=60, now=time.time,
                 to_vhf=None, to_hf=None, log=None, own_position=True):
        self.mycall = mycall.upper()
        self.hf_modem = hf_modem if hf_modem in ("300", "robust") else "300"
        self.rate = rate
        self.now = now
        self.to_vhf = to_vhf             # callable(src, dst, path, info): send on MAIN (VHF)
        self.to_hf = to_hf               # callable(src, dst, path, info): send on SUB (HF)
        self.log = log or (lambda text: None)
        self.own_position = own_position
        self.limits = {"hf": hf_per_hour, "vhf": vhf_per_hour}
        self.sent = {"hf": collections.deque(), "vhf": collections.deque()}
        self.seen = {}                   # (src, dst, info) -> time
        self.heard_hf = {}               # call -> last time heard on HF
        self.count = {"to_vhf": 0, "to_hf": 0, "skipped": 0}
        self.last = []                   # recent bridged packets (text) for the face plate
        self.q = queue.Queue(maxsize=200)
        self.stop_ev = threading.Event()
        self.demod = (afsk.RobustDemodulator(rate, "robust") if self.hf_modem == "robust"
                      else afsk.MultiDemodulator(rate, "300"))
        self.hf_level = None

    # ---- the HF receiver (SUB = right audio channel)
    def feed(self, chunk):
        try:
            self.q.put_nowait(chunk)
        except queue.Full:
            pass

    def start(self):
        threading.Thread(target=self._loop, daemon=True, name="rf-bridge").start()

    def stop(self):
        self.stop_ev.set()

    def _loop(self):
        while not self.stop_ev.is_set():
            try:
                x = self.q.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                self.hf_level = float((x ** 2).mean() ** 0.5)
                for fr in self.demod.process(x):
                    if self.hf_modem == "robust":           # Robust carries the packet as text
                        line = bytes(fr).decode("latin-1", "replace")
                        line = line if ">" in line.partition(":")[0] else None
                    else:
                        line = afsk.decode_ax25(fr)
                    if line:
                        self.heard_on_hf(line)
            except Exception as e:                      # a bad block must never stop the bridge
                self.log(f"RF bridge receiver: {e}")

    # ---- rules
    def _dup(self, src, dst, info):
        t = self.now()
        for k in [k for k, v in self.seen.items() if t - v > DUP_S]:
            del self.seen[k]
        key = (src.rstrip("*").upper(), dst.upper(), info)
        if key in self.seen:
            return True
        self.seen[key] = t
        return False

    def _room(self, band):
        t, d = self.now(), self.sent[band]
        while d and t - d[0] > 3600:
            d.popleft()
        if len(d) >= self.limits[band]:
            return False
        d.append(t)
        return True

    def _note(self, text):
        self.last = ([f"{time.strftime('%H:%M')} {text}"] + self.last)[:10]

    @staticmethod
    def _internet(path, info):
        return info.startswith("}") or any(p.rstrip("*").upper().startswith(("TCPIP", "TCPXX")) or
                                          p.upper().startswith("QA") for p in path)

    def heard_on_hf(self, line):
        """A packet decoded on HF: maybe repeat it on VHF. Returns the VHF packet or None."""
        p = digi.parse(line)
        if not p:
            return None
        src, dst, path, info = p
        self.heard_hf[digi.base_call(src)] = self.now()
        self.heard_hf[src.rstrip("*").upper()] = self.now()
        if digi.base_call(src) == digi.base_call(self.mycall) or is_bridged(path, self.mycall) or \
                self._internet(path, info) or self._dup(src, dst, info):
            self.count["skipped"] += 1
            return None
        if not self._room("vhf"):
            self.count["skipped"] += 1
            return None
        out = (src, dst, bridge_path(path, self.mycall), info)
        if self.to_vhf:
            self.to_vhf(*out)
        self.count["to_vhf"] += 1
        self._note(f"HF>VHF {src}: {info[:40]}")
        return out

    def _on_hf(self, call):
        t = self.heard_hf.get(call.strip().upper()) or self.heard_hf.get(digi.base_call(call))
        return bool(t) and self.now() - t < HEARD_HF_S

    def heard_on_vhf(self, line, own=False):
        """A packet heard (or sent by us, own=True) on VHF: send it on HF only if HF needs it."""
        p = digi.parse(line)
        if not p:
            return None
        src, dst, path, info = p
        if is_bridged(path, self.mycall) or self._internet(path, info):
            return None
        why = None
        if info.startswith(":") and len(info) >= 11 and info[10] == ":":
            to = info[1:10].strip()
            if self._on_hf(to):
                why = f"message for {to}"
        elif own and self.own_position and digi.base_call(src) == digi.base_call(self.mycall) and \
                info[:1] in "!=/@":
            why = "own position"
        if not why or self._dup(src, dst, info):
            return None
        if not self._room("hf"):
            self.count["skipped"] += 1
            return None
        out = (src, dst, bridge_path(path, self.mycall), info)
        if self.to_hf:
            self.to_hf(*out)
        self.count["to_hf"] += 1
        self._note(f"VHF>HF {src} ({why})")
        return out

    def state(self):
        t = self.now()
        return {"count": dict(self.count), "last": self.last[:6], "hf_modem": self.hf_modem,
                "on_hf": sorted(c for c, v in self.heard_hf.items() if t - v < HEARD_HF_S and "-" not in c)[:20],
                "hf_level_db": None if not self.hf_level else round(20 * __import__("math").log10(max(self.hf_level, 1e-6)), 1),
                "limits": dict(self.limits)}
