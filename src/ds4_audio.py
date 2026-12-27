"""Reproduce audio en el parlante (o auriculares) de un DS4 conectado por Bluetooth.

Fuentes:
  python ds4_audio.py --file cancion.mp3       cualquier archivo que lea ffmpeg
  python ds4_audio.py --loopback               todo lo que suena en el PC (salida predeterminada)
  python ds4_audio.py --demo                   melodía de prueba generada
Opciones: --headset  --vol 0-79  --seconds N  --gain X
Ctrl+C para detener.
"""
import argparse
import collections
import ctypes
import glob
import os
import shutil
import subprocess
import sys
import threading
import time
from ctypes import wintypes

from probe_ds4 import FILE_SHARE_RW, GENERIC_READ, GENERIC_WRITE, INVALID, OPEN_EXISTING, find_ds4_path, k32
from sbc_repack import iter_mono_frames, mono_to_dual
from sbc_tone import build_frame
from tone_test import control_block, with_crc

RATE = 32000
FRAME_SAMPLES = 128          # 16 bloques x 8 subbandas
# Reportes de audio: id -> (tramas SBC por reporte, tamaño total). 0x14: 2 tramas/8 ms; 0x17: 4 tramas/16 ms.
REPORTS = {0x12: (1, 142), 0x13: (2, 206), 0x14: (2, 270), 0x17: (4, 462)}
FRAMES_PER_REPORT = 4        # se ajusta en main() según --report
PERIOD = FRAMES_PER_REPORT * FRAME_SAMPLES / RATE
MAX_QUEUE = 25               # ~100 ms: por encima se descartan tramas viejas
winmm = ctypes.WinDLL("winmm")


def find_ffmpeg():
    if getattr(sys, "frozen", False):          # versión instalable: ffmpeg.exe viaja junto al programa
        for base in (os.path.dirname(sys.executable), getattr(sys, "_MEIPASS", "")):
            cand = os.path.join(base, "ffmpeg.exe")
            if os.path.exists(cand):
                return cand
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    pattern = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\*\bin\ffmpeg.exe")
    hits = glob.glob(pattern)
    if not hits:
        sys.exit("No encontré ffmpeg (winget install Gyan.FFmpeg).")
    return hits[0]


def start_encoder(args):
    out = ["-ac", "1", "-ar", str(RATE), "-c:a", "sbc", "-b:a", str((8 + 2 * args.bitpool) * 2000), "-flush_packets", "1", "-f", "sbc", "pipe:1"]
    base = [find_ffmpeg(), "-hide_banner", "-loglevel", "error"]
    gain = ["-af", f"volume={args.gain}"]
    if args.loopback:
        cmd = base + ["-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "pipe:0"] + out   # ganancia: en Python
    elif args.demo:
        notes = "+".join(f"sin(2*PI*{f}*t)*between(t,{i * 0.4:.2f},{i * 0.4 + 0.35:.2f})"
                         for i, f in enumerate([262, 294, 330, 349, 392, 440, 494, 523]))
        cmd = base + ["-f", "lavfi", "-i", f"aevalsrc='0.5*({notes})':s={RATE}:d=3.4"] + gain + out
    else:
        cmd = base + ["-i", args.file] + gain + out
    stdin = subprocess.PIPE if args.loopback else subprocess.DEVNULL
    return subprocess.Popen(cmd, stdin=stdin, stdout=subprocess.PIPE, bufsize=0,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))   # sin ventana negra


SOUND_THRESHOLD = 0.002     # pico (~-54 dBFS) por encima del cual "está sonando algo"
MIC_SPEECH_THRESHOLD = 0.1  # pico del micrófono (~-20 dBFS) que cuenta como voz


def loopback_capture(proc, stop, device=None, gain=None, activity=None):
    """Captura en vivo. Sin `device`: lo que suena en la salida predeterminada (loopback).
    Con `device`: una entrada cuyo nombre contenga ese texto (p. ej. 'CABLE Output' de VB-Cable)."""
    import numpy as np
    import soundcard as sc
    if device:
        matches = [m for m in sc.all_microphones() if device.lower() in m.name.lower()]
        if "cable output" in device.lower():
            # El cable de VB-Audio por su driver: el nombre puede estar cambiado (o ser el de Hi-Fi Cable).
            import audio_default
            cable = audio_default.find_cable_capture()
            matches = [m for m in sc.all_microphones() if cable and m.id == cable[0]] or matches
        if not matches:
            print(f"No encontré la entrada '{device}'. Entradas disponibles:")
            for m in sc.all_microphones():
                print("  -", m.name)
            stop.set()
            return
        mic = matches[0]
        print(f"Capturando de: {mic.name}")
    else:
        speaker = sc.default_speaker()
        print(f"Capturando lo que suena en: {speaker.name}")
        mic = sc.get_microphone(id=str(speaker.name), include_loopback=True)
    with mic.recorder(samplerate=RATE, channels=2, blocksize=256) as rec:
        while not stop.is_set():
            data = rec.record(numframes=256)
            mono = np.clip(data.mean(axis=1) * (gain[0] if gain else 1.0), -1, 1)
            if activity is not None and np.abs(mono).max() > SOUND_THRESHOLD:
                activity[0] = time.monotonic()
            try:
                proc.stdin.write((mono * 32767).astype("<i2").tobytes())
            except (BrokenPipeError, OSError) as exc:
                print(f"{time.strftime('%H:%M:%S')} la captura no pudo pasarle audio a ffmpeg: {exc!r}")
                break


