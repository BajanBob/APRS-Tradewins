# Tradewind — Caribbean 2m/70cm propagation beacon & soundcard TNC

Tradewind watches PSKReporter for 2m and 70cm digital-mode spots (FT8, FT4,
MSK144, Q65…) and announces openings between the **Caribbean** and
**North America, Europe and Latin America** as APRS bulletins, on RF and/or
APRS-IS. It has its own AFSK 1200 sound modem, so a PC soundcard or a radio's
built-in USB sound card works as the TNC. You don't need Direwolf or
hardware, though both are supported.

![Tradewind face plate](screenshot.png)

## Download

Go to the **Releases** page (right-hand side of this repository) and download:

| Device | File | What works |
|---|---|---|
| Windows PC | `Tradewind.exe` | Everything: sound modem, USB radios (IC-9100, IC-705, FT-991A…), interfaces, KISS, APRS-IS, iGate |
| Android phone | `Tradewind.apk` | Propagation alerts over APRS-IS, or over Wi-Fi to a networked TNC (Direwolf / UZ7HO via KISS TCP) |

An `.exe` only runs on Windows, and Android uses `.apk` files. Both are built automatically from this code.

**Windows**
1. Double-click `Tradewind.exe`. A console window opens and your browser shows the face plate.
2. If SmartScreen warns about an unknown publisher, click **More info → Run anyway**. The .exe isn't code-signed.
3. Closing the console window stops Tradewind.

**Android**
1. Download `Tradewind.apk` on the phone and tap it.
2. Allow **Install unknown apps** for your browser or file manager when asked.
3. Play Protect may warn about an unknown developer. Tap **Install anyway**.
4. Keep the app open while you want alerts sent. Android may pause apps in the background,
   so you may need to exempt Tradewind from battery optimisation.

Radios that connect by USB cable or audio (soundcard, CI-V, CAT, Digirig) need the Windows/PC version.
Android's audio and USB systems aren't reachable from this app.

### Phone as a remote control

You can also run `Tradewind.exe --host 0.0.0.0` on the station PC and open
`http://<PC's IP address>:8073` in any phone browser on the same Wi-Fi. That gives you full control of the
PC's radio from the phone. Only do this on a trusted network.

You don't need Tradewind to *receive* alerts. APRSdroid, a TH-D74/D75 or FTM-500, or aprs.fi all show the bulletins.

## Run from source (Windows, macOS, Linux)

```
pip install -r requirements.txt
python3 app.py
```
Your browser opens the face plate at http://127.0.0.1:8073.

- **Windows/macOS:** `pip install sounddevice` includes PortAudio.
- **Linux:** also install PortAudio: `sudo apt install libportaudio2`.
- **APRS-IS only or KISS TNCs:** numpy and sounddevice are only needed for the built-in sound modem.

## Building the .exe

**Automatic.** Every push to `main` builds `Tradewind.exe` and `Tradewind.apk` on GitHub. Download them under
**Actions → latest run → Artifacts**. The first Android build takes 20–40 minutes; later ones are cached.
To publish a version for everyone:

1. Go to **Releases → Draft a new release**.
2. Create a new tag such as `v1.0` and publish.
3. Wait for both builds. They attach `Tradewind.exe` and `Tradewind.apk` to the release.

**On your own PC.** Install Python from python.org, then double-click `build_exe.bat`.
The result is `dist\Tradewind.exe`.

## First run

A **setup wizard** opens the first time (and any time from MENU > SETUP WIZARD):
1. Callsign-SSID (e.g. `8P6XX-10`) and grid square (e.g. `GK03fd`).
2. How your radio is connected (sound-card interface, radio with built-in TNC, Direwolf/UZ7HO, RTL-SDR, or internet only).
3. Radio model, audio devices and PTT.
4. Frequencies picked from your grid square, and the 70 cm range on your licence.
5. Save - then press the **power button**.

To reach the face plate from a phone on the same Wi-Fi, run `python3 app.py --host 0.0.0.0` and set a **station PIN**
(MENU > STATION). Open it by IP address (e.g. `http://192.168.1.20:8073`) or a `.local` name; other host names are refused.

## Venice.ai → GitHub: AI-written code as pull requests

Give **Venice.ai** a coding task - from GitHub on your phone (Actions → *Venice code intake* → Run workflow →
type the task) or from a computer (`python tools/venice_bridge.py "task" --send`). Venice reads the code, writes
the change, and GitHub puts it on a `venice/...` branch, runs the self-test and opens a pull request for review -
nothing reaches `main` without a person merging it. Set-up: [docs/venice/README.md](docs/venice/README.md).

## Roadmap

Where Tradewind and Tradewind Commander are heading - prediction, neural receivers, Gale data modes, gateways and
licence profiles by grid square, with the research behind each item: [docs/ROADMAP.md](docs/ROADMAP.md).

## 3.22.2: EMCOMM menu tab

- **MENU > EMCOMM** gathers the emergency tools: start / end a disaster session (moved here from the email panel),
  the ICS-309 log download, the net message forms, and shortcuts to HF CALLING and the two-way chat. All clear text;
  encrypted licensed-channel messaging stays in Tradewind Commander.

## 3.22.1: face plate fix

- v3.22's face plate had a JavaScript error (an apostrophe in the new Gale help text), so its buttons and panels
  did not work. Fixed, and the test suite now checks that the face plate's JavaScript parses. Use 3.22.1 for testing.

## What's new in 3.29: EmComm - when the internet is down

- **EmComm desk** - people without a radio send messages through this station over its Wi-Fi / local network,
  no internet needed. The operator presses NEW DESK PASS for each helper (shelter, clinic, volunteer); the helper
  opens `http://<station address>:8074/emcomm` on any phone and can send a message, a position or an SOS to a
  callsign, and sees the replies. Every message waits for the operator's APPROVE (the licensed operator is
  responsible for what is sent), then goes through the normal Tradewind chat with acks and resends. The desk
  runs on its own port and serves only the desk pages - the face plate stays on the station computer.
  Amateur edition: plain text under the station's callsign, said clearly on the desk page. Tradewind
  Commander on a licensed channel: through its encrypted link.
- **RF bridge (HF <-> VHF)** - one radio with MAIN and SUB receivers (IC-9100, IC-9700, IC-910H): MAIN stays on
  VHF APRS, SUB listens on HF APRS (default 10.1476 MHz, 300 baud, or Tradewind Robust). Packets heard on HF are
  repeated once on VHF, marked with this station's call; only messages for stations heard on HF (and your own
  position) go up to HF, within an hourly limit. The radio transmits on MAIN only, so for an HF packet MAIN and
  SUB are exchanged by CI-V for the transmission. Needs the radio's USB audio in 2-channel (stereo) mode: MAIN
  left, SUB right. Never internet traffic, duplicates or already-bridged packets. Check your licence conditions
  for unattended / automatic HF operation.
- **Internet down** is shown on the face plate and on the desk while the station is on.

## What's new in 3.28: pictures by radio (COFDMTV and SSTV), receiver check, radio recovery

- **COFDMTV pictures** - send and receive pictures in the format of the Shredpix / Assempix apps (aicodix).
  The whole picture (JPEG / PNG / WebP, up to 5380 bytes) arrives error-free in 9-24 s inside a 1.6-3.2 kHz
  SSB or FM channel, or not at all. Modes 6-13 (8PSK and QPSK, polar code + CRC-32). Tradewind's decoder is a
  Python port of the open-source aicodix decoder and was checked against it both ways: pictures made by the
  aicodix encoder decode in Tradewind, Tradewind's transmissions are sample-for-sample the same as the
  aicodix encoder's, and in white noise both decoders stop at the same signal level (mode 8 about +7 dB,
  mode 6 about +11 dB SNR in 2.5 kHz).
- **SSTV** - send and receive Robot 36, Martin M1 / M2, Scottie S1 / S2 / DX and PD50 / 90 / 120 / 180, the
  analog picture modes of MMSSTV, QSSTV and Robot36. Your callsign can be printed on the picture.
