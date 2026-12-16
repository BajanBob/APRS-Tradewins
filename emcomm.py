# Tradewind - Copyright (c) 2026 Brandon St Rose (8P5DG) and Kammie Holder (8P5AB)
# Released under the MIT License - see LICENSE
"""EmComm desk (v3.29): people without a radio send messages through this station when the internet is down.

The operator turns the desk on and gives each helper a desk pass (8 letters). On any phone or laptop on the
station's Wi-Fi / network - no internet needed - the helper opens  http://<station-ip>:<port>/emcomm , types the
pass, and can send a short message, a position or an SOS to a station (callsign / unit ID). Replies from that
station appear on the same page.

The licensed operator stays responsible for everything sent: by default each message waits for APPROVE on the
station's face plate. In the amateur edition messages go as plain text under the station's callsign (no
encryption, no business traffic). In Tradewind Commander on a licensed channel they go through the encrypted link.
"""
import json
import os
import re
import secrets
import threading
import time

PASS_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"     # no 0/O, 1/I
MAX_TEXT = 180
KINDS = ("msg", "pos", "sos")


def clean_text(text):
    """Printable ASCII only (APRS), single line, at most MAX_TEXT characters."""
    t = str(text or "").replace("\r", " ").replace("\n", " ")
    t = t.translate({0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"', 0x2013: "-", 0x2014: "-"})
    t = re.sub(r"[^\x20-\x7e]", "", t)
    t = t.replace("|", "/").replace("~", "-").replace("{", "(").replace("}", ")")
    return re.sub(r"\s+", " ", t).strip()[:MAX_TEXT]


def clean_name(name):
    n = re.sub(r"[^A-Za-z0-9 .'-]", "", str(name or "")).strip()
    return n[:16] or "Helper"


def clean_call(call):
    c = str(call or "").strip().upper()
    return c if re.fullmatch(r"[A-Z0-9]{1,6}(-([0-9]|1[0-5]))?", c) else ""


class Desk:
    def __init__(self, path=None, now=time.time):
        self.path, self.now = path, now
        self.lock = threading.RLock()
        self.passes = {}                 # code -> {name, t, used, revoked}
        self.items = []                  # newest last: {id, code, name, to, text, kind, lat, lon, t, status, note}
        self.counter = 0
        self.fails = []                  # times of wrong passes (brute-force guard)
        self.seq = 0
        self._load()

    # ---- storage
    def _load(self):
        if not self.path or not os.path.exists(self.path):
            return
        try:
            with open(self.path) as f:
                d = json.load(f)
            self.passes = {k: v for k, v in d.get("passes", {}).items() if isinstance(v, dict)}
            self.items = [x for x in d.get("items", []) if isinstance(x, dict)][-300:]
            self.counter = int(d.get("counter", len(self.items)))
        except (OSError, ValueError):
            pass

    def _save(self):
        self.seq += 1
        if not self.path:
            return
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "w") as f:
                json.dump({"passes": self.passes, "items": self.items[-300:], "counter": self.counter}, f)
            os.replace(tmp, self.path)
        except OSError:
            pass

    # ---- operator
    def new_pass(self, name):
        with self.lock:
            code = "".join(secrets.choice(PASS_ALPHABET) for _ in range(8))
            self.passes[code] = {"name": clean_name(name), "t": self.now(), "used": 0, "revoked": False}
            self._save()
            return code

    def revoke(self, code):
        with self.lock:
            p = self.passes.get(str(code or "").upper())
            if p:
                p["revoked"] = True
                self._save()
            return bool(p)

    def item(self, iid):
        for x in self.items:
            if x["id"] == iid:
                return x
        return None

    def set_status(self, iid, status, note=""):
        with self.lock:
            x = self.item(iid)
            if x:
                x["status"], x["note"] = status, note
                x["t_status"] = self.now()
                self._save()
            return x

    def waiting(self):
        return [x for x in self.items if x["status"] == "waiting"]

    # ---- helpers on the network
    def check(self, code):
        """The pass record for a code, or None (and counts the failure)."""
        t = self.now()
        with self.lock:
            self.fails = [f for f in self.fails if t - f < 600]
            if len(self.fails) >= 20:
                raise PermissionError("Too many wrong desk passes - wait 10 minutes.")
            p = self.passes.get(str(code or "").strip().upper())
            if not p or p.get("revoked"):
                self.fails.append(t)
                return None
            return p

    def submit(self, code, to, text, kind="msg", lat=None, lon=None, per_hour=10, approve=True):
        p = self.check(code)
        if not p:
            raise PermissionError("Desk pass not recognised - ask the radio operator for one.")
        to = clean_call(to)
        if not to:
            raise ValueError("Send to: a callsign or unit ID, e.g. 8P6XX or J88AB-9.")
        kind = kind if kind in KINDS else "msg"
        text = clean_text(text)
        if kind == "msg" and not text:
            raise ValueError("Type a message.")
        pos = None
        if kind in ("pos", "sos") and lat is not None and lon is not None:
            try:
                la, lo = float(lat), float(lon)
                if -90 <= la <= 90 and -180 <= lo <= 180:
                    pos = (round(la, 4), round(lo, 4))
            except (TypeError, ValueError):
                pos = None
        if kind == "pos" and not pos:
            raise ValueError("No position: allow location on this device, or type where you are as a message.")
        t = self.now()
        with self.lock:
            mine = [x for x in self.items if x["code"] == code.upper() and t - x["t"] < 3600]
            if len(mine) >= max(1, int(per_hour)) and kind != "sos":
                raise ValueError(f"At most {per_hour} messages an hour from one desk pass.")
            self.counter += 1
            x = {"id": self.counter, "code": code.upper(), "name": p["name"], "to": to, "text": text, "kind": kind,
                 "lat": pos[0] if pos else None, "lon": pos[1] if pos else None, "t": t,
                 "status": "waiting" if approve else "approved", "note": ""}
            self.items.append(x)
            p["used"] = p.get("used", 0) + 1
            self._save()
            return x

    @staticmethod
    def air_text(x):
        """What goes on the air: who it is from, then the message (third-party traffic is labelled)."""
        where = f" at {x['lat']:.4f},{x['lon']:.4f}" if x.get("lat") is not None else ""
        if x["kind"] == "sos":
            return clean_text(f"SOS from {x['name']}{where}: {x['text'] or 'needs help'}")
        if x["kind"] == "pos":
            return clean_text(f"{x['name']} position{where}" + (f": {x['text']}" if x["text"] else ""))
        return clean_text(f"{x['name']}: {x['text']}")

    def guest_view(self, code, replies_for=None):
        """What one helper sees: their messages, and replies from the stations they wrote to."""
        p = self.check(code)
        if not p:
            raise PermissionError("Desk pass not recognised - ask the radio operator for one.")
        mine = [dict((k, x[k]) for k in ("id", "to", "text", "kind", "t", "status", "note")) for x in self.items
                if x["code"] == code.strip().upper()][-30:]
        replies = []
        if replies_for:
            since = {}
            for x in mine:
                since[x["to"]] = min(since.get(x["to"], x["t"]), x["t"])
            for call, t0 in since.items():
                for m in replies_for(call):
                    if m.get("t", 0) >= t0:
                        replies.append({"from": call, "text": m.get("text", ""), "t": m.get("t", 0)})
        replies.sort(key=lambda r: r["t"])
        return {"name": p["name"], "items": mine, "replies": replies[-30:]}

    def op_state(self):
        t = self.now()
        return {"waiting": [dict(x) for x in self.waiting()][-20:],
                "recent": [dict(x) for x in self.items if x["status"] != "waiting"][-12:],
                "passes": [{"code": c, "name": v["name"], "used": v.get("used", 0), "t": v["t"]}
                           for c, v in self.passes.items() if not v.get("revoked") and t - v["t"] < 30 * 86400],
                "seq": self.seq}


GUEST_PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>EmComm desk</title>
<style>:root{--bg:#0b0f14;--fg:#e5e7eb;--mut:#9ca3af;--card:#111827;--edge:#374151;--acc:#22d3ee;--red:#ef4444}
@media (prefers-color-scheme:light){:root{--bg:#f3f4f6;--fg:#111827;--mut:#4b5563;--card:#fff;--edge:#d1d5db;--acc:#0e7490}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px system-ui,sans-serif}
main{max-width:560px;margin:0 auto;padding:16px}h1{font-size:20px;margin:4px 0}.mut{color:var(--mut);font-size:14px}
.card{background:var(--card);border:1px solid var(--edge);border-radius:12px;padding:14px;margin:12px 0}
label{display:block;font-size:14px;color:var(--mut);margin:8px 0 4px}input,textarea,select{width:100%;font:inherit;padding:10px;border-radius:8px;border:1px solid var(--edge);background:var(--bg);color:var(--fg)}
textarea{min-height:90px}button{font:inherit;font-weight:600;padding:12px 16px;border-radius:8px;border:0;background:var(--acc);color:#001018;cursor:pointer;margin-top:10px}
button.sos{background:var(--red);color:#fff}.row{display:flex;gap:8px;flex-wrap:wrap}.row button{flex:1}
.msg{border-top:1px solid var(--edge);padding:8px 0}.msg b{font-weight:600}.st{font-size:12px;color:var(--mut)}
.warn{border-left:4px solid #f59e0b;padding-left:10px}.ok{color:#16a34a}.bad{color:var(--red)}
</style></head><body><main>
<h1>EmComm desk - <span id="call"></span></h1>
<p class="mut" id="mode"></p>
<div class="card" id="login"><label for="pass">Desk pass (from the radio operator)</label>
<input id="pass" autocomplete="off" autocapitalize="characters" maxlength="8" placeholder="8 letters"><button id="go">Open</button>
<p class="bad" id="lerr"></p></div>
<div id="desk" hidden>
<div class="card"><p class="mut">Signed in as <b id="who"></b>. <span id="net"></span></p>
<label for="to">Send to (callsign or unit ID)</label><input id="to" autocapitalize="characters" maxlength="9" placeholder="e.g. 8P6XX or J88AB-9">
<label for="text">Message (180 characters)</label><textarea id="text" maxlength="180"></textarea>
<p class="mut"><span id="left">180</span> left</p>
<div class="row"><button id="send">Send message</button><button id="pos">Send my position</button></div>
<button class="sos" id="sos">SOS - I need help</button>
<p id="serr" class="bad"></p><p class="mut warn" id="legal"></p></div>
<div class="card"><h2 style="font-size:16px;margin:0">Messages</h2><div id="list"><p class="mut">Nothing yet.</p></div></div>
</div></main>
<script>
const $=s=>document.querySelector(s);let code=sessionStorage.getItem('desk')||'';let info=null;
async function call(body){const r=await fetch('/api/desk/guest',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.assign({code},body))});return r.json();}
function add(el,cls,text){const e=document.createElement(el);if(cls)e.className=cls;e.textContent=text;return e;}
function render(v){$('#who').textContent=v.name;const L=$('#list');L.replaceChildren();
 const rows=v.items.map(x=>({t:x.t,out:true,x})).concat(v.replies.map(r=>({t:r.t,out:false,r}))).sort((a,b)=>b.t-a.t);
 if(!rows.length)L.append(add('p','mut','Nothing yet.'));
 for(const it of rows){const d=add('div','msg','');const when=new Date(it.t*1000).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'});
  if(it.out){const st={waiting:'waiting for the operator to approve',approved:'approved - sending',sent:'sent by radio',delivered:'delivered',declined:'not sent'}[it.x.status]||it.x.status;
   d.append(add('b','',(it.x.kind==='sos'?'SOS to ':it.x.kind==='pos'?'Position to ':'To ')+it.x.to+': '),add('span','',it.x.text||''),add('div','st',when+' - '+st+(it.x.note?' ('+it.x.note+')':'')));}
  else{d.append(add('b','','From '+it.r.from+': '),add('span','',it.r.text),add('div','st',when));}
  L.append(d);}}
async function refresh(){if(!code)return;const v=await call({action:'view'});
 if(!v.ok){if(v.auth){code='';sessionStorage.removeItem('desk');$('#desk').hidden=true;$('#login').hidden=false;$('#lerr').textContent=v.errors[0];}return;}
 $('#login').hidden=true;$('#desk').hidden=false;render(v.view);$('#net').textContent=v.internet===true?'Internet: up.':v.internet===false?'Internet: DOWN - messages go by radio.':'The radio station is off - messages wait until it is on.';}
async function start(){info=await (await fetch('/api/desk/info')).json();$('#call').textContent=info.call;
 $('#mode').textContent=info.encrypted?'Messages are encrypted on the station\'s licensed radio channel.':'Messages go by amateur radio from '+info.call+'.';
 $('#legal').textContent=info.encrypted?'Only official traffic for this operation.':'Sent as PLAIN TEXT over amateur radio, which anyone can hear: no passwords, money, business or private medical details. The radio operator checks each message before it is sent.';
 if(!info.open){$('#login').replaceChildren(add('p','bad','The EmComm desk is closed on this station.'));return;}
 refresh();setInterval(refresh,8000);}
$('#go').onclick=()=>{code=$('#pass').value.trim().toUpperCase();sessionStorage.setItem('desk',code);$('#lerr').textContent='';refresh();};
$('#text').oninput=()=>{$('#left').textContent=180-$('#text').value.length;};
async function send(kind,extra){$('#serr').textContent='';const b=Object.assign({action:'send',kind,to:$('#to').value,text:$('#text').value},extra||{});
 const r=await call(b);if(r.ok){$('#text').value='';$('#left').textContent='180';refresh();}else $('#serr').textContent=r.errors[0];}
function withPos(kind){if(!navigator.geolocation){if(kind==='sos')return send(kind);$('#serr').textContent='This device cannot give a position.';return;}
 navigator.geolocation.getCurrentPosition(p=>send(kind,{lat:p.coords.latitude,lon:p.coords.longitude}),()=>{if(kind==='sos')send(kind);else $('#serr').textContent='Location not allowed - type where you are instead.';},{enableHighAccuracy:true,timeout:15000});}
$('#send').onclick=()=>send('msg');$('#pos').onclick=()=>withPos('pos');
$('#sos').onclick=()=>{if(confirm('Send an SOS with your position to '+($('#to').value||'?')+'?'))withPos('sos');};
start();
</script></body></html>"""