def encoder_reader(proc, queue, lock, stop, live, mono=False):
    """Lee tramas de ffmpeg. Con un archivo, espera si la cola está llena: el pipe frena a ffmpeg."""
    buf = b""
    while not stop.is_set():
        chunk = proc.stdout.read(4096)
        if not chunk:
            print(f"{time.strftime('%H:%M:%S')} ffmpeg dejó de entregar audio (código {proc.poll()})")
            break
        buf += chunk
        used = 0
        for fr in iter_mono_frames(buf):
            dual, n = (fr, len(fr)) if mono else mono_to_dual(fr)
            used += n
            while not live and len(queue) >= MAX_QUEUE and not stop.is_set():
                time.sleep(PERIOD / 2)
            with lock:
                queue.append(dual)
        buf = buf[used:]
    stop.set()


HEADPHONES_BIT = 0x20     # byte 32 del reporte 0x11 por Bluetooth: bit 5 = audífonos enchufados
EXIT_JACK_CHANGED = 3     # código de salida: reiniciar ya (cambió el jack o una opción que cambia el formato)
EXIT_POWERED_OFF = 4      # código de salida: se apagó el control por inactividad
VOLUME_RAMP_S = 0.012     # subida de volumen: un paso (de 79) cada 12 ms -> de 0 al máximo en ~1 s
RESTART_KEYS = ("modo", "perfil_parlante", "perfil_audifonos", "entrada",
                "multi_activo", "multi_modo", "control_audio", "calidad_multi", "mic_windows", "mic_hifi")   # requieren reiniciar el envío


def open_ds4(path):
    h = k32.CreateFileW(path, GENERIC_READ | GENERIC_WRITE, FILE_SHARE_RW, None, OPEN_EXISTING, 0, None)
    if h == INVALID:
        sys.exit(f"No se pudo abrir el DS4, error {ctypes.get_last_error()}")
    return h


def enable_full_mode(h):
    """Leer el feature 0x02 (calibración) hace que el DS4 pase a reportes completos 0x11, como con la PS4."""
    from probe_ds4 import hid
    feat = ctypes.create_string_buffer(64)
    feat[0] = 0x02
    hid.HidD_GetFeature(h, feat, len(feat))


def read_status(h, tries=200):
    """Byte de estado (batería, cable, audífonos, micrófono) del primer reporte con estado; None si no llega.
    Con el micrófono armado el estado viene en 0x13-0x15, no en 0x11."""
    from ds4_mic import status_byte
    buf = ctypes.create_string_buffer(547)
    n = wintypes.DWORD()
    for _ in range(tries):
        if not k32.ReadFile(h, buf, len(buf), ctypes.byref(n), None):
            return None
        st = status_byte(buf.raw[:n.value])
        if st is not None:
            return st
    return None


def windows_mic_target(cfg):
    """Micrófono del control en Windows (ds4_routing): (id de la salida donde reproducir su voz, loopback) o
    (None, False) en el modo normal. loopback: el sonido del PC se toma de la salida real (modo "mic"); con
    Hi-Fi Cable (modo "hifi") se sigue tomando de VB-Cable. Nunca con la salida de Windows en el cable de la voz:
    el sonido del PC se oiría en el micrófono."""
    import ds4_routing
    import audio_default as ad
    if ds4_routing.hifi_wanted(cfg):
        hifi = ad.find_hifi_output()
        if not hifi:
            print("Micrófono con Hi-Fi Cable: no está instalado; sin micrófono en Windows")
            return None, False
        cur_id, cur_name = ad.current_output()
        if ad.is_hifi(cur_name, cur_id):
            print("Micrófono con Hi-Fi Cable: la salida de Windows es Hi-Fi Cable; sin micrófono en Windows")
            return None, False
        print(f"Micrófono en Windows: voz del control a {hifi[1]} (Hi-Fi Cable)")
        return hifi[0], False
    if not ds4_routing.wanted(cfg):
        return None, False
    cable = ad.find_cable_output()
    if not cable:
        print("Micrófono en Windows: no encontré VB-Cable; modo normal")
        return None, False
    cur_id, cur_name = ad.current_output()
    if ad.is_cable(cur_name, cur_id):
        print("Micrófono en Windows: la salida de Windows todavía es el cable; modo normal")
        return None, False
    print(f"Micrófono en Windows: sonido del PC desde {cur_name} (loopback), voz del control a {cable[1]}")
    return cable[0], True