- **PICTURES panel** (main screen): Tradewind listens for both kinds all the time while the station is on.
  WATCH keeps the radio on the picture frequency (default 14.233 USB; 14.230, 144.500 FM and others in the
  list). Pictures are only sent on the picture frequency - never 144.390, HF APRS or a satellite frequency -
  and do not use up the APRS airtime allowance. With a CAT link Tradewind moves the radio there and back.
- **Receiver check** (RADIO / TNC tab), after an idea in Nexus by KD9TAW: says which fault it is - radio on the
  wrong frequency or the right frequency in the wrong mode (with a TUNE button), no audio from the input device,
  squelch closed, audio clipping, radio not answering CAT - and when the last packet was decoded.
- **Radio recovery**: Tradewind reads the radio's frequency back every 30 s. If the radio stops answering it
  backs off (30 s up to 5 min) and, when the radio answers again, puts it back on the station frequency - no
  restart needed after the radio is switched off and on.

## What's new in 3.27: 9600 baud and Tradewind Fast - built-in modems for the radio's data port

Two new choices under MENU > RADIO / TNC > Modem (sound card). Both need the radio's flat data audio: the 6-pin mini-DIN DATA jack, or the radio's 9600 / USB data setting. They don't work through the mic and speaker.

- **9600 baud G3RUH.** The standard 9600 packet modem (scrambler x^17 + x^12 + 1), made by the sound card. Direwolf and hardware TNCs aren't needed. It works with any other 9600 packet station: Direwolf, Kenwood TM-D710 / TH-D74, Mobilinkd, NinoTNC. FX.25 and bit repair work here too.
- **Tradewind Fast.** Tradewind to Tradewind only. It uses OFDM: 114 carriers from 281 Hz to 5.6 kHz, pilots to follow sound-card clock differences, a K=7 convolutional code and an interleaver. It measures how well it hears the other station and picks the fastest mode that signal supports:

  | Mode | SNR needed | About |
  |---|---|---|
  | QPSK 1/2 | 3 dB | 3.5-3.7 kbit/s |
  | QPSK 3/4 | 9 dB | 4.8-5.2 kbit/s |
  | 16-QAM 1/2 | 12 dB | 6.0-6.6 kbit/s |
  | 16-QAM 3/4 | 16 dB | 7.9-9.1 kbit/s |
  | 64-QAM 2/3, 3/4 | 21-24 dB | 9.4-11.6 kbit/s (about 19 kbit/s while the data symbols are on the air) |

  These are real throughputs for 300- to 511-byte packets, preamble and header included. The modulation is documented, and nothing is hidden. Because only Tradewind stations use a Tradewind Fast channel, Tradewind may use up to 50% of the airtime there.
- **Several packets per transmission.** On both modes, packets waiting to go out are sent in one key-up, up to 8 and within the 10-second transmit limit. Pictures, voice clips and files go straight away on these modes. A 40 kB picture takes about 70-75 seconds of airtime on 9600 or on Tradewind Fast with a strong signal, against about 10 minutes at 1200 baud. On a 9600 channel the normal 10% airtime share still applies, so a big file spreads over several minutes unless the chat has used QSY.
- Use a simplex data channel agreed with the other station, not the 1200-baud APRS frequency. Higher speeds over a radio (38,400 and up) need wideband data radios or IP (AREDN mesh); FM voice radios can't carry them. Check your licence for symbol-rate limits on each band.
- Tested in simulation with noise, a band-limited radio, DC offset and an 80 ppm sound-card clock error, at 48 kHz and 44.1 kHz. **Try it on the air between two of your stations before you rely on it.**

## What's new in 3.26: longer messages, pictures and voice clips by radio, ICS forms, Winlink via Pat

- **200-character messages between Tradewind stations.** Tradewind knows which stations run Tradewind (the green TRADEWIND badge). To them a message carries up to 200 characters; to every other APRS station it stays at the standard 67 and is split as before. The text is not compressed or hidden - any APRS program that hears it can read it.
- **Pictures, voice clips and files over Tradewind's own modem.** 📎 sends a PNG, GIF, JPEG or WebP picture (shrunk in the browser to about 40 kB), a text, CSV, PDF or form file; 🎤 records a voice clip of up to 20 seconds at about 8 kbit/s. Up to 64 kB per file. The file is split into frames with a checksum; the receiver asks for missing pieces and confirms when it has it all. It is clear text (base64, a public encoding) with NOGATE in the path, so iGates don't copy it to the internet.
  - **Never on the APRS frequency.** Files go only after the chat has used **QSY** to move to a chat channel (two stations alone there may use up to 50% of the airtime; back on APRS the normal 10% applies), or on a **9600-baud second radio link**. Anywhere else Tradewind says why and doesn't send.
  - A 40 kB picture takes about 10 minutes at 1200 baud on a chat channel, and well under 2 minutes on a 9600 link.
- **ICS forms as real forms.** FORMS now includes ICS-213 General Message, ICS-213RR Resource Request, ICS-214 Activity Log and ICS-205 Incident Radio Communications Plan, laid out by the paper form's numbered boxes, with tables for orders, activity logs and channel plans. On a chat channel or fast link the form goes as a form file and opens as the form at the other end (OPEN FORM, then REPLY / EDIT A COPY). Otherwise it goes as text messages.
- **Winlink via Pat.** Pat (getpat.io), the Winlink client, does the Winlink protocol and VARA; Tradewind now drives it. Run Pat on the same computer with its web interface on (`pat --listen varafm,telnet http`). Under **WINLINK VIA PAT**, write the message, add attachments or an ICS form (SEND VIA PAT on the form), choose VARA FM, VARA HF, Telnet P2P, ARDOP, AX.25 or the Winlink CMS, and press SEND. Tradewind puts the message in Pat's outbox and tells Pat to connect. PAT INBOX shows what arrived. Tradewind only talks to Pat on this computer: it looks for Pat at http://127.0.0.1:8080 (set `pat_url` in config.json if Pat uses another port).

## What's new in 3.25.3: P2P practice form

FORMS in the chat now has **P2P practice (partner exercise)**, for weekly peer-to-peer drills like the Winlink P2P practice.
Pick whether it is the first call, the reply or the confirmation, the path you used (Tradewind RF chat, or Winlink
Telnet / VARA FM / VARA HF / Packet P2P), the frequency, the signal report and your location. It goes out as a short
`P2P` message that fits APRS, so partners can log the exercise in Tradewind and in the ICS-309 log.
Tradewind does not speak the Winlink protocol: Winlink P2P itself is still done in Winlink Express.

## What's new in 3.25: #APRSThursday

The weekly world-wide APRS net runs every Thursday from 00:00 to 23:59 UTC. Under the chat there is now an
**#APRSTHURSDAY** button:

- Type a short message and press **CHECK IN**. Tradewind sends `CQ HOTG your text` to ANSRVR. The net's messages
  then arrive in the ANSRVR chat for 12 hours.
- **LEAVE THE NET** sends `U HOTG`, so your local frequency is not loaded with the net's traffic once you stop watching.
- **It locks and unlocks by itself (3.25.1).** The button is unlocked on Thursdays from 6:00 to 9:00 am, by this
  computer's clock, and shows a padlock the rest of the week. At 9:00 am Tradewind leaves the net for you (`U HOTG`).
  The net itself runs all Thursday in UTC; the hours are `THU_OPEN_H` and `THU_CLOSE_H` in `app.py`.
- The check-in is kept to 59 characters so it fits one APRS message. With chat translation on, it goes out in English.
- It needs a path to the internet: your APRS-IS connection, or an iGate that hears you. Amateur mode only.

## What's new in 3.24: Tradewind OSINT - open satellite data on the live map

Under the live map there is now an **OSINT** strip. Everything in it is public data and receive only.

- **Satellite imagery** from NASA GIBS, free and with no account: daily VIIRS and MODIS true colour (250 m),
  and 30 m Sentinel-2 and Landsat (HLS). Pick a layer and a date. After a hurricane, cloud often hides the
  ground for days, and 30 m shows flooded areas and coastline change, not single buildings.
