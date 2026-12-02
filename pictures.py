# Tradewind - Copyright (c) 2026 Brandon St Rose (8P5DG) and Kammie Holder (8P5AB)
# Released under the MIT License - see LICENSE
"""Pictures by radio (v3.28): COFDMTV and SSTV, sent and received through the sound modem.

COFDMTV  digital pictures in about 9-24 s in an SSB / FM voice channel, error-free or not at all. Compatible
         with the Shredpix (send) and Assempix (receive) apps by aicodix. See cofdmtv.py.
SSTV     analog slow-scan TV, understood by every SSTV program (MMSSTV, QSSTV, Robot36, Nexus ...):
         Robot 36, Martin M1 / M2, Scottie S1 / S2 / DX, PD50 / PD90 / PD120 / PD180. See satrx.py.

Received audio comes from the sound modem (audio_taps), is reduced to about 16 kHz and is watched for both
kinds of picture all the time. Pictures are only sent on the picture frequency you choose, never on the
APRS channel: with a CAT link Tradewind moves the radio there for the picture and back afterwards.
"""
import os
import queue
import threading
import time

import cofdmtv
import satrx

np = cofdmtv.np

PIC_MAX_S = 300                      # longest picture transmission (Scottie DX ~270 s)
FREQS = [   # (MHz, mode, label) - common picture calling frequencies
    ("14.230", "usb", "14.230 USB - 20 m SSTV calling"),
    ("14.233", "usb", "14.233 USB - 20 m digital pictures (COFDMTV / DSSTV)"),
    ("7.171", "usb", "7.171 USB - 40 m SSTV (Region 2)"),
    ("21.340", "usb", "21.340 USB - 15 m SSTV"),
    ("28.680", "usb", "28.680 USB - 10 m SSTV"),
    ("144.500", "fm", "144.500 FM - 2 m SSTV / pictures (Region 2)"),
    ("145.500", "fm", "145.500 FM - 2 m pictures (Region 1 calling)"),
    ("433.400", "fm", "433.400 FM - 70 cm pictures"),
]
REFUSED_MHZ = [(144.38, 144.40, "144.390 is the shared APRS channel"), (144.79, 144.81, "144.800 is an APRS channel"),
               (145.17, 145.19, "145.175 is an APRS channel"), (145.80, 146.00, "145.800-146.000 is for satellites / ISS"),
               (435.0, 438.0, "435-438 MHz is for satellites"), (10.1470, 10.1480, "10.1476 is HF APRS"),
               (14.1040, 14.1060, "14.105 is HF APRS")]
SEND_MODES = [("cofdm8", "COFDMTV mode 8 - QPSK 2500 Hz, ~16 s (default)")] + \
    [(f"cofdm{m}", f"COFDMTV mode {m} - {cofdmtv.MODE_INFO[m]}") for m in (6, 7, 9, 10, 11, 12, 13)] + \
    [(f"sstv{v}", f"SSTV {satrx.SSTV_MODES[v]['name']} - {satrx.SSTV_MODES[v]['w']}x{satrx.SSTV_MODES[v]['h']}, "
                  f"{satrx.sstv_seconds(v):.0f} s") for v in (8, 40, 44, 56, 60, 76, 93, 99, 95, 96)]


def check_freq(mhz):
    """(Hz, "") for a picture frequency, or (None, reason)."""
    try:
        f = float(str(mhz).replace(",", "."))
    except ValueError:
        return None, "picture frequency must be in MHz, e.g. 14.230 or 144.500"
    for lo, hi, why in REFUSED_MHZ:
        if lo <= f <= hi:
            return None, f"pictures can't go on {f:.3f} MHz: {why}"
    if not (1.8 <= f <= 450):
        return None, "picture frequency must be an amateur frequency between 160 m and 70 cm"
    return int(round(f * 1e6)), ""


def mode_info(key):
    """('cofdm', 8) or ('sstv', 95) and the on-air seconds."""
    key = str(key or "")
    if key.startswith("cofdm") and key[5:].isdigit() and int(key[5:]) in cofdmtv.MODES:
        m = int(key[5:])
        return "cofdm", m, cofdmtv.duration_s(m)
    if key.startswith("sstv") and key[4:].isdigit() and int(key[4:]) in satrx.SSTV_MODES:
        v = int(key[4:])
        return "sstv", v, satrx.sstv_seconds(v)
    raise ValueError("unknown picture mode")