def watch_activity(path, activity, stop):
    """Marca actividad cuando se tocan botones, gatillos o sticks (no el giroscopio: el control quieto
    sobre la mesa también lo mueve un poco)."""
    from ds4_mic import IN_SIZES
    h = open_ds4(path)
    buf = ctypes.create_string_buffer(547)
    n = wintypes.DWORD()
    prev = None
    try:
        while not stop.is_set():
            if not k32.ReadFile(h, buf, len(buf), ctypes.byref(n), None):
                break
            raw = buf.raw
            if raw[0] not in IN_SIZES or not raw[1] & 0x80:
                continue
            # Bytes 3-6 sticks, 7-8 botones (+ cruceta), 9 bits 0-1 PS/panel, 10-11 gatillos.
            sticks = raw[3:7]
            buttons = (raw[7], raw[8], raw[9] & 0x03)
            triggers = raw[10:12]
            moved = any(abs(s - 128) > 40 for s in sticks) or any(t > 30 for t in triggers)
            if moved or (prev is not None and buttons != prev):
                activity[0] = time.monotonic()
            prev = buttons
    finally:
        k32.CloseHandle(h)


class Mirror:
    """Segundo control con el mismo audio (opción experimental "audio en los 2"). Escribe en su propio hilo:
    si ese control se atrasa o se desconecta, el del audio principal no se entera."""

    def __init__(self, path):
        self.path = path
        self.h = open_ds4(path)
        enable_full_mode(self.h)
        self.queue = collections.deque(maxlen=12)       # audio: si se atrasa, se pierde lo más viejo
        self.control = None             # bloque de control pendiente: nunca se descarta, va antes que el audio
        self.ready = threading.Event()
        self.dead = False
        self.dropped = self.sent = self.controls = 0
        threading.Thread(target=self._run, daemon=True).start()

    def put(self, data, control=False):
        if self.dead:
            return
        if control:
            self.control = data
        else:
            if len(self.queue) == self.queue.maxlen:
                self.dropped += 1
            self.queue.append(data)
        self.ready.set()

    def _run(self):
        written = wintypes.DWORD()
        while not self.dead:
            self.ready.wait(0.5)
            self.ready.clear()
            while (self.queue or self.control) and not self.dead:
                if self.control is not None:
                    data, self.control = self.control, None
                    self.controls += 1
                else:
                    data = self.queue.popleft()
                    self.sent += 1
                if not k32.WriteFile(self.h, data, len(data), ctypes.byref(written), None):
                    print(f"{time.strftime('%H:%M:%S')} Segundo control: no responde (¿se apagó?)")
                    self.close()

    def close(self):
        if not self.dead:
            self.dead = True
            print(f"Segundo control: {self.sent} reportes de audio, {self.dropped} descartados, "
                  f"{self.controls} bloques de control")
            k32.CloseHandle(self.h)


class MicToWindows:
    """Reproduce la voz del control en la entrada del cable («CABLE Input»), que Windows muestra como
    «Micrófono DS4 Wireless». Sin voz (o silenciado) reproduce silencio: el micrófono nunca se corta."""

    CHUNK = 320                  # 20 ms a 16 kHz
    PREBUFFER = 960              # 60 ms juntados antes de sonar: la voz llega a ráfagas por Bluetooth
    MAX_BUFFER = 3200            # 200 ms: si se acumula más, se descarta lo viejo (que no crezca el retraso)

    def __init__(self, device_id):
        import numpy as np
        self.np = np
        self.device_id = device_id
        self.buf = np.zeros(0, np.float32)
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.underruns = 0           # veces que se quedó sin voz en medio (para el registro y las pruebas)
        threading.Thread(target=self._run, daemon=True).start()

    def feed(self, pcm):
        with self.lock:
            self.buf = self.np.concatenate([self.buf, pcm])[-self.MAX_BUFFER:]

    def _run(self):
        import soundcard as sc
        from ds4_mic import MIC_RATE
        try:
            spk = sc.get_speaker(self.device_id)
            silence = self.np.zeros(self.CHUNK, self.np.float32)
            waiting = True               # juntando voz: mientras tanto, silencio (nunca la voz a pedazos)
            with spk.player(samplerate=MIC_RATE, channels=1, blocksize=self.CHUNK) as player:
                print(f"{time.strftime('%H:%M:%S')} Micrófono del control -> {spk.name}")
                while not self.stop.is_set():
                    with self.lock:
                        have = len(self.buf)
                        if waiting and have >= self.PREBUFFER:
                            waiting = False
                        elif not waiting and have < self.CHUNK:
                            waiting = True   # se acabó (silenciado, o una pausa del Bluetooth): volver a juntar
                            self.underruns += 1
                        if waiting:
                            out = silence
                        else:
                            out, self.buf = self.buf[:self.CHUNK], self.buf[self.CHUNK:]
                    player.play(out)
        except Exception as exc:  # noqa: BLE001 - sin esto el envío al control sigue igual
            print(f"{time.strftime('%H:%M:%S')} No se pudo usar el micrófono en Windows: {exc!r}")

    def close(self):
        self.stop.set()