- **Fire hotspots** from NASA FIRMS, refreshed every 30 minutes. Needs a free MAP_KEY
  (firms.modaps.eosdis.nasa.gov/api/map_key), entered under OSINT SETTINGS.
- **Storms** from the US National Hurricane Center.
- **Ships (AIS)** from your own receiver, with no internet: run `rtl_ais` or AIS-catcher on an RTL-SDR and send
  NMEA to UDP port 10110 on this computer.
- **SAVE FOR OFFLINE** downloads the base map and the chosen imagery around your station, so they still show
  when the internet is down. Do it before the storm arrives. The last hotspots and storms are kept too.

Code: `osint.py`. The imagery layer names are in one table at the top of that file.

## What's new in 3.23: Spanish and Portuguese, and chat translation - English stays on the air

- **The face plate in Spanish and Brazilian Portuguese.** MENU > STATION > Language. *Automatic* follows the
  browser or phone language. About 1,100 texts are translated, including every hover help. Callsigns, the
  packet log and received bulletins are never translated: they show exactly what was on the air.
- **Language editions.** `Tradewind-3.23-<platform>-Sh.zip` is Spanish, set for Argentina (APRS 144.930).
  `-Pt.zip` is Portuguese, set for Brazil (APRS 145.570). They are the same app: a small `edition.json` chooses
  the first-run language and band-plan zone. Each zip carries its press release.
- **Chat translation (MENU > STATION > Language & translation).** English stays the language on the air for global
  communication:
  - a chat typed in another language is translated to English **before it is transmitted**;
  - a chat received in another language is translated into yours **before it is shown**;
  - the original is always shown under the translation, because machine translation can be wrong;
  - engines: MyMemory (internet, no account), **LibreTranslate** (your own server - on a Raspberry Pi at the club
    or the EOC it keeps working when the internet is down), DeepL (API key, best quality) and Argos Translate
    (fully offline on the PC);
  - callsigns, Q-codes, grid squares, numbers and frequencies are protected, and the emergency forms always go
    out in English.
- If the engine can't be reached, the chat goes out as typed and says so. It is never held back.
- Translations: `i18n/es.json`, `i18n/pt.json`. `python tools/i18n_extract.py --missing es` lists new screen text
  that still needs translating. The next languages planned are French (Fh), German (Gn), Russian (Rn) and Polish (Ph).

## What's new in 3.22: Gale - the Tradewind calling mode has a name

Tradewind's own selcall mode is now called **Gale**: an open, documented HF calling and link mode with your
callsign in every frame, a signal report (beacon + 4-tone revertive), page text, GPS, emergency and telcall
between Tradewind stations. Standard CCIR 493-4 remains for Barrett / Codan / Icom radios. Saved settings that
said "Tradewind" are changed to Gale automatically. Faster Gale data modes (Gale-2, Gale-4 ...) may follow.

## 3.21.2: Android version number

- The Android app now shows its real version (e.g. 3.21.2) instead of 1.0. Each CI build is signed with a new
  debug key, so **uninstall the old Tradewind before installing a new APK** - otherwise Android keeps the old one.

## 3.21.1: Android fix

- The Android app stopped at start-up with "No module named 'numpy'" (the satellite receiver module needed numpy,
  which the Android build does not include). It now starts; satellite decoders and HF Calling still need the PC / Pi build.

## What's new in 3.21: Barrett 2050 testing - 6-digit INT, scan preamble, selcall recordings

- **Barrett INT 1 / INT 2**: Tradewind's standard format is the Barrett "International" protocol, 4-digit (INT 1)
  and 6-digit (INT 2). Set the Barrett channel's SELCALL format to International to test with Tradewind.
- **Scan preamble**: tell Tradewind how many channels the called radio scans; it sends Barrett's recommended
  0.5 s per channel + 1 s preamble.
- **Recordings**: every selcall heard is saved as a WAV + notes file (received/hf), and RECORD LAST 30 s saves
  anything Tradewind did not recognise. Frames with correct phasing but an unknown layout (for example OEM)
  are shown as raw symbols, so a new format can be added from real recordings.
- OEM 1 / OEM 2 (Codan-compatible) formats are not included: they are not published, and the 6-digit OEM
  mode uses a privacy key. Amateur Tradewind stays clear text.

## What's new in 3.20: standard CCIR 493-4 selcall with Barrett, Codan, Icom - and call pop-ups

- **Standard 4 and 6 digit selcall (CCIR 493-4 land mobile)**, the format built into Barrett, Codan, Icom and
  similar HF radios: Tradewind now decodes their **Selcall, Beacon (format 123) and Beacon-99 calls** to your ID
  (e.g. 115555) and acknowledges them, and can **send Selcall and Beacon calls to those radios**. The frame follows
  the published worked example (GM4SLV) exactly; tones 1700 / 1870 Hz. A Morse callsign ID follows each standard call.
- **Gale** (the Tradewind calling mode, named in v3.22) stays for Tradewind-to-Tradewind calls with callsign, signal report, page text, GPS,
  emergency and telcall. Pick per call, or set the default; incoming calls in either format are always decoded.
- **Pop-up and flashing screen** for selcalls, beacon calls, ALE calls, LINKED and emergencies, plus optional desktop
  notifications, phone vibration and a blinking browser tab. The flashing stops for "reduce motion" settings.
- Fixed a face-plate start-up error that stopped some later settings handlers in the amateur edition.

## What's new in 3.19: HF alert sounds, frequency picker, amateur selcall tones

- **Alert sounds** on the face plate for each HF event: selcall ring, two-tone emergency siren, beacon blip,
  the 4-tone revertive, ALE call, LINKED chord, soft sounding tick and aircraft-style SELCAL tones.
  Switch them on or off and set the volume in HF CALLING; TEST SOUNDS plays them all.
- **Frequency picker**: pick from HFN ALE channels, HFL voice / emergency-relief channels for selcall and beacon
  calls, or Caribbean aviation (SELCAL, listen only), or type any kHz. GO tunes the radio; ADD puts it in your
  channel list. Lists from HFLINK, ARRL and ICAO area tables (checked Nov 2026) - always check your band plan.
- **Selcall tones**: 1700 / 1870 Hz (the amateur / land-mobile pair HFLINK lists) is now the default. Tradewind
  listens for that pair in both polarities and for the marine 1615 / 1785 Hz pair, and answers each caller in its tones.
- **SELCAL 32**: the aircraft SELCAL decoder knows all 32 ASRI tones (T-Z and 1-9 added).
- **IC-9100**: sound modem on its USB audio CODEC + CI-V 7Ch; Tradewind sets USB-D, filter 1, for HF calling.

## What's new in 3.18: HF Calling - selcall and ALE

Hail and be hailed on HF the way commercial HF radios do, with an ordinary SSB radio in USB.
Open **HF CALLING - SELCALL & ALE** on the face plate. Full guide: [docs/HF_CALLING.md](docs/HF_CALLING.md).

- **Selcall** in the CCIR-493 style (100 baud FSK): selcall, **beacon call with 4-tone revertive** and signal report,
  **page** (short text), **GPS call**, **emergency call** with position, **telcall** (number only). Up to 10 own IDs.
- **2G ALE** (MIL-STD-188-141): scanning calls, 3-way handshake to LINKED, soundings, SNR exchange, up to 10 addresses,
  one-click HFN amateur ALE channels.
- **Scanning** across your channels with CAT radios; it stops when a call or ALE signal appears.
- **Link quality**: SNR both ways per station and channel, and the data mode to use (300 baud, Robust, Robust DX).
  **USE THIS LINK** puts APRS chat on the linked channel with the Robust modem.
- **ARINC SELCAL** decode (receive only).
- Clear text only, with your callsign. Transmits only inside the amateur HF bands. No OEM (Codan / Barrett) formats
  and no encrypted calls. `python hfcall.py --selftest` checks it all in simulated noise.