def trim_picture(payload):
    """Cut the zero padding off a received COFDMTV payload. Returns (bytes, extension)."""
    kind = cofdmtv.picture_kind(payload)
    p = bytes(payload)
    if kind == "jpg":
        i = p.rfind(b"\xff\xd9")
        p = p[:i + 2] if i > 0 else p.rstrip(b"\0")
    elif kind == "png":
        i = p.find(b"IEND")
        p = p[:i + 8] if i > 0 else p
    elif kind == "webp":
        n = int.from_bytes(p[4:8], "little") + 8
        p = p[:n] if 12 < n <= len(p) else p.rstrip(b"\0")
    else:
        p = p.rstrip(b"\0")
    return p, kind


class Decimator:
    """Sound card rate -> about 16 kHz (low-pass + keep every q-th sample), keeping the filter state."""

    def __init__(self, rate):
        q = max(1, int(round(rate / 16000.0)))
        while q > 1 and (rate % q or (1280 * (rate // q)) % 8000):
            q -= 1
        self.q, self.rate = q, rate // q
        if q > 1:
            n = 8 * q + 1
            t = np.arange(n) - (n - 1) / 2
            fc = 0.42 / q
            h = 2 * fc * np.sinc(2 * fc * t) * np.hamming(n)
            self.h = h / h.sum()
        self.hist = np.zeros(0)
        self.phase = 0

    def __call__(self, x):
        x = np.asarray(x, dtype=float).ravel()
        if self.q == 1:
            return x
        y = np.concatenate([self.hist, x])
        self.hist = y[-(len(self.h) - 1):]
        y = np.convolve(y, self.h, "valid")
        out = y[self.phase::self.q]
        self.phase = (self.phase - len(y)) % self.q
        return out


class SSTVWatcher:
    """Finds VIS headers in the running audio and decodes each SSTV picture once it has been heard."""

    def __init__(self, rate):
        self.rate = rate
        self.buf = np.zeros(0, dtype=np.float32)
        self.base = 0                       # absolute sample index of buf[0]
        self.checked = 0                    # absolute sample up to which VIS was searched
        self.pending = []                   # (vis, abs start sample, abs end sample)
        self.done = []                      # abs start samples already handled

    def progress(self):
        if not self.pending:
            return None
        vis, a, b = self.pending[0]
        end = self.base + len(self.buf)
        return satrx.SSTV_MODES[vis]["name"], max(0.0, min(1.0, (end - a) / float(b - a)))

    def feed(self, x):
        self.buf = np.concatenate([self.buf, np.asarray(x, dtype=np.float32)])
        end = self.base + len(self.buf)
        out = []
        if end - self.checked >= self.rate:                     # look for VIS headers once a second
            lo = max(self.base, self.checked - int(3.5 * self.rate))
            seg = self.buf[lo - self.base:]
            if len(seg) > self.rate:
                fm = satrx._per_ms(satrx._inst_freq(seg, self.rate), self.rate)
                for vis, start_ms in satrx._find_vis(fm):
                    a = lo + int(start_ms * self.rate / 1000)
                    if any(abs(a - d) < 2 * self.rate for d in self.done) or \
                            any(abs(a - p[1]) < 2 * self.rate for p in self.pending):
                        continue
                    secs = satrx.sstv_seconds(vis) - 0.9
                    self.pending.append((vis, a, a + int((secs + 0.6) * self.rate)))
            self.checked = end
        while self.pending and self.pending[0][2] <= end:
            vis, a, b = self.pending.pop(0)
            self.done = (self.done + [a])[-20:]
            s0 = max(self.base, a - int(1.3 * self.rate))
            seg = self.buf[s0 - self.base:b - self.base]
            for name, rgb in satrx.sstv_decode(seg, self.rate):
                out.append((name, rgb))
                break
        keep_from = self.pending[0][1] - int(2 * self.rate) if self.pending else end - int(5 * self.rate)
        cut = keep_from - self.base
        if cut > 0:
            self.buf = self.buf[cut:]
            self.base += cut
        return out


class PictureCenter:
    def __init__(self, cfg, out_dir, rate=48000, transmit=None, tune=None, home=None, tx_busy=None, log=None):
        self.cfg, self.out_dir = cfg, out_dir
        self.transmit, self.tune_fn, self.home_fn = transmit, tune, home
        self.tx_busy = tx_busy or (lambda: False)
        self.log = log or (lambda text: None)
        self.dec = Decimator(rate)
        self.rate_in = rate
        self.cofdm = cofdmtv.Receiver(self.dec.rate, list_size=8)
        self.sstv = SSTVWatcher(self.dec.rate)
        self.q = queue.Queue(maxsize=600)
        self.stop_ev = threading.Event()
        self.watch_on = False
        self.sending = None                  # dict while a picture is being sent
        self.status = "listening for COFDMTV and SSTV pictures"
        self.last = []                       # recent received {name, t, from, mode, snr}
        self.dropped = 0
        self.level_db = None

    # ---- receive
    def feed(self, chunk):
        """Audio tap: called from the sound modem's receive thread. Must never block."""
        try:
            self.q.put_nowait(np.array(chunk, dtype=np.float32).ravel())
        except queue.Full:
            self.dropped += 1

    def start(self):
        threading.Thread(target=self._loop, daemon=True, name="pictures").start()

    def stop(self):
        self.stop_ev.set()

    def _loop(self):
        pend = []
        n = 0
        while not self.stop_ev.is_set():
            try:
                x = self.q.get(timeout=0.5)
            except queue.Empty:
                continue
            if self.sending and self.tx_busy():
                continue                         # don't decode our own transmission
            y = self.dec(x)
            pend.append(y)
            n += len(y)
            if n < self.dec.rate // 2:          # work in half-second pieces
                continue
            y = np.concatenate(pend)
            pend, n = [], 0
            if len(y):
                self.level_db = float(20 * np.log10(max(1e-9, np.sqrt(np.mean(y * y)))))
            try:
                for pic in self.cofdm.process(y):
                    self._save_cofdm(pic)
                for name, rgb in self.sstv.feed(y):
                    self._save_sstv(name, rgb)
            except Exception as e:              # a decoder problem must never stop the station
                self.status = f"picture decoder error: {e}"
                continue
            pr = self.sstv.progress()
            if pr:
                self.status = f"receiving SSTV {pr[0]} - {pr[1] * 100:.0f}%"
            elif self.cofdm.pending:
                self.status = self.cofdm.status
            elif not self.sending:
                self.status = "listening for COFDMTV and SSTV pictures" + (
                    f" on {self.cfg.get('pic_freq')} MHz" if self.watch_on else "")

    def _stamp(self):
        return time.strftime("%Y%m%d-%H%M%S")

    def _note(self, name, frm, mode, snr=None):
        self.last = ([{"name": name, "t": time.time(), "from": frm, "mode": mode, "snr": snr}] + self.last)[:20]

    def _save_cofdm(self, pic):
        data, ext = trim_picture(pic["payload"])
        call = "".join(ch for ch in pic["call"] if ch.isalnum() or ch == "-") or "unknown"
        name = f"{self._stamp()}_{call}_COFDMTV-{pic['mode']}.{ext}"
        with open(os.path.join(self.out_dir, name), "wb") as f:
            f.write(data)
        self._note(name, pic["call"], f"COFDMTV {pic['mode']}", pic.get("snr_db"))
        self.status = f"picture from {pic['call']} (COFDMTV mode {pic['mode']}, SNR {pic.get('snr_db')} dB)"
        self.log(f"Picture received from {pic['call']}: COFDMTV mode {pic['mode']}, {len(data)} bytes, "
                 f"SNR {pic.get('snr_db')} dB")

    def _save_sstv(self, mode, rgb):
        name = f"{self._stamp()}_SSTV-{mode.replace(' ', '')}.png"
        satrx.write_png(os.path.join(self.out_dir, name), rgb)
        self._note(name, "", f"SSTV {mode}")
        self.status = f"SSTV picture received ({mode})"
        self.log(f"SSTV picture received: {mode}, {rgb.shape[1]}x{rgb.shape[0]}")

    # ---- frequency
    def freq(self):
        hz, why = check_freq(self.cfg.get("pic_freq") or "14.233")
        if not hz:
            raise ValueError(why)
        return hz, ("usb" if str(self.cfg.get("pic_radio_mode") or "").lower() == "usb" or hz < 30e6 else "fm")

    def set_watch(self, on):
        """Picture watch: keep the radio on the picture frequency (APRS on this radio waits)."""
        if on:
            hz, mode = self.freq()
            if self.tune_fn and not self.tune_fn(hz, mode):
                raise IOError("the radio did not take the picture frequency")
            self.watch_on = True
            self.status = f"watching {hz / 1e6:.3f} MHz {mode.upper()} for pictures" + \
                ("" if self.tune_fn else " - set the radio to it by hand")
        else:
            self.watch_on = False
            if self.home_fn and not self.sending:
                self.home_fn()
            self.status = "listening for COFDMTV and SSTV pictures"
        return self.watch_on

    # ---- send
    def make_audio(self, key, data, call):
        kind, m, secs = mode_info(key)
        if kind == "cofdm":
            if len(data) > cofdmtv.PAYLOAD_BYTES:
                raise ValueError(f"picture is {len(data)} bytes - COFDMTV carries at most {cofdmtv.PAYLOAD_BYTES}")
            if cofdmtv.picture_kind(data) == "bin":
                raise ValueError("COFDMTV sends JPEG, PNG, WebP or AVIF pictures")
            carrier = int(self.cfg.get("pic_carrier") or 0) or None
            return cofdmtv.encode(data, call, m, self.rate_in, carrier, level=0.5), secs
        mm = satrx.SSTV_MODES[m]
        w, h = mm["w"], mm["h"]
        if len(data) != w * h * 3:
            raise ValueError(f"SSTV {mm['name']} needs a {w}x{h} picture")
        rgb = np.frombuffer(data, dtype=np.uint8).reshape(h, w, 3)
        return satrx.sstv_encode(rgb, m, self.rate_in) * (0.5 / 0.7), secs

    def send(self, key, data, call):
        if self.sending:
            raise ValueError("a picture is already being sent")
        if not self.transmit:
            raise ValueError("sending pictures needs the built-in sound modem")
        hz, mode = self.freq()
        if not self.tune_fn and not self.watch_on and not self.cfg.get("pic_manual"):
            raise ValueError(f"no CAT link: set the radio to {hz / 1e6:.3f} MHz {mode.upper()} by hand and tick "
                             "'my radio is on the picture frequency', or press WATCH first")
        audio, secs = self.make_audio(key, data, call)
        self.sending = {"mode": key, "secs": secs, "t": time.time()}
        threading.Thread(target=self._send, args=(audio, secs, hz, mode, key), daemon=True).start()
        return secs

    def _send(self, audio, secs, hz, mode, key):
        try:
            if self.tune_fn and not self.watch_on:
                if not self.tune_fn(hz, mode):
                    raise IOError("the radio did not take the picture frequency")
                time.sleep(0.5)
            self.status = f"sending picture ({key}) on {hz / 1e6:.3f} MHz - {secs:.0f} s"
            self.transmit(audio, max_s=secs + 5, picture=True)
            t0 = time.time()
            while time.time() - t0 < 25 and not self.tx_busy():           # wait for the channel to be clear
                time.sleep(0.2)
            while self.tx_busy() and time.time() - t0 < secs + 90:
                time.sleep(0.3)
            self.status = f"picture sent ({key}, {secs:.0f} s)"
            self.log(f"Picture sent on {hz / 1e6:.3f} MHz {mode.upper()} ({key}, {secs:.0f} s)")
        except Exception as e:
            self.status = f"picture not sent: {e}"
            self.log(f"Picture not sent: {e}")
        finally:
            self.sending = None
            if self.home_fn and not self.watch_on and self.tune_fn:
                try:
                    self.home_fn()
                except Exception:
                    pass

    def holds_radio(self):
        return bool(self.watch_on or self.sending)

    def state(self):
        return {"status": self.status, "watch": self.watch_on, "sending": self.sending, "last": self.last[:8],
                "level_db": None if self.level_db is None else round(self.level_db, 1), "dropped": self.dropped,
                "rate": self.dec.rate, "cat": bool(self.tune_fn)}