class MicLink:
    """Arma el micrófono mientras la ventana de configuración lo pida (y le manda las tramas por UDP), o
    siempre si va a Windows (modo micrófono en Windows: `windows_out` = id de «CABLE Input»)."""

    def __init__(self, path, activity=None, windows_out=None):
        import socket
        self.path = path
        self.activity = activity
        self.windows_out = windows_out
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.port = None
        self.stop = None
        self.dec = None
        self.player = None
        self.muted = False

    def _on_pcm(self, x):
        import numpy as np
        if self.activity is not None and len(x) and np.abs(x).max() > MIC_SPEECH_THRESHOLD:
            self.activity[0] = time.monotonic()
        if self.player:
            self.player.feed(x)

    def _on_frame(self, fr):
        if self.muted:                 # silenciado: no se entrega nada (la ganancia ya está en 0)
            return
        self._send(b"F" + fr)
        if self.dec:
            self.dec.feed(fr)

    def _send(self, data):
        port = self.port
        if port:
            try:
                self.sock.sendto(data, ("127.0.0.1", port))
            except OSError:
                pass

    def start(self, port=None):
        from ds4_mic import MicDecoder, read_mic
        self.port = port
        self.stop = threading.Event()
        if self.windows_out:
            self.player = MicToWindows(self.windows_out)
        if self.activity is not None or self.player:
            self.dec = MicDecoder(self._on_pcm)     # para Windows y para saber si se habla (apagado automático)
        threading.Thread(target=read_mic, daemon=True, args=(
            self.path, self.stop, self._on_frame, lambda st: self._send(b"S" + bytes([st])))).start()

    def end(self):
        if self.stop:
            self.stop.set()
        if self.dec:
            self.dec.close()
        if self.player:
            self.player.close()
        self.stop = self.port = self.dec = self.player = None

    @property
    def on(self):
        return self.stop is not None


def watch_jack(path, initial, changed, stop):
    """Hilo con su propio handle (un handle síncrono no permite leer y escribir a la vez)."""
    h = open_ds4(path)
    try:
        while not stop.is_set():
            status = read_status(h, tries=50)
            if status is None:
                break
            if bool(status & HEADPHONES_BIT) != initial:
                changed.set()
                break
            time.sleep(0.25)
    finally:
        k32.CloseHandle(h)