## What's new in 3.17: Satellite Watch from the command line, clear-text-only Tradewind

- **`iss.py` on its own**, no app needed. It works over SSH on a headless Raspberry Pi:
  - `python iss.py --selftest` checks SGP4 against the published reference, the TLE checksums, grid squares and the beacon rules.
  - `python iss.py GK03ec --min-el 10` lists the next passes from the orbit data Tradewind saved. Each pass shows rise and set times
    and directions, the highest elevation and the planned beacon times on 145.825 MHz FM, path ARISS. These are the same numbers the face plate shows.
  - `--tle FILE`, `--catnr N` and `--hours H` pick another orbit file, satellite or time span.
- **Tradewind is now clear text only.** Encrypted commercial messaging moved to the separate Tradewind Commander edition, and the
  `cryptography` package is no longer needed. Settings saved in commercial mode come back in amateur mode.
- **3.17.1:** on Windows, a serial port typed as `12` now becomes `COM12`. Hailing your own callsign now says so plainly.
- **Packages for live testing:** `python tools/build_editions.py` makes the Linux and Raspberry Pi zips. The installer now works for both editions.

## What's new in 3.16: satellite receivers - pictures, video, telemetry

In **SATELLITE WATCH MODE**, choose the satellite *and what to do* on its passes. Tradewind predicts the pass,
switches the radio, follows the Doppler shift, records, and decodes.

| Satellite | What | Frequency | Hardware | Decoded by |
|---|---|---|---|---|
| ISS | APRS beacons (v3.15) | 145.825 FM | IC-9100 / FT-991A | Tradewind |
| ISS | **SSTV pictures** | 145.800 FM | IC-9100 / FT-991A | **Tradewind (built in)**: PD120, PD180, Robot 36, Martin M1, Scottie S1 |
| FUNcube-1 (AO-73) | telemetry, BPSK 1200 | 145.935 USB | IC-9100 / FT-991A | [gr-satellites](https://gr-satellites.readthedocs.io) from the recorded pass |
| JY1Sat (JO-97) | telemetry, BPSK 1200 | 145.840 USB | IC-9100 / FT-991A | gr-satellites |
| MESAT-1 (MO-122) | telemetry, BPSK 1200 | 435.800 USB | IC-9100 / FT-991A | gr-satellites |
| Meteor-M N2-4 | LRPT pictures | 137.900 | RTL-SDR + V-dipole | [SatDump](https://www.satdump.org), started for each pass |
| GOES-19 (75.2 W) | HRIT/EMWIN weather | 1694.1 | SDR + dish + LNA | SatDump, runs continuously (66 deg up from Barbados) |
| GOES-18 (137 W) | HRIT/EMWIN weather | 1694.1 | SDR + dish + LNA | SatDump (only ~4 deg up from Barbados) |
| ISS | **HamTV video** (DVB-S, 2 Msym/s) | 2395 MHz | SDR + 2.4 GHz dish + downconverter | leandvb, then FFmpeg saves **H.264 MP4** |

- **Radio receivers** (receive only, nothing is transmitted): the radio goes to the downlink 1 minute before AOS
  in the right mode (FM data for SSTV, USB data for BPSK), is retuned every 10 s to follow the Doppler shift,
  and the pass audio is recorded. At LOS, SSTV pictures are decoded by Tradewind itself; telemetry goes through
  gr-satellites (`gr_satellites <NORAD> --wavfile ...`), giving a hex dump and a KISS file.
- **SDR receivers** run alongside the radio, one at a time on the SDR: a Meteor or ISS pass interrupts the GOES
  feed, which resumes afterwards. Tradewind runs `satdump live meteor_m2-x_lrpt` / `goes_hrit` with your SDR,
  gain and the pass length. HamTV uses `rtl_sdr | leandvb | ffmpeg` through a downconverter (set its LO), or your
  own command for a HackRF / Pluto; at LOS the MPEG-TS becomes an MP4 (H.264) with a thumbnail.
- **RECEIVED**: every picture, video and telemetry file, playable in the face plate (also from a phone).
- Not receivable with this kind of station: NOAA-20/21 and Suomi NPP (X-band HRD, 15-25 Mbps, needs a tracking
  dish) and FOSSASAT-2E1 (LoRa, needs a LoRa module).
- External decoders are optional: install SatDump, gr-satellites, leandvb and FFmpeg for the receivers you use;
  the panel shows which are found.

## What's new in 3.15: Satellite Watch Mode (ISS and APRS satellites)

Open **SATELLITE WATCH MODE** on the face plate and tick *Satellite Watch*.

- **Pass prediction from your grid square** for the selected satellite (ISS = NORAD 25544 by default, or any
  NORAD number). The panel lists the passes in the next 36 hours - rise and set times and directions, the
  highest elevation and when it comes, how many beacons each pass gets - and, during a pass, where the
  satellite is now (azimuth, elevation, range). A 6-character grid square (e.g. GK03ec) gives the best times.
- **Orbit data from N2YO, AMSAT and NASA**, plus CelesTrak. Tradewind uses the freshest, shows each source's
  age and how many km it differs from the one in use, and warns if they disagree. NASA's own ISS trajectory
  file (J2000 state vectors, precessed to date) is the ISS fallback when no TLE can be reached. N2YO needs a
  free API key (n2yo.com > Account > API); the others need nothing. Everything is cached, so passes keep
  working offline. The orbit is computed with SGP4 in pure Python (`iss.py`), checked against the published
  reference values - no extra packages, so it works on Android too.
- **Satellite Switch** (CAT radios: Icom IC-9100 over CI-V, Yaesu FT-991A over CAT, and the other radios
  Tradewind already tunes): 1 minute before each pass the radio moves to **145.825 MHz FM data** (or the
  frequency you set), and back to your APRS frequency at LOS. The normal position beacon waits meanwhile.
  Without CAT, the log tells you when to change frequency.
- **Beacon sequence from the horizon** (tick *Start the beacon sequence*). As soon as the prediction puts the
  satellite on the horizon (or the start elevation you set), your position goes out on path `ARISS`, RF only:
  - **one a minute while it is rising** (before its highest point);
  - **at most 2 more after the highest point**, while it sets;
  - **never more than 5 in any 5 minutes**.

  Each beacon carries your grid square, its number in the pass and the elevation (e.g. `Tradewind via ISS GK03 #3 el42`).
  Needs RF switched on and Modem 1200 (satellite digipeaters decode 1200 baud AFSK).

## What's new in 3.13

- **Caribbean map on the DX radar**: coastlines and borders from Puerto Rico in the north to Suriname and French Guiana in the south, Venezuela in the west and the Atlantic to 1,000 miles east of Barbados (Natural Earth 1:50m, public domain). Ranges 200 / 400 / 800 km and 1,000 miles; rings show km and miles when zoomed out.
- Digipeater alias: the example now fits the 6-character limit (e.g. BRBDOS or 8P6GC-1).

## What's new in 3.12

- **DX radar** (APRS DX - Islands): a radar-style globe centred on your station, with true bearings and distances. It shows the islands (green and flashing when open, with the path drawn from you), stations heard on RF (orange, with call signs), and the PSKReporter stations behind each opening (blue). Range 200-800 km.
- **DX beacon burst**: when an island opens, Tradewind sends 4 DX beacons in one minute (15 s apart, numbered 1/4-4/4), at most once an hour per island. In Robust DX each beacon takes about 22 s, so 2 fit in the minute.

## What's new in 3.11

| Feature | Where | What it does |
|---|---|---|
| **Robust DX** (SSB APRS) | MENU > RADIO / TNC > Modem | Tradewind Robust at half speed (8-FSK, 15.625 baud, 125 Hz wide) for 2 m / 70 cm DX in USB and weak HF paths. In simulation it decodes 8 of 8 frames at **-14 dB SNR** (2.5 kHz), where Robust stops at about -12 dB, and tolerates radios up to ±300 Hz off frequency. Tradewind tunes the radio to USB data mode on the **Robust / DX dial frequency** (default 144.150 - agree one with the other islands). |
| **Robust FM** | MENU > RADIO / TNC > Modem | The Robust waveform (8-FSK, ~44 bit/s, ~11 s per packet) sent through an FM radio in FM data mode on a **simplex frequency you choose** (default 145.570). For FM-only radios and FM links between Tradewind stations. Decodes a few dB below 1200 baud on FM, but FM mutes below about +10 dB, so Robust DX in USB reaches much further. Tradewind refuses 144.390 / 144.800 / 145.175 (APRS), 145.800-146.000 and 435-438 (satellites) and the 144.0-144.3 weak-signal segment. Robust and Robust FM decode each other. |
| **APRS DX - Islands** | Home screen, under the chat | Distance, beam heading and path type (line of sight to high ground, or tropo duct / HF) from your grid square to St Vincent, St Lucia, Grenada, Martinique, Dominica, Tobago, Trinidad, Guadeloupe and Antigua. After each PSKReporter check it marks an island **OPEN** when spots show the band open toward it, and can send a DX beacon (once an hour per island). |
| **Wide-area digipeater** | MENU > RADIO / TNC > Digipeater type | Besides fill-in (WIDE1-1), a wide-area mode for a high site serving a whole island: WIDE2-1 and WIDE2-2, counted down, never more than 2 hops. |
| **Weak-signal 1200 baud** | MENU > RADIO / TNC | Four decoders in parallel (different tone balance and clock tracking), repair of packets with 1-2 bad bits, and FX.25 receive. Optional FX.25 transmit (Reed-Solomon, 16 check bytes) that ordinary APRS radios still decode. In simulation the 50%-decode point improves by about 1 dB, and about 2 dB with FX.25. |

### Measured in simulation (white noise, SNR in 2.5 kHz)

| Modem | 50% decode point |
|---|---|
| 1200 baud, previous decoder | about +6.8 dB |
| 1200 baud, 4 decoders + bit repair | about +6.0 dB |
| 1200 baud, FX.25 both ends | about +4.8 dB |
| Tradewind Robust | about -12 dB |
| **Tradewind Robust DX** | **-14 dB or better** (8 of 8 frames at -14 dB) |

FM radios stop passing audio below roughly +10 dB carrier-to-noise, so for really weak paths use Robust DX in USB, not FM.
Robust and Robust DX work only between Tradewind stations; frames heard can be gated to APRS-IS (RX iGate) so they still show on aprs.fi.

## Fill-in digipeater, iGate and TNC in one

With one radio (for example the IC-9100 on your APRS frequency), Tradewind can be a complete APRS station on its own:
the **TNC** (built-in 1200-baud sound modem), an **iGate** (MENU > APRS-IS) and a **fill-in digipeater**.

Switch on **Digipeater** under MENU > RADIO / TNC and choose **Fill-in** or **Wide-area**. It repeats a packet once when:
- its first hop is **WIDE1-1**, for example `8P6XX>APRS,WIDE1-1,WIDE2-1:...` goes out as `8P6XX>APRS,8P5AB-10*,WIDE1*,WIDE2-1:...`, or
- the sender routes it through your callsign or your optional **alias** (up to 6 characters, e.g. `BRBDOS`).

It never repeats its own packets, a packet heard again within 30 s, internet-gated traffic (TCPIP/TCPXX), RELAY/TRACE paths,
or WIDE1-1 that isn't the first hop. It repeats at most 10 packets a minute by default (1-60), and the station's
10%-of-airtime limit still applies. Repeated packets appear as **DIG** in the packet log.
It works on 1200-baud VHF/UHF APRS (sound modem, KISS TNCs, or an SDR with a second radio link), not on the HF modems.
Run an unattended digipeater only where your licence allows it.

## TNC options

| Mode | Use for |
|---|---|
| Built-in sound modem | IC-9100, IC-705, IC-9700, IC-7100, FT-991A (built-in USB audio); FT-2980R, FT-7900R/8800R/8900R, FTM-400/300/200 and other radios via Digirig, SignaLink, AIOC or CM108 interfaces |
| KISS TCP | Direwolf (port 8001), UZ7HO Soundmodem (port 8100) |
| KISS serial | Kenwood TH-D74 / TH-D75 / TM-D710 built-in TNC, Mobilinkd |
| None | APRS-IS only |

These PTT methods are supported:
- VOX
- Serial RTS or DTR (Icom, Yaesu, Digirig, AIOC)
- CM108 GPIO (Linux `/dev/hidrawN`)
- Icom CI-V command (IC-9100 and other Icoms, no extra software needed)
- Yaesu CAT command `TX1;` (FT-991A and newer Yaesu radios)
- Hamlib `rigctld` for CAT PTT on any radio Hamlib supports

### Radio notes

- **Icom IC-9100.** Uses one USB cable for audio and control. Pick "USB Audio CODEC" for audio, set PTT to Icom CI-V, address `7C`, 9600 baud. On the radio, set DATA MOD to USB. Tradewind tunes the radio to the APRS frequency in FM data mode for you. Close loggers and WSJT-X first, because only one program can use the CI-V port.
- **Yaesu FT-2980R.** Has no data jack and no CAT port. Connect through the mic jack and the external speaker jack with a SignaLink (VOX) or a Digirig with a Yaesu mic cable (Serial RTS). Check the cable's mic-jack pinout against the radio manual. Keep TX audio low, and use Low or Mid power for long sessions.
- **Yaesu FT-7900R / FT-8800R / FT-8900R / FTM-400 / FTM-300 / FTM-200.** Use the rear DATA jack at 1200 bps with a soundcard interface cable for that model.

### Automatic tuning (CAT)

Tick **Tune the radio to the APRS frequency** (MENU → RADIO / TNC) and pick a frequency:
144.390, 144.800, 144.930, 145.570, 145.825 (ISS digipeater) or your own.
When the station turns on, Tradewind sets the radio to that frequency in FM data mode (FM-D / DATA-FM).
When it turns off, it puts the radio back on the frequency and mode it was using before.

Tuning works when the PTT method is a CAT link:
- **Icom CI-V**: IC-9100 (address 7C), IC-705 (A4), IC-9700 (A2), IC-7100 (88)
- **Yaesu CAT**: FT-991A and newer Yaesu radios
- **Hamlib rigctld**: any radio Hamlib supports

Radios without a CAT port, such as the FT-2980R, have to be set by hand.
If you choose 145.825 for the ISS, set the RF path to `ARISS`, and only transmit while the ISS is overhead.

## Live propagation map

Below the face plate, a map draws every Caribbean 2m/70cm path that PSKReporter saw during the look-back window.
Lines are coloured by mode (TEP orange, tropo duct teal, Sporadic-E pink); 2m lines are solid and 70cm lines dashed.
Hover over or tap a line to see the stations, distance, digital mode and signal report.
The map refreshes after every check, which is every 10 minutes by default.
It needs an internet connection for the map tiles.

## Face plates

Use the **FACE PLATE** buttons at the top of the page to switch looks at any time. Each device remembers its own choice.
- **Classic:** the original radio-style panel.
- **Ops Console:** a desktop dashboard with a side menu, status chips, opening cards, the live map, an alert center, chat and the packet log.
- **Field:** a light, high-contrast phone layout with a big power button, an "open now" card and large Beacon / Menu / Check buttons.

All settings stay under **MENU** (or **Settings** in the Ops Console).

## Two-way chat (2m / 70cm)

You can chat station to station using standard APRS messages, with a handshake so both operators agree first:

1. Type the other station's callsign under **TWO-WAY CHAT**, choose how to send, and press **HAIL**.
   **RF only** is a real test of the propagation path.
2. Their Tradewind plays a call-out tone and shows **Accept / Decline**.
3. When they accept, you get **"accepted - press Accept to confirm"**. Press **Accept**.
4. The link opens on both sides and you can chat. **End link** closes it.

Every message is numbered and resent (after 30, 60 and 120 s) until the other station acknowledges it, and each one shows *sending*, *delivered* or *not delivered*.
A completed handshake over RF proves the path works both ways.
Operators using APRSdroid, a TH-D74/D75 or another APRS radio can take part too: they see the request as a message and reply **ACCEPT** or **DECLINE**. Plain APRS messages they send you appear in the chat, and you can reply.

### Built for outages, disasters and off-grid travel (v2.0)

- **Works with no internet.**
  - RF chat, forms, the heard-stations list and the logs all run without internet.
  - The map library and every map area you have viewed are saved on the computer.
  - Open Tradewind once while online, and pan around the islands you care about, so the map is ready for an outage.
- **Hail retries.** Choose how often a hail repeats: once, 4 times, 10 times or **until received**, every 30 s to 15 min. "Until received" keeps calling through a fading opening until the other station's radio acknowledges it.
- **Stations heard on RF.** A live list of every station your radio decodes, with last-heard time, packet count and whether it was direct or through a digipeater. A **HAIL** button sits next to each one.
- **Chats survive restarts and power cuts.** They are saved to disk.
- **ICS-309 communications log.** **DOWNLOAD LOG (ICS-309)** saves every chat message as a spreadsheet (CSV) with local and UTC time, from, to and route, ready for an EmComm after-action report.
- **HF chat.** Choose the **300 baud HF** modem (1600/1800 Hz on USB) under MENU > RADIO / TNC to use the chat and forms on HF.
- **More radios.**
  - **Icom:** IC-7300, IC-7610, IC-2730 / IC-5100.
  - **Kenwood:** TS-590 / TS-890, TM-V71.
  - **Yaesu:** FT-710 / FTDX10 / FTDX101, FT-5DR / FT-3DR / FT-65.
  - **Xiegu:** X6100, G90 / G106.
  - **Radtel / Quansheng / Baofeng:** RT-890, RT-4D, UV-K5, UV-5R (AIOC cable).
- **Help everywhere.** Hover over any setting, or tap its **?**, for a plain explanation.

### Multi-speed links and automatic link selection (v3.0, Phase 2)

Add a **second radio link** under MENU > RADIO / TNC, for example 70cm at 9600 baud through Direwolf next to your 2m 1200-baud radio. Choose **Auto** under "Send via" in the chat, and Tradewind:
- measures delivery, round-trip time and throughput for each station on each link;
- sends on the link with the best expected throughput (faster links are preferred while they deliver);
- **falls back** to the slower link after two lost tries in a row, and **tries the faster link again** after 10 minutes;
- resends only the messages that were lost, because each message or form part is acknowledged on its own;
- returns acknowledgements on the link the message arrived on.

**PROBE** in the chat sends a short test on each link and shows the reply time.
**MAKE A DIREWOLF SETUP FILE** writes a ready-to-use Direwolf configuration for 1200 AFSK, 2400 QPSK, 4800 8PSK or 9600 G3RUH, with IL2P or FX.25 error correction.
The second link can also be UZ7HO Soundmodem, VARA FM (KISS port) or a hardware KISS TNC. Speeds above 1200 need a radio data port that supports them; 9600 needs a "9600" data port.

### Tradewind Robust: weak-signal text for HF / SSB (Phase 3)

A modem built for paths that are too weak for packet radio. Choose **Tradewind Robust** as the modem under MENU > RADIO / TNC and use USB (upper sideband).

**How it works:**
- 8-FSK at 31.25 baud: a 250 Hz-wide signal centred near 1.5 kHz.
- Rate-1/2 convolutional coding (K=7) with soft-decision Viterbi decoding, an interleaver and a CRC.
- A Costas-array preamble finds the signal in time and frequency, so tuning errors up to about ±200 Hz are tolerated.

**Performance:** about **44 bit/s**, so a chat message takes 10–20 s on air. In simulation (white noise, 2.5 kHz bandwidth) it decodes reliably down to **about -12 dB SNR**, below the point where the signal is audible. Real HF fading and interference will cost some of that margin, so test on the air before relying on it.

Chat, forms, store-and-forward and relay all work over it, with longer resend times. Both stations need Tradewind Robust; it does not talk to other modems.

### Off-grid and disaster features (Phase 4)

- **Store and forward.** A message that cannot be delivered is kept for up to 24 h. It is resent automatically as soon as that station is heard on the air again (any packet or beacon), and survives a restart.
- **Relay through another station.** Under **SEND THROUGH A RELAY STATION**, give a relay station and a final destination. The relay passes the message on, marked "de <you> via <relay>", and tells you when it is delivered. The relay must tick **Act as a relay** (MENU > STATION).
- **Net check-ins.** The **Net check-in** form sends status (Safe / Need help / Emergency / Evacuated), location and number of people. Net control gets a live **NET CHECK-INS** roster.
- **Works with no internet.** Everything above runs over RF alone; see v2.0.

### Message forms

The **FORMS** button in the chat sends short structured reports, styled on Winlink / ICS forms:
- SITREP
- weather observation (spot report)
- forecast relay (the latest Tradewind weather bulletin)
- damage assessment
- shelter status
- medical / casualty report
- resource request
- welfare check
- general message (ICS-213 style)

Each form becomes one or more numbered messages of up to 67 characters, e.g. `WXOBS 201225L 1/3 Ocean City, St Philip. Wind ENE 35 G50kt...`. Each message is acknowledged like any other chat message.

## New in v3.8: Wolf auto-call on 2m RF

Wolf Mode watches PSKReporter in the background. When a long-distance station is spotted on 2m **and** is active on APRS,
Tradewind can now **call it automatically on 2m RF** while the path is open:

- **Auto-call** (opt in): Wolf panel or MENU > PROPAGATION. Off by default.
- It only calls on RF when: the PSKReporter spot is fresh (default within 15 minutes - the path is open now), the spot is on the
  same band as your APRS radio, and the DX station uses the **same APRS frequency** as you (e.g. Puerto Rico 144.390 yes,
  Brazil 145.570 no). Otherwise it can send the call by internet instead (can be switched off).
- Message (editable, max 67 characters): `8P5AB GK03: 2m DX via APRS on Tradewind! 1060km TROPO. QSL? 73`
- Limits stay: each station once a day, your hourly ping limit, STOP replies honoured, never on satellite frequencies, never while on a chat channel.
- Manual: the Wolf list shows **CALL ON 2M** when the path is open now, or **PING** (internet) when it isn't.
- **Proof**: when the DX station's ack comes back over RF, the **I MADE IT** card shows "APRS message sent on 2m RF and
  ACKNOWLEDGED", with the round-trip time and the PSKReporter path - two-way APRS DX evidence.

The I MADE IT card now names the station's APRS software (e.g. APRSdroid) instead of the raw packet header, and the map keeps true proportions.

## New in v3.7: setup wizard, sharing, DX cards, field-test report

- **Setup wizard** - five steps from callsign to on the air.
- **I MADE IT** (home screen) - a picture card with the proof of a 2m / 70cm DX contact: callsigns, grid squares, distance, UTC time and the evidence - a PSKReporter reception report (independent), or an APRS packet heard **direct** on RF (no digipeater) with any two-way chat. Contacts added by hand are labelled "logged by operator". Save the picture or share it.
- **SHARE** - invite a ham (message plus a QR code), an opening alert, or the net check-in list. Passwords, PIN, exact position and private chats are never included.
- **Opening alerts to WhatsApp, Facebook and email - opt in.** All off until ticked under MENU > PROPAGATION. When 2m / 70cm opens, the alert shows a button for each ticked app; nothing is posted by itself. (Facebook can't take pre-filled text, so the alert text is copied for you to paste.)
- **Field test report** (MENU) - messages sent and delivered, median and worst delivery time, by route and by station, stations heard, recent errors. No positions or message text. Send it to 8P5AB / 8P5DG after a test session.
- **Delivery time** on every delivered message ("✓ delivered in 4 s").
- **Safeguards**: 70 cm limited to the range on your licence (default 430-440 MHz; Europe/Japan 2 m limited to 144-146); the face plate refuses unknown host names (stops hostile web pages reaching the station); the KISS server only accepts this computer and the local network; **licences and credits** page (footer link).
- Fixed: the callsign box didn't turn upper-case or show red on an error (two elements shared one id).

## New in v3.6: frequencies follow your grid square

Tradewind now works out your **band-plan zone** from the grid square you enter, and sets the hail / APRS frequency and the chat (QSY) channels to match:

| Zone | APRS / hail | Chat channels (automatic) |
|---|---|---|
| North America & Caribbean (IARU Region 2) | 144.390 | 144.510-144.590, 145.030-145.090 (20 kHz apart) |
| Europe, Africa & Middle East (IARU Region 1) | 144.800 | 144.850-144.975 (25 kHz apart) |
| Brazil | 145.570 | none - add your own |
| Argentina / Uruguay | 144.930 | none - add your own |
| Japan / China | 144.640 | none - add your own |
| Australia | 145.175 | none - add your own |
| New Zealand | 144.575 | none - add your own |
| Other Asia-Pacific | 144.390 (check your country) | none - add your own |

**Manual override** (MENU > RADIO / TNC): pick the zone by hand (border areas, or where your country differs), and switch *Chat channels* to **Manual override** to type your own list, e.g. if a channel clashes with a local repeater. A note under the settings shows exactly which frequencies will be used.

- Channels on APRS, 145.010, weak-signal, beacon or satellite segments are refused for your zone.
- With no chat channels, chats stay short on the APRS frequency and QSY is not offered.
- **Hails and email are switched off on satellite / ISS frequencies** (145.800-146.000, 435-438). Internet hails still work.
- **Mail security**: the gateway checks the mail server's certificate (TLS 1.2 or newer) before sending any password, and refuses to send a password unencrypted. Only a mail bridge on the same computer (Proton Mail Bridge) is exempt.
- **Mail provider presets** in EMAIL settings: Gmail, Zoho, Fastmail, Proton Mail Bridge (paid Proton plan; Bridge must run on the gateway computer).
- Older settings: the old 144.390 default becomes *Automatic*; a hand-edited chat list becomes the *Manual override* list.

## New in v3.5: email, disaster sessions, Wolf Mode, simpler chat

**Email by radio (two options, choose in EMAIL settings)**
- **EMAIL-2**: the public APRS email service. Short emails, numbered parts. Replies must start the subject with your callsign and a colon.
- **Tradewind gateway**: a Tradewind station with internet sends and receives email through its own mailbox. Set up a dedicated mailbox with an app password; passwords stay on the station and are never shown on the face plate.
- Limits: 500 characters, 10 emails a day, 10-minute session. Hams only. Non-ham (third-party) addresses work only while a **disaster session** is on.
- Never sent on 145.800 / 145.825.

**Disaster session** (EMAIL panel): start with a reason and hours; a red banner shows while it is on; it ends itself and is logged.

**Wolf Mode** (PROPAGATION settings and chat): finds long-distance 2m/70cm stations on PSKReporter that are also on APRS. Pings go by internet only, 5 an hour, each station once a day. A STOP reply is honoured.

**Simpler chat**
- Tap any callsign (packets, heard list, roster) for MESSAGE BY RF, MESSAGE BY INTERNET, HAIL, aprs.fi or BLOCK.
- RF / INTERNET / AUTO switch on every chat; QSY, PROBE LINKS, "Keep this chat off the internet" (NOGATE) and BLOCK are under the ⋯ menu.
- Carrier sense: Tradewind waits for a clear channel before transmitting.

**Fixes**: HAIL AGAIN button hiding other chat buttons (v3.4); queue jam with three or more held messages; position beacon now uses "=" (messaging capable).

## New in v3.4: QSY, automatic chat channels and reply-acks

A chat on the APRS frequency shares airtime with every beacon. One message and its acknowledgement take about 1.7 s direct, or about 3.5 s through a digipeater, so a lively chat can use 12-25% of the channel. Long chats should move.

- **144.390 for the handshake, then QSY:** in an open chat, tap QSY ("Auto - first free" is the default). The other station gets Move / Stay. Both radios retune by CAT; without CAT, Tradewind tells you what to set. No contact on the new channel within 2 minutes means both go back to APRS automatically. **Back to APRS** or **End link** returns both stations.
- **Automatic free channel:** every QSY agreement is sent on 144.390, so every Tradewind station hears which channels other pairs have taken and offers the first free one. A channel frees up when that pair returns or ends, or after 30 minutes.
- **Reply-acks (APRS 1.1):** between stations that support it, Tradewind waits up to 8 s before acknowledging; if you reply in that time, the acknowledgement rides inside your reply instead of a separate packet.
- **Direct path:** chat with a station heard directly in the last 30 minutes, or on a chat channel, is sent with no digipeater path, which halves its airtime.
- While moved, your beacons and RF alerts pause (APRS-IS still works). After 5 messages on the APRS frequency, Tradewind suggests a QSY.

**Chat channels (default, in the order offered), 20 kHz apart:**

| Channels (MHz) | IARU Region 2 band plan | Note |
| --- | --- | --- |
| 144.510, 144.530, 144.550, 144.570, 144.590 | 144.500-144.600 local option | Confirm with your national society |
| 145.030, 145.050, 145.070, 145.090 | 145.000-145.100 data (10 kHz channels, 12 kHz max) | 145.010 skipped: protected for Caribbean APRS |

A 1200-baud FM packet signal is about 10-12 kHz wide, so channels sit 20 kHz apart to avoid adjacent-channel interference. Tradewind refuses chat channels in the weak-signal segment (144.000-144.400), the beacon and ISS segment (144.400-144.500), on 145.010 and on satellite frequencies. Change the list under MENU > STATION.

**Saving airtime:** a shorter TX delay helps every packet. Many modern radios switch fast enough for 150-200 ms instead of 300 ms (MENU > RADIO / TNC); test with a friend before lowering it.

## New in v3.3

**Linux and Raspberry Pi.** Download `Tradewind-linux.tar.gz` from Releases, unpack it, and run `bash install_linux.sh` in the folder. Add `--sdr` for the RTL-SDR tools, and `--service` to start Tradewind at power-on on a headless Pi, which you then use from your phone at `http://<pi-address>:8073`.

**iPhone and iPad.** There's no App Store app. Instead, open Tradewind running on a PC or Raspberry Pi in Safari on the same network, tap Share, then **Add to Home Screen**. It opens full screen like an app. Set a station PIN first (MENU > STATION).

**RTL-SDR receive.** TNC type "RTL-SDR dongle" listens on the APRS frequency with Tradewind's own decoder. It's receive-only: good for a listening post or an RX iGate. To transmit as well, add a radio as the second link.

**Be a TNC for other apps.** Tick "KISS TNC server" (MENU > RADIO / TNC) and Xastir, YAAC, APRSIS32 or PinPoint can connect to Tradewind's modem on port 8001. Packets they send must carry your callsign.

**Full iGate.** Besides gating RF to APRS-IS, Tradewind can pass internet messages to stations heard locally on RF in the last 30 minutes (standard third-party format, at most 30 an hour). Messages gated by other iGates are now read by the chat too.

**RF first, then relay, then APRS-IS.** The default chat route tries RF directly. If there's no answer, it asks up to two Tradewind stations heard directly in the last 30 minutes to relay. If none of them confirms delivery within 4 minutes, it sends the message over APRS-IS. You can follow each step in the chat.

**Tradewind badge.** Stations whose packets carry Tradewind's code (APZPRP) or that use the TW-LINK handshake get a green TRADEWIND badge in "Stations heard". Counts for today and this week show the network growing, and "Tradewind only" filters the list.

## Good-neighbour limits (v3.2)

Tradewind has limits built in so it can't be used, by mistake or on purpose, to flood the channel or pester other stations.

| Area | Limit |
|---|---|
| PSKReporter | at most 6 checks an hour, at least 10 minutes apart |
| Beacons and bulletins | the same text goes out at most twice an hour; position beacon no more often than every 30 minutes |
| Hailing | at most 5 calls, at least 1 minute apart; "until received" stops after 30 minutes |
| After a "no" | you can't hail that station again for 15 minutes |
| Nuisance callers | a station that calls you more than 3 times in 10 minutes is muted for 1 hour; BLOCK ignores a station completely |
| Chat messages | one unanswered message per station at a time, at least 30 seconds apart (later messages wait their turn) |
| Probes | at most 4 an hour |
| Relay | at most 10 an hour; a message that was already relayed is never relayed again |
| Store and forward | at most 10 waiting messages per station, 50 in all, kept 24 hours |
| Airtime | at most 10% of any 10 minutes on VHF/UHF packet (25% in Robust HF mode, where one message takes 12-45 s) |
| Transmit watchdog | PTT is forced off if one transmission runs past 10 s (1200 baud), 20 s (300 baud) or 50 s (Robust) |
| Digipeater path | at most 2 hops (WIDE1-1,WIDE2-1 or WIDE2-2); WIDE3 and above, RELAY and TRACE are refused |
| Callsign | nothing is sent until a real callsign is set (N0CALL and similar are refused) |
| Station PIN | phones and other computers on your network need the PIN to open Tradewind; "Lock settings" also asks for it before settings change |

## Commercial / EmComm messaging: Tradewind Commander

**Tradewind is clear text only.** It contains no encryption code. The self-test checks this on every build.

Encrypted messaging for organisations with a **licensed commercial or emergency-services VHF channel
(148-174 MHz)** is in **Tradewind Commander**, a separate commercial edition. It includes everything
in Tradewind plus AES-256-GCM chat with clear-text station ID, and keeps its settings in
`~/.tradewind-commander`. Contact 8P5AB / 8P5DG for licensing.

## Setting TX audio

Use **MENU → STATION → BCN** to send a beacon while you adjust the TX audio level. Aim for about 3 kHz deviation, which is clean, unclipped audio on a monitor receiver. Keep RX audio at roughly 30–50% on the face plate meter.

## What gets sent

- **Bulletins.** `BLN1VHF`–`BLN6VHF` carry one line each for 2m and 70cm × NA/EU/LA, e.g. `2m OPEN CAR-NA 2 paths best 8P6XX>K4ABC 2582km FT8`. Each is repeated every 30 minutes while the opening lasts. `BLN9` is the TEST button.
- **Position beacon.** The centre of your grid square, every 30 minutes (optional).
- **Satellite beacons** (optional, v3.15 Satellite Watch Mode). Your position on path `ARISS` during ISS passes, from the horizon: 1 a minute while it rises, at most 2 while it sets, never more than 5 in 5 minutes. RF only.
- **Optional RX iGate.** Packets heard on RF are gated to APRS-IS.

## Propagation modes

Tradewind labels every Caribbean opening with its likely mode and lets you choose which modes to watch,
which ones switch RF on, and which ones sound an alert (MENU → PROPAGATION and MENU → RADIO / TNC).

| Mode | Shown as | How it's recognised |
|---|---|---|
| **TEP** (trans-equatorial) | `TEP` | Path to South America that crosses the equator (far station south of 5° S) |
| **Tropospheric ducting** | `DUCT` | 70cm, paths longer than 2,300 km, trans-Atlantic paths (Europe, Canaries, Madeira, Azores, Cape Verde), or outside Es season |
| **Sporadic-E** | `Es` | 2m, 800–2,300 km, May–Aug and Dec–Jan, daytime and evening |

Bulletins include the mode, e.g. `2m TEP OPEN CAR-LA 1 path best 9Y4ZZ>PY7AA 3641km FT8`.
The labels are best guesses from path geometry, band and season; they can't measure the mode directly.

## Weather bulletins (optional)

Tradewind can send scheduled APRS weather bulletins (MENU → WEATHER). Defaults for Barbados:

| Bulletin | Default times (local) | Sent as | Source |
|---|---|---|---|
| General forecast | 08:00 | `BLN1WX`… | Open-Meteo |
| Marine (seas, swell, wind, small-craft caution) | 05:30, 12:00 | `BLN1MAR`… | Open-Meteo Marine |
| Aviation: TBPB METAR + TAF, Piarco FIR (TTZP) SIGMETs | 06:30, 18:00 | `BLN1AVN`… | aviationweather.gov |

**Tropical cyclone alerts** (on by default): every 20 minutes Tradewind checks the National Hurricane
Center. When an Atlantic system is within 1,500 km of Barbados (adjustable), or an NHC advisory puts
Barbados under a hurricane or tropical storm watch/warning, it sends `BLN1TC`… bulletins with each new
advisory, e.g. `HU BERYL adv 010: 12.1N 57.6W 115kt 961mb mov WNW 20mph` /
`Hurricane BERYL is 244km ESE of Barbados` / `HURRICANE WARNING IN EFFECT FOR BARBADOS`.
The face plate chimes and speaks the alert.

These are automated, unofficial summaries. For official forecasts and warnings use the
Barbados Meteorological Services and the Department of Emergency Management.
Grantley Adams (TBPB) lies within the Piarco FIR (TTZP).

## Tuning

**Default rule:** a band counts as open when there are at least 2 distinct Caribbean paths of 800 km or more, or one path of 1500 km or more. Both thresholds are in **MENU → PROPAGATION**.

**Query limit:** Tradewind checks PSKReporter at most 6 times an hour, with at least 10 minutes between checks. The same beacon or bulletin text is sent at most twice an hour, and the position beacon is never more often than every 30 minutes.

## Testing offline

```
python3 app.py --demo saved_pskreporter.xml
```
Save a PSKReporter response from `https://retrieve.pskreporter.info/query?frange=144000000-450000000&flowStartSeconds=-3600&rronly=1`.

## Files

| File | What it is |
|---|---|
| `app.py` | Station logic and web server |
| `faceplate.html` | The face plate UI |
| `afsk.py` | AFSK 1200 modem and AX.25 framing |
| `tnc.py` | Sound modem, KISS TCP/serial, PTT drivers, APRS-IS client |
| `vhf_prop_aprs.py` | PSKReporter fetch and opening detection; also runs alone from the command line |
| `satrx.py` | Satellite receivers: built-in SSTV decoder, pass recording, SatDump / gr-satellites / HamTV (H.264) drivers |
| `hfcall.py` | HF Calling: CCIR-493 style selcall, 2G ALE (Golay FEC), ARINC SELCAL decode, scanning, link quality |
| `iss.py` | Satellite Watch: SGP4 orbits, N2YO / AMSAT / NASA / CelesTrak data, passes from your grid square, beacon schedule |

Settings are stored in `~/.tradewind/config.json`.

Transmitting requires an amateur licence. Use your own callsign.

## Credits & licence

Tradewind was created by **Brandon St Rose (8P5DG)** and **Kammie Holder (8P5AB)**, Barbados.

It's released under the [MIT License](LICENSE). You're free to use, share and modify it, including
in your own projects, as long as you keep the copyright notice and licence text. Spot data comes from
[PSKReporter](https://pskreporter.info). Transmitting requires an amateur licence; use your own callsign.

## v3.14
- **Tradewind Robust FM** modem: Robust through an FM radio (FM-D) on a chosen simplex frequency; APRS and satellite channels refused.
- CAT tuning sets the right mode per modem (FM data: 1200 baud, Robust FM; USB data: 300 baud, Robust, Robust DX) and the note under *Tune the radio* says which.
- Radio set-up: **RESCAN DEVICES** button (no restart needed after plugging in the radio), found COM ports listed with a click-to-use link, and the IC-9100 / Icom 'USB Audio CODEC' and CP210x CAT port picked automatically when the fields are blank.
- Clearer error when the CI-V / CAT port is missing; APRS-IS drops (WinError 10054) now read "server dropped the connection - reconnecting in 30 s".
- Fix: the digipeater never repeats while the main modem is Robust DX.