def main():
    ap = argparse.ArgumentParser()
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--file")
    src.add_argument("--loopback", action="store_true")
    src.add_argument("--demo", action="store_true")
    src.add_argument("--cable", nargs="?", const="CABLE Output", metavar="ENTRADA",
                     help="capturar de un cable de audio virtual (por defecto 'CABLE Output' de VB-Cable)")
    ap.add_argument("--headset", action="store_true")
    ap.add_argument("--auto", action="store_true",
                    help="elegir solo: parlante (mono, bitpool 12) o audífonos (dual, bitpool 25, 0x14) según el jack")
    ap.add_argument("--vol", type=int, default=0x40, help="volumen del parlante (0-79)")
    ap.add_argument("--hp-vol", type=int, default=0x43, help="volumen de los audífonos (0-79)")
    ap.add_argument("--gain", type=float, default=0.7, help="ganancia antes de codificar (menos = menos saturación)")
    ap.add_argument("--seconds", type=float, default=0, help="0 = hasta que termine o Ctrl+C")
    ap.add_argument("--buffer", type=float, default=48, help="colchón en ms para --loopback (más = menos cortes, más retraso)")
    ap.add_argument("--poll", type=int, default=15, choices=range(0, 16), metavar="0-15",
                    help="ms entre reportes de entrada del control (8 = ~145/s; menos tráfico = menos cortes)")
    ap.add_argument("--lead-ms", type=float, default=48,
                    help="audio enviado por adelantado al inicio, en ms (reserva en el búfer del control)")
    ap.add_argument("--rgb", default=None, help="color de la barra de luz (hex); por defecto violeta tenue = audífonos, verde tenue = parlante")
    ap.add_argument("--speed-ppm", type=float, default=0,
                    help="ajuste del ritmo de envío en ppm (positivo = más lento) para igualar el reloj del DS4")
    ap.add_argument("--counter-step", type=int, default=None,
                    help="cuánto sube el contador por reporte (por defecto = tramas por reporte)")
    ap.add_argument("--ps4", action="store_true",
                    help="imitar a la PS4: intercalar un reporte 0x15 (control + audio) cada tres")
    ap.add_argument("--bitpool", type=int, default=12, help="calidad SBC (25 = como la PS4; 12 = sin cortes medidos en 0x12; 18 = más calidad)")
    ap.add_argument("--dual", dest="mono", action="store_false",
                    help="enviar SBC de canal dual como la PS4 (por defecto mono: mitad de datos, menos cortes)")
    ap.add_argument("--frames", type=int, default=0, help="tramas SBC por reporte (0 = todas las que quepan)")
    ap.add_argument("--ctrl25", type=lambda v: int(v, 0), default=None,
                    help="valor del byte 25 del reporte de control (experimental, p. ej. 0x05)")
    ap.add_argument("--report", choices=["12", "13", "14", "17"], default="12", help="0x14: paquetes chicos cada 8 ms; 0x17: grandes cada 16 ms")
    args = ap.parse_args()
    if args.cable:
        args.loopback = True     # misma tubería en vivo, pero leyendo del cable virtual

    import ds4_config
    import ds4_multi
    found = ds4_multi.controllers()
    order = ds4_multi.ordered(ds4_config.load() if args.auto else {}, found)
    if not order:
        sys.exit("No encontré el DS4.")
    paths = [order[0][0]]                  # el control del audio (con 2 controles, el elegido)
    # Señal para la ventana: mientras exista, el micrófono se pide por aquí y no abriendo el control aparte.
    stream_mutex = k32.CreateMutexW(None, False, ds4_config.STREAM_MUTEX)  # noqa: F841 - vive hasta salir
    h = open_ds4(paths[0])
    enable_full_mode(h)
    headphones = False
    watch_jack_changes = False
    mic_out = None                         # id de «CABLE Input» si la voz del control va a Windows
    if args.auto:
        # Todo sale de la configuración que guarda la ventana (ds4_settings.py).
        cfg = ds4_config.load()
        both = ds4_multi.mirror_mode(cfg)      # audio en los audífonos de los 2: siempre formato de audífonos
        if both:
            headphones = True
            print("Audio en los audífonos de los 2 controles (solo audio, sin micrófono)")
        elif cfg["modo"] == "auto":
            status = read_status(h)
            headphones = bool(status is not None and status & HEADPHONES_BIT)
            watch_jack_changes = True
        else:
            headphones = cfg["modo"] == "audifonos"
        presets = ds4_config.HEADPHONE_PRESETS if headphones else ds4_config.SPEAKER_PRESETS
        chosen = cfg["perfil_audifonos" if headphones else "perfil_parlante"]
        n_controllers = len(ds4_multi.controllers()) if cfg["calidad_multi"] != "igual" else 0
        lighter = ds4_config.preset_for(chosen, cfg["calidad_multi"], n_controllers)
        if lighter != chosen:
            print(f"{n_controllers} controles conectados: calidad más liviana ({lighter} en vez de {chosen})")
        preset = presets.get(lighter) or next(iter(presets.values()))
        args.headset = headphones
        args.mono, args.bitpool, args.report = preset["mono"], preset["bitpool"], preset["report"]
        args.vol, args.hp_vol = ds4_config.speaker_volume(cfg), ds4_config.headphone_volume(cfg)   # 0 = silenciado
        if both:
            args.vol = 0             # solo audífonos: sin esto el segundo control también suena por su parlante
        args.gain = float(cfg["ganancia"])
        if args.loopback and cfg["entrada"]:
            args.cable = cfg["entrada"]
        if args.loopback:
            mic_out, loopback = windows_mic_target(cfg)
            if loopback:
                args.cable = None            # el sonido del PC: loopback de la salida real (silenciada)
        args.rgb = bytes(ds4_config.light_rgb(cfg["color_audifonos" if headphones else "color_parlante"],
                                              cfg["brillo"])).hex()
        print(f"Modo {cfg['modo']}: {'audífonos' if headphones else 'parlante'} ({preset['nombre']})")
        live_cfg, live_mtime = cfg, ds4_config.mtime()
    if args.rgb is None:
        # Luz tenue que indica la salida: violeta = audífonos, verde = parlante.
        args.rgb = "300040" if args.headset else "003000"

    global FRAMES_PER_REPORT, PERIOD
    report_id = int(args.report, 16)
    _, report_size = REPORTS[report_id]
    silence = build_frame(0, bitpool=args.bitpool, channels=1 if args.mono else 2)
    # 6 bytes de cabecera + tramas + 4 de CRC.
    FRAMES_PER_REPORT = args.frames or (report_size - 10) // len(silence)
    needed = 6 + FRAMES_PER_REPORT * len(silence) + 4
    if FRAMES_PER_REPORT < 1 or needed > report_size:
        sys.exit(f"Con bitpool {args.bitpool} no caben {FRAMES_PER_REPORT} tramas en el reporte 0x{report_id:02X} "
                 f"({needed} > {report_size} bytes).")
    PERIOD = FRAMES_PER_REPORT * FRAME_SAMPLES / RATE * (1 + args.speed_ppm / 1e6)
    lead_reports = round(args.lead_ms / 1000 / PERIOD)
    print(f"Formato: {'mono' if args.mono else 'dual'}, bitpool {args.bitpool}, reporte 0x{report_id:02X} con "
          f"{FRAMES_PER_REPORT} tramas cada {PERIOD * 1000:.0f} ms, reserva {lead_reports * PERIOD * 1000:.0f} ms")

    mirror = [None]                       # segundo control con el mismo audio (experimental)
    ctl2 = {"rgb": b"\x20\x00\x00", "strong": 0, "weak": 0}

    def send(report):
        written = wintypes.DWORD()
        data = with_crc(report)
        m = mirror[0]
        if m and not m.dead:
            r2 = bytearray(report)
            r2[2] = 0xA0                                   # sin micrófono: ese va solo al control principal
            if r2[0] == 0x11 and len(r2) == len(ctrl):    # bloque de control: su luz y su vibración
                r2[23] = 0
                r2[8:11] = ctl2["rgb"]
                r2[7], r2[6] = ctl2["strong"], ctl2["weak"]
            m.put(with_crc(r2), control=r2[0] == 0x11)
        return k32.WriteFile(h, data, len(data), ctypes.byref(written), None)

    ctrl = control_block(args.vol, tuple(bytes.fromhex(args.rgb)))   # color = audio activo
    next_mirror_check = 0.0
    if args.ctrl25 is not None:
        ctrl[25] = args.ctrl25         # byte de configuración de audio (0x85 en capturas de la PS4 con parlante)
    # Volumen de audífonos (21/22, izquierdo/derecho) y parlante (24): arranca en 0 y sube de a poco hasta
    # el elegido (ver VOLUME_RAMP_S en el bucle).
    vol_target = [max(0, min(79, args.hp_vol)), max(0, min(79, args.vol))]
    ctrl[21] = ctrl[22] = ctrl[24] = 0
    ctrl[1] = 0xC0 | args.poll        # bits bajos: intervalo de reportes de entrada en ms (0 = máximo, ~665/s)
    ctrl[3] |= 0x04                   # también manda el parpadeo de la luz (11 y 12; 0 y 0 = fija)

    def set_flash(cfg, low=False):
        on_off = (0, 0) if low else ds4_config.LIGHT_FLASH.get(cfg.get("luz_patron"), (0, 0))
        ctrl[11], ctrl[12] = on_off
    if args.auto:
        set_flash(live_cfg)
    send(ctrl)

    gain_ref = [args.gain]          # se puede cambiar en vivo desde la configuración
    proc = start_encoder(args)
    queue, lock, stop = collections.deque(), threading.Lock(), threading.Event()
    threading.Thread(target=encoder_reader, args=(proc, queue, lock, stop, args.loopback, args.mono), daemon=True).start()
    # Apagado automático: última vez que sonó algo, se habló o se tocó el control.
    activity = [time.monotonic()]
    idle = {"on": False, "min": 10}
    if args.auto:
        idle = {"on": bool(cfg["apagado_auto"]), "min": float(cfg["apagado_min"])}
        threading.Thread(target=watch_activity, args=(paths[0], activity, stop), daemon=True).start()
    if args.loopback:
        threading.Thread(target=loopback_capture, args=(proc, stop, args.cable, gain_ref, activity),
                         daemon=True).start()
    powered_off = False

    jack_changed = threading.Event()
    if watch_jack_changes:
        threading.Thread(target=watch_jack, args=(paths[0], headphones, jack_changed, stop), daemon=True).start()

    route = 0x24 if args.headset else 0x02
    counter = sent = underruns = dropped = 0
    buffering = True
    write_times, send_marks = [], []
    next_cfg_check = 0.0
    mic = MicLink(paths[0], activity, mic_out)
    next_mic_check = next_keepalive = next_light_frame = 0.0
    # Órdenes de la ventana (vibración): UDP local, sin bloquear el bucle.
    import socket
    cmd_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    cmd_sock.bind(("127.0.0.1", 0))
    cmd_sock.setblocking(False)
    output_kind = "audifonos" if headphones else "parlante"
    ds4_config.write_stream_info(cmd_sock.getsockname()[1], output_kind)
    rumble2_until = 0.0
    rumble_until = 0.0
    # Volumen: las subidas van de a un paso (gradual, sin saltos bruscos al oído); las bajadas, de inmediato.
    next_vol_step = 0.0
    prebuffer = max(FRAMES_PER_REPORT, round(args.buffer / 1000 * RATE / FRAME_SAMPLES))
    winmm.timeBeginPeriod(1)
    low_batt, next_batt_check = False, 0.0       # batería baja: luz roja

    def light(cfg):
        if low_batt:
            return bytes(ds4_config.light_rgb(ds4_config.LOW_BATTERY_COLOR, max(cfg["brillo"], 60)))
        return bytes(ds4_config.light_rgb(cfg["color_audifonos" if headphones else "color_parlante"], cfg["brillo"]))

    def light2(cfg):
        if ds4_config.battery_low(ds4_config.battery(2)):
            return bytes(ds4_config.light_rgb(ds4_config.LOW_BATTERY_COLOR, max(cfg["brillo"], 60)))
        return bytes(ds4_config.light_rgb(cfg.get("color_control2") or "ff2020", cfg["brillo"]))

    t0 = time.perf_counter()
    t_next = t0 - lead_reports * PERIOD   # los primeros reportes salen sin esperar (reserva)
    print("Reproduciendo en el DS4... (Ctrl+C para detener)")
    try:
        while True:
            if args.seconds and time.perf_counter() - t0 >= args.seconds:
                break
            if jack_changed.is_set():
                print("Cambio en el jack de audífonos: reiniciando con el otro formato")
                break
            if args.auto and time.perf_counter() >= next_cfg_check:
                next_cfg_check = time.perf_counter() + 0.1
                m = ds4_config.mtime()
                if m != live_mtime:
                    live_mtime, new = m, ds4_config.load()
                    if any(new[k] != live_cfg[k] for k in RESTART_KEYS):
                        print("Cambió el formato en la configuración: reiniciando")
                        jack_changed.set()
                        break
                    # Cambios en vivo: volumen, luz y ganancia, sin cortar el audio.
                    ctrl[8:11] = light(new)
                    set_flash(new, low_batt)
                    vol_target = [ds4_config.headphone_volume(new),
                                  0 if ds4_multi.mirror_mode(new) else ds4_config.speaker_volume(new)]
                    ctrl[21] = ctrl[22] = min(ctrl[21], vol_target[0])
                    ctrl[24] = min(ctrl[24], vol_target[1])
                    mic.muted = bool(new["silenciar_mic"])
                    send(ctrl)
                    gain_ref[0] = float(new["ganancia"])
                    if mic.on:
                        ctrl[23] = ds4_config.mic_gain(new)
                        send(ctrl)
                    if (bool(new["apagado_auto"]), float(new["apagado_min"])) != (idle["on"], idle["min"]):
                        activity[0] = time.monotonic()      # el plazo cuenta desde el cambio
                    idle = {"on": bool(new["apagado_auto"]), "min": float(new["apagado_min"])}
                    live_cfg = new
            if args.auto and time.perf_counter() >= next_mirror_check:
                # Segundo control con el mismo audio: conectarlo (o reconectarlo) cuando aparezca.
                next_mirror_check = time.perf_counter() + 3.0
                want = ds4_multi.mirror_path(live_cfg)
                cur = mirror[0]
                if cur and (cur.dead or cur.path != want):
                    cur.close()
                    mirror[0] = None
                if want and not mirror[0]:
                    try:
                        mirror[0] = Mirror(want)
                        print(f"{time.strftime('%H:%M:%S')} Segundo control: también con audio")
                    except SystemExit:
                        pass
                if mirror[0]:
                    ctl2["rgb"] = light2(live_cfg)
                    send(ctrl)       # cada 3 s: luz y volúmenes (parlante en 0) aunque otro programa los cambie
                if live_cfg["calidad_multi"] != "igual" and n_controllers is not None:
                    # Se conectó o desconectó un control: volver a elegir la calidad.
                    now_n = len(ds4_multi.controllers())
                    if (now_n >= 2) != (n_controllers >= 2):
                        print(f"Ahora hay {now_n} controles conectados: reiniciando con otra calidad")
                        jack_changed.set()
                        break
                if (cur is None) != (mirror[0] is None):
                    ds4_config.write_stream_info(cmd_sock.getsockname()[1], output_kind,
                                                 mirror[0].path if mirror[0] else None)
            if args.auto and time.perf_counter() >= next_batt_check:
                next_batt_check = time.perf_counter() + 0.5
                b = ds4_config.battery()
                low = low_batt
                if not b or b["cargando"] or b["pct"] >= ds4_config.LOW_BATTERY_RESET_PCT:
                    low = False
                elif b["pct"] <= ds4_config.LOW_BATTERY_PCT:
                    low = True
                if low != low_batt:
                    low_batt = low
                    print("Batería baja: luz roja" if low else "Batería bien: luz normal")
                    ctrl[8:11] = light(live_cfg)
                    set_flash(live_cfg, low_batt)
                    send(ctrl)
            if idle["on"] and time.monotonic() - activity[0] > idle["min"] * 60:
                print(f"Sin uso durante {idle['min']:g} min: apagando el control")
                from ds4_power import power_off
                if power_off(paths[0]):
                    powered_off = True
                    break
                print("No se pudo apagar el control; se vuelve a intentar en un minuto")
                activity[0] = time.monotonic() - idle["min"] * 60 + 60
            now = time.perf_counter()
            if now >= next_mic_check:
                next_mic_check = now + 0.2
                port = ds4_config.mic_request_port()
                if (port or mic_out) and not mic.on and not (args.auto and ds4_multi.mirror_mode(live_cfg)):
                    print(f"Micrófono armado ({'prueba de la ventana, puerto ' + str(port) if port else 'para Windows'})")
                    ctrl[2] = 0xA1
                    mic_cfg = ds4_config.load()
                    ctrl[23] = ds4_config.mic_gain(mic_cfg)
                    mic.muted = bool(mic_cfg["silenciar_mic"])
                    send(ctrl)
                    mic.start(port)
                    next_keepalive = now + 0.5
                elif mic.on and port != mic.port:
                    if port or mic_out:
                        mic.port = port              # con el modo Windows, sigue armado sin la prueba
                    else:
                        print("Micrófono desarmado")
                        mic.end()
                        ctrl[2], ctrl[23] = 0xA0, 0x00
                        send(ctrl)
            while True:                              # vibración pedida por la ventana
                try:
                    pkt = cmd_sock.recv(64)
                except OSError:                      # nada pendiente
                    break
                if len(pkt) == 6 and pkt[:1] == b"R" and pkt[5] == 2:      # segundo control
                    ctl2["strong"], ctl2["weak"] = pkt[1], pkt[2]
                    rumble2_until = now + int.from_bytes(pkt[3:5], "little") / 1000
                    send(ctrl)
                elif len(pkt) == 5 and pkt[:1] == b"R":
                    ctrl[7], ctrl[6] = pkt[1], pkt[2]     # 7 = motor fuerte (izq.), 6 = suave (der.)
                    rumble_until = now + int.from_bytes(pkt[3:5], "little") / 1000
                    send(ctrl)
            if now >= next_vol_step and (ctrl[21] < vol_target[0] or ctrl[24] < vol_target[1]):
                next_vol_step = now + VOLUME_RAMP_S
                ctrl[21] = ctrl[22] = min(ctrl[21] + 1, vol_target[0]) if ctrl[21] < vol_target[0] else ctrl[21]
                ctrl[24] = min(ctrl[24] + 1, vol_target[1]) if ctrl[24] < vol_target[1] else ctrl[24]
                send(ctrl)
            if rumble_until and now >= rumble_until:
                rumble_until = 0.0
                ctrl[6] = ctrl[7] = 0
                send(ctrl)
            if rumble2_until and now >= rumble2_until:
                rumble2_until = 0.0
                ctl2["strong"] = ctl2["weak"] = 0
                send(ctrl)
            if mic.on and now >= next_keepalive:
                next_keepalive = now + 0.5      # sin esto el control deja de mandar el micrófono
                send(ctrl)
            if (args.auto and not low_batt and now >= next_light_frame
                    and live_cfg.get("luz_patron") in ds4_config.LIGHT_ANIMATED):
                next_light_frame = now + 0.1    # efecto animado: 10 cambios de color por segundo
                ctrl[8:11] = ds4_config.light_frame(live_cfg, light(live_cfg), now)
                send(ctrl)
            if args.loopback:
                # Colchón adaptativo: no empezar a vaciar la cola hasta tener `prebuffer` tramas,
                # y si se queda corta, dar unos ms de gracia antes de rellenar con silencio.
                if buffering and len(queue) >= prebuffer:
                    buffering = False
                if not buffering and len(queue) < FRAMES_PER_REPORT:
                    grace_end = time.perf_counter() + PERIOD / 2
                    while len(queue) < FRAMES_PER_REPORT and time.perf_counter() < grace_end:
                        time.sleep(0.001)
                    if len(queue) < FRAMES_PER_REPORT:
                        underruns += 1
                        buffering = True
            with lock:
                while args.loopback and len(queue) > MAX_QUEUE:
                    queue.popleft()
                    dropped += 1
                take = 0 if (args.loopback and buffering) else min(FRAMES_PER_REPORT, len(queue))
                frames = [queue.popleft() for _ in range(take)]
                finished = stop.is_set() and not queue
            if finished and not frames:
                print(f"{time.strftime('%H:%M:%S')} Salida: la fuente de audio terminó")
                break
            if len(frames) < FRAMES_PER_REPORT:
                if not args.loopback:
                    underruns += 1
                frames += [silence] * (FRAMES_PER_REPORT - len(frames))
            rep = bytearray(report_size)
            rep[0:3] = bytes([report_id, 0x40 | args.poll, ctrl[2]])   # 0xA1 = micrófono armado
            rep[3:5] = (counter & 0xFFFF).to_bytes(2, "little")
            rep[5] = route
            audio = b"".join(frames)
            rep[6:6 + len(audio)] = audio
            if args.ps4 and report_id == 0x14 and sent % 3 == 2:
                # Como la PS4: cada tercer reporte es 0x15 = bloque de control + contador + destino + audio.
                rep = bytearray(334)
                rep[0:78] = ctrl
                rep[0] = 0x15
                rep[78:80] = (counter & 0xFFFF).to_bytes(2, "little")
                rep[80] = route
                rep[81:81 + len(audio)] = audio
            t_w = time.perf_counter()
            ok = send(rep)
            t_done = time.perf_counter()
            write_times.append(t_done - t_w)
            send_marks.append(t_w)
            if not ok:
                print(f"{time.strftime('%H:%M:%S')} Salida: error al escribir al DS4 ({ctypes.get_last_error()}); "
                      "¿se apagó o se desconectó?")
                break
            counter += args.counter_step if args.counter_step is not None else FRAMES_PER_REPORT
            sent += 1
            t_next += PERIOD
            delay = t_next - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            elif delay < -0.2:
                t_next = time.perf_counter()   # nos atrasamos mucho: re-sincronizar
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        ds4_config.clear_stream_info()
        cmd_sock.close()
        if mic.on or ctrl[6] or ctrl[7] or ctl2["strong"] or ctl2["weak"]:
            mic.end()
            ctrl[2], ctrl[23] = 0xA0, 0x00
            ctrl[6] = ctrl[7] = 0
            ctl2["strong"] = ctl2["weak"] = 0
            send(ctrl)
        if mirror[0]:
            time.sleep(0.05)                     # que alcance a salir lo último
            mirror[0].close()
        winmm.timeEndPeriod(1)
        proc.kill()
        k32.CloseHandle(h)
    if len(send_marks) > 2:
        gaps = [b - a for a, b in zip(send_marks, send_marks[1:])]
        late = [g for g in gaps if g > PERIOD * 1.5]
        span = send_marks[-1] - send_marks[0]
        audio = (len(send_marks) - 1) * PERIOD
        print(f"WriteFile: promedio {sum(write_times) / len(write_times) * 1000:.1f} ms, máximo {max(write_times) * 1000:.1f} ms")
        print(f"Intervalo entre envíos: máximo {max(gaps) * 1000:.1f} ms; {len(late)} envíos atrasados (>{PERIOD * 1500:.0f} ms)")
        print(f"Ritmo: {audio:.3f} s de audio enviados en {span:.3f} s reales ({(audio / span - 1) * 100:+.2f} %)")
    print(f"Fin: {sent} reportes ({sent * PERIOD:.1f} s), huecos rellenados={underruns}, tramas descartadas={dropped}")
    if powered_off:
        sys.exit(EXIT_POWERED_OFF)
    if jack_changed.is_set():
        sys.exit(EXIT_JACK_CHANGED)


if __name__ == "__main__":
    main()

