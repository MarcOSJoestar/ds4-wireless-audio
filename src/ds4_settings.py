"""Ventana de configuración de DS4 Wireless Audio (se abre desde el ícono de la bandeja).

Guarda en %LOCALAPPDATA%\\DS4Audio\\config.json; la bandeja detecta el cambio y reinicia el envío.
"""
import ctypes
import math
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import colorchooser, messagebox, ttk

import ds4_config as conf
from ds4_i18n import LANGS, t, windows_language
from ds4_mic import MIC_RATE
from ds4_theme import C

HERE = os.path.dirname(os.path.abspath(__file__))
STARTUP_LNK = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup",
                           "DS4 Wireless Audio.lnk")
CREATE_NO_WINDOW = 0x08000000


def pythonw_exe():
    exe = sys.executable
    if exe.lower().endswith("python.exe"):
        cand = exe[:-len("python.exe")] + "pythonw.exe"
        if os.path.exists(cand):
            return cand
    return exe


def set_startup(enabled):
    if enabled:
        if getattr(sys, "frozen", False):        # versión instalable: el .exe abre la bandeja
            target, arguments = sys.executable, "--inicio"
        else:
            target, arguments = pythonw_exe(), f"\"{os.path.join(HERE, 'ds4_tray.py')}\" --inicio"
        # --inicio: al prender el PC queda solo el ícono, sin abrir la ventana
        work = os.path.dirname(target) if getattr(sys, "frozen", False) else HERE
        # Las rutas van en variables de entorno, no dentro del comando: un apóstrofo u otro carácter raro en
        # una carpeta (p. ej. un usuario «O'Brien») no puede romper ni cambiar el comando.
        ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:DS4_LNK);"
              "$s.TargetPath=$env:DS4_TARGET;$s.Arguments=$env:DS4_ARGS;$s.WorkingDirectory=$env:DS4_WORK;"
              "$s.Description='Audio del DS4 por Bluetooth';$s.Save()")
        env = dict(os.environ, DS4_LNK=STARTUP_LNK, DS4_TARGET=target, DS4_ARGS=arguments, DS4_WORK=work)
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=env, creationflags=CREATE_NO_WINDOW,
                       check=False)
    elif os.path.exists(STARTUP_LNK):
        os.remove(STARTUP_LNK)


def audio_inputs():
    """Nombres de las entradas para «Capturar audio de». El cable de VB-Audio va como «CABLE Output» aunque esté
    renombrado (con el micrófono del control en Windows se llama «Micrófono DS4 Wireless»), y la grabación de
    Hi-Fi Cable no va: lleva la voz del control, no el sonido del PC."""
    try:
        import soundcard as sc
        import audio_default
        from ds4_devname import HIFI_SERVICE, main_cable
        cable = audio_default.find_cable_capture()
        hifi = main_cable(capture=True, service=HIFI_SERVICE)
        names = []
        for m in sc.all_microphones():
            if cable and m.id == cable[0]:
                names.append("CABLE Output")
            elif not (hifi and hifi[0] in m.id.lower()) and "hi-fi cable" not in m.name.lower():
                names.append(m.name)
        return names
    except Exception:  # noqa: BLE001 - la lista es opcional
        return []


def shown_input(name):
    """El cable virtual se muestra con un nombre claro (en la lista se guarda su nombre real)."""
    return t("Audio de Windows (recomendado)") if "cable output" in (name or "").lower() else name


def controller_count():
    try:
        from probe_ds4 import find_ds4_path
        return len(find_ds4_path())
    except Exception:  # noqa: BLE001
        return None


def controller_status(n=-1):
    try:
        if n == -1:
            n = controller_count()
        if n is None:
            raise OSError
        if n > 1:
            return t("{n} controles DS4 conectados por Bluetooth", n=n)
        return t("DS4 conectado por Bluetooth") if n else t("DS4 no conectado")
    except Exception:  # noqa: BLE001
        return t("Estado del DS4 desconocido")


PAD_W, PAD_H = 440, 210
OFF, EDGE = "#d6d6d6", "#9a9a9a"
# Botones sobre la foto ds4.png (píxeles de la imagen original de 1024): forma, centro x, centro y, radio x, radio y.
PHOTO_W, PHOTO_TOP = 330, 28          # ancho de la foto en la ventana; espacio arriba para L2/R2
PHOTO_BUTTONS = {"arriba": ("r", 200, 312, 30, 30), "abajo": ("r", 200, 438, 30, 30),
                 "izquierda": ("r", 137, 375, 30, 30), "derecha": ("r", 263, 375, 30, 30),
                 "triangulo": ("o", 830, 300, 38, 38), "circulo": ("o", 905, 375, 38, 38),
                 "equis": ("o", 830, 450, 38, 38), "cuadrado": ("o", 757, 375, 38, 38),
                 "share": ("r", 310, 272, 18, 18), "options": ("r", 720, 272, 18, 18), "PS": ("o", 515, 520, 22, 22),
                 "panel": ("r", 515, 316, 167, 94), "L1": ("r", 208, 208, 50, 25), "R1": ("r", 818, 208, 50, 25),
                 "L3": ("o", 348, 505, 75, 75), "R3": ("o", 683, 505, 75, 75)}
FACE_COLORS = {"triangulo": "#2bb673", "circulo": "#e5484d", "equis": "#3b82f6", "cuadrado": "#d36ac2"}
REC_MAX_S = 60
HIFI_URL = "https://vb-audio.com/Cable/"     # página oficial de VB-Audio con Hi-Fi Cable (gratis)


def mic_mode_of(cfg):
    """La opción del micrófono en Windows: "mic", "audio" o "hifi"."""
    if not cfg.get("mic_windows"):
        return "audio"
    return "hifi" if cfg.get("mic_hifi") else "mic"
METER_W = 220
METER_MIN_DB = -60


class MicTest:
    """Prueba de micrófono: nivel en vivo, grabar hasta 1 minuto y reproducir.

    Si el envío de audio está corriendo, se le pide el micrófono (archivo de pedido + UDP) para no
    pelear por el control; si no, la ventana arma el micrófono por su cuenta."""

    def __init__(self, root, get_gain_percent):
        self.root = root
        self.get_gain = get_gain_percent
        self.active = False
        self.mode = None            # "app" o "directo"
        self.dec = self.mic = self.sock = None
        self.status = None          # byte de estado del control
        self.last_audio = 0.0
        self.peak = 0.0             # pico desde el último refresco (lo escribe el hilo del decodificador)
        self.recording = False
        self.rec, self.rec_len = [], 0
        self.take = None            # última grabación (numpy float32)
        self.playing = None         # threading.Event para detener la reproducción
        self.play_pos = 0
        self.error = None
        self.muted = False

    # Captura
    def on_pcm(self, x):
        import numpy as np
        if self.muted:
            x = np.zeros_like(x)            # micrófono silenciado: nivel 0 y la grabación queda en silencio
        if len(x):
            self.peak = max(self.peak, float(np.abs(x).max()))
            self.last_audio = time.monotonic()
        if self.recording:
            room = REC_MAX_S * MIC_RATE - self.rec_len
            if room > 0:
                self.rec.append(x[:room])
                self.rec_len += min(len(x), room)

    def on_status(self, st):
        self.status = st

    def start(self):
        if self.active:
            return True
        from ds4_mic import MicDecoder
        self.error = None
        self.status = None
        self.last_audio = 0.0
        import ds4_multi
        if ds4_multi.mirror_mode(conf.load()):
            self.error = t("Con audio en los 2 controles no hay micrófono (pestaña Experimental).")
            return False
        try:
            self.dec = MicDecoder(self.on_pcm)
        except (OSError, SystemExit) as exc:
            self.error = t("No se pudo iniciar el decodificador: {e}", e=exc)
            return False
        if conf.stream_running():
            self._start_app()
        elif not self._start_direct():
            self.dec.close()
            self.dec = None
            return False
        self.active = True
        self._heartbeat()
        return True

    def _start_app(self):
        import socket
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(0.5)
        conf.write_mic_request(self.sock.getsockname()[1])
        self.mode = "app"
        threading.Thread(target=self._recv, args=(self.sock,), daemon=True).start()

    def _start_direct(self):
        from ds4_mic import Ds4Mic
        import ds4_multi
        path = ds4_multi.audio_path()
        if not path:
            self.error = t("El DS4 no está conectado por Bluetooth.")
            return False
        try:
            self.mic = Ds4Mic(path, self.dec.feed, self.on_status,
                              gain=0 if self.muted else conf.mic_gain_byte(self.get_gain()))
            self.mic.start()
        except SystemExit as exc:
            self.error = str(exc)
            return False
        self.mode = "directo"
        return True

    def _recv(self, sock):
        while True:
            try:
                data, _ = sock.recvfrom(2048)
            except socket_timeout():
                continue
            except OSError:
                break
            dec = self.dec
            if data[:1] == b"F" and dec:
                dec.feed(data[1:])
            elif data[:1] == b"S" and len(data) > 1:
                self.status = data[1]

    def _heartbeat(self):
        if not self.active:
            return
        if self.mode == "app":
            if conf.stream_running():
                conf.write_mic_request(self.sock.getsockname()[1])
            else:                       # se cerró el envío: seguir por cuenta propia
                self._stop_source()
                self._start_direct()
        elif self.mode == "directo" and conf.stream_running():
            self._stop_source()         # empezó el envío: pedirle el micrófono a él
            self._start_app()
        self.root.after(1000, self._heartbeat)

    def set_gain(self, percent):
        if self.mic:
            self.mic.set_gain(0 if self.muted else conf.mic_gain_byte(percent))

    def set_muted(self, muted):
        self.muted = bool(muted)
        self.set_gain(self.get_gain())

    def _stop_source(self):
        if self.mode == "app":
            conf.clear_mic_request()
            if self.sock:
                self.sock.close()
                self.sock = None
        elif self.mic:
            self.mic.close()
            self.mic = None
        self.mode = None

    def stop(self):
        self.recording = False
        if not self.active:
            return
        self.active = False
        self._stop_source()
        if self.dec:
            self.dec.close()
            self.dec = None

    def state_text(self):
        if self.error:
            return self.error, C["error"]
        if not self.active:
            return t("Apagado. Pulsa «Probar micrófono» o «Grabar»."), C["muted"]
        if self.status is not None and not self.status & 0x40:
            return t("No hay micrófono: enchufa al control unos audífonos con micrófono."), C["error"]
        if self.muted:
            return t("Micrófono silenciado: pulsa «Activar micrófono» arriba para escucharlo."), C["warn"]
        if time.monotonic() - self.last_audio > 1.5:
            return t("Esperando el audio del control…"), C["muted"]
        via = t("a través de la app") if self.mode == "app" else t("directo del control")
        return t("Escuchando el micrófono ({via}). Habla para ver la barra.", via=via), C["ok"]

    # Grabación
    def start_recording(self):
        self.stop_playback()
        if not self.start():
            return False
        self.rec, self.rec_len = [], 0
        self.recording = True
        return True

    def stop_recording(self):
        import numpy as np
        self.recording = False
        if self.rec:
            self.take = np.concatenate(self.rec)
        self.rec, self.rec_len = [], 0

    # Reproducción
    def play(self, on_done):
        if self.take is None or not len(self.take):
            return
        self.stop_playback()
        stop = threading.Event()
        self.playing, self.play_pos = stop, 0
        take = self.take

        def run():
            try:
                import soundcard as sc
                with sc.default_speaker().player(samplerate=MIC_RATE, channels=1, blocksize=1024) as p:
                    step = MIC_RATE // 10
                    for i in range(0, len(take), step):
                        if stop.is_set():
                            break
                        p.play(take[i:i + step])
                        self.play_pos = min(len(take), i + step)
            except Exception as exc:  # noqa: BLE001 - se muestra en la ventana
                self.error = t("No se pudo reproducir: {e}", e=exc)
            finally:
                if self.playing is stop:
                    self.playing = None
                self.root.after(0, on_done)

        threading.Thread(target=run, daemon=True).start()

    def stop_playback(self):
        if self.playing:
            self.playing.set()
            self.playing = None


from ds4_input import ACTIONS, BUTTON_NAMES, DEFAULT_MAP, PRESET_INFO, PRESET_NAMES, PRESETS, STICKS, parse_state, preset_of  # noqa: E402

OVERLAY_POS = {"arriba_derecha": "arriba a la derecha", "arriba_izquierda": "arriba a la izquierda",
               "abajo_derecha": "abajo a la derecha", "abajo_izquierda": "abajo a la izquierda"}


def VOLUME_IN_MOUSE_NOTE():
    return t("Con «Mouse y teclas» activado no se pueden usar los atajos de volumen (L2, R2 y el panel táctil "
             "hacen clic). Cambia el volumen en la pestaña Audio, o desactiva el mouse con su atajo.")


def translated(options):
    """{clave: texto} -> {clave: texto traducido} (lo que se muestra en las listas)."""
    return {k: t(v) for k, v in options.items()}


class ControllerTest:
    """Lee botones/sticks del DS4 (leer no molesta al envío) y hace vibrar el control.

    Si el envío de audio está corriendo, la vibración se le pide a él (UDP); si no, la ventana
    escribe el reporte de control por su cuenta."""

    def __init__(self, mictest):
        self.mictest = mictest
        self.state = None
        self.stop = None
        self.error = None
        self.h_w = None
        self.direct_ctrl = None
        import socket
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def start(self):
        if self.stop:
            return
        import ds4_multi
        path = ds4_multi.audio_path()          # la prueba es del control del audio
        if not path:
            self.error = t("El DS4 no está conectado por Bluetooth.")
            return
        self.error = None
        self.path = path
        self.stop = threading.Event()
        threading.Thread(target=self._read, args=(self.stop,), daemon=True).start()

    def _read(self, stop):
        import ctypes
        from ctypes import wintypes
        from ds4_audio import enable_full_mode
        from probe_ds4 import FILE_SHARE_RW, GENERIC_READ, GENERIC_WRITE, INVALID, OPEN_EXISTING, k32
        h = k32.CreateFileW(self.path, GENERIC_READ | GENERIC_WRITE, FILE_SHARE_RW, None, OPEN_EXISTING, 0, None)
        if h == INVALID:
            self.error = t("No se pudo abrir el control.")
            if self.stop is stop:
                self.stop = None
            return
        if not conf.stream_running():
            enable_full_mode(h)          # sin el envío, el control puede estar en modo básico
        buf = ctypes.create_string_buffer(547)
        n = wintypes.DWORD()
        try:
            while not stop.is_set():
                if not k32.ReadFile(h, buf, len(buf), ctypes.byref(n), None):
                    self.error = t("Se perdió la conexión con el control.")
                    self.state = None
                    break
                st = parse_state(buf.raw[:n.value])
                if st:
                    self.state = st
        finally:
            k32.CloseHandle(h)
            if self.stop is stop and not stop.is_set():
                self.stop = None             # se cortó: la ventana vuelve a buscar el control

    def end(self):
        if self.stop:
            self.stop.set()
        self.stop = None
        self.rumble(0, 0, 0)
        self._close_direct()

    def rumble(self, strong, weak, ms):
        """Vibración: motor fuerte (izquierdo) y suave (derecho), 0-255, durante `ms`."""
        port = conf.stream_command_port()
        if port:
            self._close_direct()
            try:
                self.sock.sendto(conf.rumble_packet(strong, weak, ms), ("127.0.0.1", port))
            except OSError:
                pass
            return
        mic = self.mictest.mic            # prueba de micrófono directa: usar su reporte (lleva 0xA1)
        if mic:
            mic.ctrl[7], mic.ctrl[6] = int(strong), int(weak)
            mic._send_ctrl()
            return
        self._send_direct(strong, weak)

    def _send_direct(self, strong, weak):
        import ctypes
        from ctypes import wintypes
        from ds4_audio import open_ds4
        from probe_ds4 import find_ds4_path, k32
        from tone_test import control_block, with_crc
        if self.h_w is None:
            if not strong and not weak:
                return
            import ds4_multi
            path = ds4_multi.audio_path()
            if not path:
                return
            try:
                self.h_w = open_ds4(path)
            except SystemExit:
                return
            self.direct_ctrl = control_block(0x40, (0x00, 0x00, 0x20))   # luz azul tenue, como sin el programa
        self.direct_ctrl[7], self.direct_ctrl[6] = int(strong), int(weak)
        data = with_crc(self.direct_ctrl)
        k32.WriteFile(self.h_w, data, len(data), ctypes.byref(wintypes.DWORD()), None)

    def _close_direct(self):
        if self.h_w is not None:
            from probe_ds4 import k32
            self._send_direct(0, 0)
            k32.CloseHandle(self.h_w)
            self.h_w = None


class Tooltip:
    """Explicación corta que aparece al dejar el mouse encima de una opción, o al hacer clic en su ⓘ.
    (No al recibir el foco: al entrar a una pestaña, Tk enfoca la primera opción y el cartel salía solo.)"""

    def __init__(self, widget, text, delay_ms=400, click=False):
        self.widget, self.text, self.delay = widget, text, delay_ms
        self.tip = self.job = None
        widget.bind("<Enter>", self.schedule, add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<FocusOut>", self.hide, add="+")
        if click:                                       # el ⓘ: un clic lo abre o lo cierra
            widget.bind("<Button-1>", self.toggle, add="+")
        else:
            widget.bind("<ButtonPress>", self.hide, add="+")

    def toggle(self, _event=None):
        if self.tip:
            self.hide()
        else:
            self.show()

    def schedule(self, _event=None):
        self.cancel()
        self.job = self.widget.after(self.delay, self.show)

    def cancel(self):
        if self.job:
            self.widget.after_cancel(self.job)
            self.job = None

    def show(self, _event=None):
        self.cancel()
        if self.tip or not self.widget.winfo_viewable():
            return
        self.tip = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.attributes("-topmost", True)
        border = C["edge"] if C["bg"] else "#767676"
        frame = tk.Frame(tw, bg=border, padx=1, pady=1)
        frame.pack()
        tk.Label(frame, text=self.text, justify="left", wraplength=360, padx=9, pady=6, font="TkDefaultFont",
                 bg=C["field_bg"] if C["bg"] else "#ffffe8", fg=C["fg"]).pack()
        tw.update_idletasks()
        x = self.widget.winfo_rootx() + 12
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        sw, sh = tw.winfo_screenwidth(), tw.winfo_screenheight()
        w, h = tw.winfo_reqwidth(), tw.winfo_reqheight()
        if x + w > sw - 8:
            x = max(8, sw - 8 - w)
        if y + h > sh - 48:                 # sin espacio abajo: arriba de la opción
            y = self.widget.winfo_rooty() - h - 4
        tw.geometry(f"+{x}+{y}")

    def hide(self, _event=None):
        self.cancel()
        if self.tip:
            self.tip.destroy()
            self.tip = None


def socket_timeout():
    import socket
    return socket.timeout


class SettingsWindow:
    def __init__(self, root):
        self.root = root
        self.cfg = conf.load()
        root.title(t("DS4 Wireless Audio: configuración"))
        import ds4_theme
        ds4_theme.setup(root, self.cfg)          # tamaño del texto, alto contraste, daltonismo
        global OFF, EDGE, FACE_COLORS
        OFF, EDGE, FACE_COLORS = C["pad_off"], C["pad_edge"], C["face"]

        # Pestañas arriba; estado y botones siempre visibles abajo.
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main = ttk.Frame(root, padding=12)
        main.grid(sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)
        top = ttk.Frame(main)
        top.grid(row=0, column=0, columnspan=2, sticky="w")
        self._ds4_count = controller_count() or 0       # las opciones para 2 controles se bloquean con menos
        self.status = ttk.Label(top, text=controller_status(self._ds4_count), foreground=C["muted"])
        self.status.pack(side="left")
        # Batería: siempre a la vista (la anota la bandeja; sin datos recientes no se muestra).
        self.batt_box = ttk.Frame(top)
        self.batt_icon = tk.Canvas(self.batt_box, width=30, height=14, highlightthickness=0,
                                   bg=C["bg"] or ttk.Style().lookup("TFrame", "background"))
        self.batt_icon.pack(side="left", padx=(14, 4))
        self.batt_label = ttk.Label(self.batt_box)
        self.batt_label.pack(side="left")
        self.batt2_label = ttk.Label(top)          # segundo control (opción experimental)
        self._batt2_shown = "unset"
        self._batt_shown, self._next_batt = "unset", 0.0
        self._status_text, self._next_status, self._ctl_retry = None, time.monotonic() + 2, 0.0
        # Silenciar: siempre a mano, arriba a la derecha.
        mutes = ttk.Frame(main)
        mutes.grid(row=0, column=2, sticky="e")
        self.mute_audio = tk.BooleanVar(value=bool(self.cfg["silenciar_audio"]))
        self.mute_mic = tk.BooleanVar(value=bool(self.cfg["silenciar_mic"]))
        # Ancho del texto más largo (silenciar / activar): que el botón no salte ni corte el texto en otros idiomas.
        import math
        from tkinter import font as tkfont
        bfont = tkfont.nametofont(ttk.Style().lookup("TButton", "font") or "TkDefaultFont")
        zero = bfont.measure("0") or 1          # ttk mide el ancho en «ceros» de la fuente

        def chars(*texts):
            return 4 + math.ceil(max(bfont.measure(x) for x in texts) / zero)
        w_audio = chars(t("Silenciar audio"), t("Activar audio"))
        w_mic = chars(t("Silenciar micrófono"), t("Activar micrófono"))
        self.btn_mute_audio = ttk.Button(mutes, width=w_audio,
                                         command=lambda: self.mute_audio.set(not self.mute_audio.get()))
        self.btn_mute_audio.pack(side="left", padx=(0, 4))
        self.btn_mute_mic = ttk.Button(mutes, width=w_mic, command=lambda: self.mute_mic.set(not self.mute_mic.get()))
        self.btn_mute_mic.pack(side="left")
        ttk.Button(mutes, text="⏻ " + t("Apagar el control"), command=self.power_off_now).pack(side="left", padx=(4, 0))
        for var in (self.mute_audio, self.mute_mic):
            var.trace_add("write", lambda *_: self.refresh_mutes())
        tabs = ttk.Notebook(main)
        tabs.grid(row=1, column=0, columnspan=3, sticky="nsew", pady=(8, 0))
        self.tabs, self.pages = tabs, []
        tab_audio = self.page(t("Audio"))
        tab_mic = self.page(t("Micrófono"))
        tab_ctl = self.page(t("Control"))
        tab_mouse = self.page(t("Mouse y teclas"))
        tab_xbox = self.page(t("Xbox"))
        tab_games = self.page(t("Juegos"))
        tab_gen = self.page(t("General"))
        tab_a11y = self.page(t("Accesibilidad"))
        self.build_accessibility(tab_a11y)
        tab_help = self.page(t("Ayuda"))
        self.build_help(tab_help)
        tab_exp = self.page(t("Experimental"))
        tab_about = self.page(t("Acerca de"), padding=(16, 12))
        self.build_about(tab_about)
        for tab in (tab_audio, tab_mic, tab_ctl, tab_mouse, tab_xbox, tab_games, tab_gen):
            tab.columnconfigure(0, weight=1)
        self.tab_ctl = tab_ctl.outer         # lo que devuelve tabs.select() es el recuadro de afuera

        # Salida
        out = ttk.LabelFrame(tab_audio, text=t("Salida de audio"), padding=(10, 6))
        out.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(0, 4))
        self.mode = self.combo(out, 0, t("Usar:"), conf.MODES, self.cfg["modo"],
                               tip=t("Por dónde suena el control. «Automático» cambia solo al enchufar o desenchufar "
                                     "audífonos en el control."))
        self.bt_quality = self.combo(out, 1, t("Con 2 controles conectados:"), conf.MULTI_QUALITY,
                                     self.cfg["calidad_multi"])
        ttk.Label(out, text=t("Todo lo que está conectado por Bluetooth (otro control, audífonos, mouse, teclado) "
                              "comparte la señal con el audio. Si se corta, elige una calidad más liviana: se usa "
                              "solo mientras haya 2 controles conectados."), foreground=C["hint"],
                  wraplength=600).grid(row=2, column=0, columnspan=3, sticky="w", pady=(2, 0))
        self.bt_warn = ttk.Label(out, text="", foreground=C["warn"], wraplength=600)
        self.bt_warn.grid(row=3, column=0, columnspan=3, sticky="w")
        self.bt_quality.trace_add("write", lambda *_: self.show_bt_warning())
        self.show_bt_warning()

        # Parlante
        spk = ttk.LabelFrame(tab_audio, text=t("Parlante del control"), padding=(10, 6))
        spk.grid(row=2, column=0, columnspan=3, sticky="ew", pady=4)
        quality_tip = t("Más calidad manda más datos por Bluetooth y puede cortarse. Si se corta, elige una opción "
                        "más liviana.")
        self.spk_preset = self.combo(spk, 0, t("Calidad:"),
                                     {k: v["nombre"] for k, v in conf.SPEAKER_PRESETS.items()},
                                     self.cfg["perfil_parlante"], tip=quality_tip)
        self.spk_vol = self.scale(spk, 1, t("Volumen:"), 0, 79, self.cfg["volumen_parlante"])

        # Audífonos
        hp = ttk.LabelFrame(tab_audio, text=t("Audífonos (jack del control)"), padding=(10, 6))
        hp.grid(row=3, column=0, columnspan=3, sticky="ew", pady=4)
        self.hp_preset = self.combo(hp, 0, t("Calidad:"),
                                    {k: v["nombre"] for k, v in conf.HEADPHONE_PRESETS.items()},
                                    self.cfg["perfil_audifonos"], tip=quality_tip)
        self.hp_vol = self.scale(hp, 1, t("Volumen:"), 0, 79, self.cfg["volumen_audifonos"])
        ttk.Label(hp, text=t("Recomendado: hasta {n}. Para subir más se pide confirmar, para cuidar tu audición.",
                             n=conf.SAFE_HP_VOLUME), foreground=C["muted"], wraplength=520).grid(
            row=2, column=0, columnspan=3, sticky="w")
        self._asking_volume = False
        self.hp_vol.trace_add("write", lambda *_: self.check_high_volume())

        # General
        # Idioma: arriba y con su propio recuadro, para que se encuentre fácil (también en inglés).
        lang_title = "🌐  " + t("Idioma")
        if t("Idioma") != "Language":
            lang_title += "  ·  Language"
        lf = ttk.LabelFrame(tab_gen, text=lang_title, padding=(10, 6))
        lf.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 4))
        # Audio: de dónde sale el sonido que se manda al control
        src = ttk.LabelFrame(tab_audio, text=t("Sonido de Windows"), padding=(10, 6))
        src.grid(row=4, column=0, columnspan=3, sticky="ew", pady=4)
        self.inputs = {shown_input(n): n for n in audio_inputs()}        # texto mostrado -> nombre real
        lab = ttk.Label(src, text=t("Sonido que va al control:"))
        lab.grid(row=0, column=0, sticky="w", pady=3)
        self.input = tk.StringVar(value=self.input_shown(self.cfg["entrada"]))
        inputs = list(self.inputs)
        self.input_state = "readonly" if inputs else "normal"
        self.input_box = ttk.Combobox(src, textvariable=self.input, values=inputs, width=42, state=self.input_state)
        self.input_box.grid(row=0, column=1, columnspan=2, sticky="w", pady=3)
        self.info(src, 0, lab, t("De dónde toma la app el sonido que manda al control. Déjalo en «Audio de Windows "
                                 "(recomendado)»: así suena en el control todo lo que se escucha en el PC."))
        # Lo que hace cada opción, a la vista (antes solo en el «?» y no se entendía).
        self.input_note = ttk.Label(src, text="", foreground=C["hint"], wraplength=540)
        self.input_note.grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 4))
        self.gain = self.scale(src, 2, t("Ganancia (menos = menos saturación):"), 30, 100,
                               round(self.cfg["ganancia"] * 100), suffix=" %",
                               tip=t("Cuánto se amplifica el sonido antes de mandarlo al control. Si a volumen alto "
                                     "se escucha distorsionado o «reventado», bájala. No es el volumen: para eso "
                                     "usa Volumen, más arriba."))
        self.rename = tk.BooleanVar(value=bool(self.cfg["renombrar_salida"]))
        self.check_tip(src, 3, t("Mostrar el cable en Windows como «{nombre}»",
                                 nombre=t(self.cfg["nombre_salida"]) + " (DualShock 4)"), self.rename,
                       t("Cambia el nombre con el que aparece en Windows la salida de sonido de la app, para "
                         "reconocerla fácil en la lista de dispositivos de sonido."))

        # General: luz del control
        light = ttk.LabelFrame(tab_gen, text=t("Luz del control"), padding=(10, 6))
        light.grid(row=1, column=0, columnspan=3, sticky="ew", pady=4)
        self.bright = self.scale(light, 0, t("Brillo de la luz (0 = apagada):"), 0, 100, self.cfg["brillo"],
                                 suffix=" %", tip=t("Qué tan fuerte se enciende la barra de luz del control. Menos "
                                                    "brillo gasta menos batería; 0 la apaga."))
        color_tip = t("El color de la luz te dice por dónde sale el sonido: uno para el parlante y otro para los "
                      "audífonos. Con la batería baja se pone roja.")
        self.spk_color = self.color(light, 1, t("Con el parlante:"), self.cfg["color_parlante"], tip=color_tip)
        self.hp_color = self.color(light, 2, t("Con los audífonos:"), self.cfg["color_audifonos"], tip=color_tip)
        self.light_fx = self.combo(light, 3, t("Efecto:"), conf.LIGHT_PATTERNS, self.cfg["luz_patron"],
                                   tip=t("Cómo se enciende la luz: fija, respirando, parpadeando o cambiando de "
                                         "color. Con la batería baja vuelve a rojo fijo."))
        self.light_fx.box.config(width=30)
        self.fx_warn = ttk.Label(light, text="", foreground=C["warn"], wraplength=560)
        self.fx_warn.grid(row=4, column=0, columnspan=4, sticky="w", pady=(2, 0))
        self.light_fx.trace_add("write", lambda *_: self.show_fx_warning())
        self.show_fx_warning()

        gen = ttk.LabelFrame(tab_gen, text=t("General"), padding=(10, 6))
        gen.grid(row=2, column=0, columnspan=3, sticky="ew", pady=4)
        self.startup = tk.BooleanVar(value=os.path.exists(STARTUP_LNK))
        self.check_tip(gen, 3, t("Iniciar con Windows"), self.startup,
                       t("Abre la app sola al encender el PC, para que el control suene desde el principio y los "
                         "juegos ya abran con el sonido en el control."))
        ovf = ttk.Frame(gen)
        ovf.grid(row=6, column=0, columnspan=3, sticky="w", pady=(2, 0))
        self.overlay = tk.BooleanVar(value=bool(self.cfg["overlay"]))
        ov_check = ttk.Checkbutton(ovf, text=t("Cartel en pantalla al silenciar, en la esquina:"),
                                   variable=self.overlay)
        ov_check.pack(side="left")
        self.overlay_opts = translated(OVERLAY_POS)
        self.overlay_pos = tk.StringVar(value=self.overlay_opts.get(self.cfg["overlay_posicion"],
                                                                    self.overlay_opts["arriba_derecha"]))
        ttk.Combobox(ovf, textvariable=self.overlay_pos, values=list(self.overlay_opts.values()), state="readonly",
                     width=20).pack(side="left", padx=(6, 0))
        ov_tip = t("Un cartel semitransparente en una esquina de la pantalla mientras el audio o el micrófono están "
                   "silenciados, para que no se te olvide.")
        Tooltip(ov_check, ov_tip)
        ov_info = ttk.Label(ovf, text="ⓘ", foreground=C["accent"], cursor="question_arrow")
        ov_info.pack(side="left", padx=(6, 0))
        Tooltip(ov_info, ov_tip, click=True)
        ttk.Label(gen, text=t("Los atajos del control (silenciar, mouse y teclas) se eligen en la pestaña Control."),
                  foreground=C["muted"]).grid(row=7, column=0, columnspan=3, sticky="w", pady=(4, 0))
        ttk.Label(lf, text=t("Idioma:")).pack(side="left")
        self.langs = {k: v for k, v in LANGS.items() if k != "auto"}
        self.langs = {"auto": t("Automático (el de Windows: {idioma})", idioma=LANGS[windows_language()]),
                      **self.langs}
        self.lang = tk.StringVar(value=self.langs.get(self.cfg.get("idioma", "auto"), self.langs["auto"]))
        ttk.Combobox(lf, textvariable=self.lang, values=list(self.langs.values()), state="readonly", width=40,
                     height=16).pack(side="left", padx=(6, 0))
        self.lang.trace_add("write", lambda *_: self.change_language())
        self.notif = tk.BooleanVar(value=bool(self.cfg["notificaciones"]))
        self.check_tip(gen, 4, t("Mostrar avisos (DS4 detectado, por dónde sale el audio, desconectado, apagado, "
                                 "modo mouse)"), self.notif,
                       t("Mensajes de Windows en la esquina de la pantalla cuando pasa algo con el control, por "
                         "ejemplo cuando se conecta o cambia la salida de sonido."))
        self.move_apps = tk.BooleanVar(value=bool(self.cfg["mover_audio_apps"]))
        self.check_tip(src, 4, t("Pasar al control el audio de los programas que ya estaban abiertos"), self.move_apps,
                       t("Al abrir DS4 Wireless Audio, los programas que ya sonaban por los parlantes se pasan al "
                         "control. Algunos juegos no se dejan mover: en ese caso te avisa cuál reiniciar. Para "
                         "evitarlo, abre DS4 Wireless Audio antes que el juego (o márcala para iniciar con Windows)."))

        # Apagado automático
        pw = ttk.LabelFrame(tab_gen, text=t("Apagado del control"), padding=(10, 6))
        pw.grid(row=3, column=0, columnspan=3, sticky="ew", pady=4)
        row = ttk.Frame(pw)
        row.grid(row=0, column=0, columnspan=3, sticky="w")
        self.idle_on = tk.BooleanVar(value=bool(self.cfg["apagado_auto"]))
        ttk.Checkbutton(row, text=t("Apagar el control si no se usa durante"), variable=self.idle_on).pack(side="left")
        self.idle_min = tk.StringVar(value=str(self.cfg["apagado_min"]))
        self.idle_box = ttk.Combobox(row, textvariable=self.idle_min, width=4, state="readonly",
                                     values=[str(m) for m in conf.IDLE_MINUTES])
        self.idle_box.pack(side="left", padx=4)
        ttk.Label(row, text=t("minutos")).pack(side="left")
        ttk.Label(pw, text=t("«Sin uso» = no suena nada, no se habla por el micrófono y no se tocan botones ni sticks.\n"
                             "Para volver a encenderlo, pulsa el botón PS."), foreground=C["hint"]).grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(4, 6))
        ttk.Label(pw, text=t("Para apagarlo ahora, usa «Apagar el control» arriba a la derecha."),
                  foreground=C["hint"]).grid(row=2, column=0, columnspan=3, sticky="w")
        self.idle_on.trace_add("write", lambda *_: self.idle_box.config(
            state="readonly" if self.idle_on.get() else "disabled"))
        self.idle_box.config(state="readonly" if self.idle_on.get() else "disabled")

        # Guardar y cargar la configuración en un archivo .sds4 (ds4_sds4.py)
        sv = ttk.LabelFrame(tab_gen, text=t("Guardar y cargar la configuración"), padding=(10, 6))
        sv.grid(row=4, column=0, columnspan=3, sticky="ew", pady=4)
        svb = ttk.Frame(sv)
        svb.grid(row=0, column=0, sticky="w")
        ttk.Button(svb, text="💾 " + t("Guardar configuración…"), command=self.save_config_file).pack(side="left")
        ttk.Button(svb, text="📂 " + t("Cargar configuración…"), command=self.load_config_file).pack(
            side="left", padx=(6, 0))
        ttk.Label(sv, text=t("Guarda todas tus opciones en un archivo .sds4 para tener un respaldo, pasarlas a otra "
                             "PC o compartirlas. No se guarda qué control usas ni el dispositivo de captura."),
                  foreground=C["hint"], wraplength=560).grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.sv_note = ttk.Label(sv, text="", foreground=C["muted"], wraplength=560)
        self.sv_note.grid(row=2, column=0, sticky="w", pady=(4, 0))

        # Micrófono
        mic = ttk.LabelFrame(tab_mic, text=t("Micrófono de los audífonos"), padding=(10, 6))
        mic.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 4))
        self.mic_gain = self.scale(mic, 0, t("Ganancia del micrófono:"), 0, 100, self.cfg["ganancia_mic"], suffix=" %")
        ttk.Label(mic, text=t("Nivel:")).grid(row=1, column=0, sticky="w", pady=3)
        self.meter = tk.Canvas(mic, width=METER_W, height=18, bg=C["meter_bg"], highlightthickness=1,
                               highlightbackground=C["edge"])
        self.meter.grid(row=1, column=1, sticky="w", pady=3)
        self.meter_db = ttk.Label(mic, width=8)
        self.meter_db.grid(row=1, column=2, sticky="w")
        for db in (-40, -20, -10, -3):              # marcas de referencia
            x = self.db_to_x(db)
            self.meter.create_line(x, 13, x, 19, fill=C["meter_tick"])
        self.meter_bar = self.meter.create_rectangle(0, 0, 0, 20, width=0, fill=C["meter_ok"])
        self.meter_peak = self.meter.create_line(0, 0, 0, 20, fill=C["meter_peak"], width=2)
        mb = ttk.Frame(mic)
        mb.grid(row=2, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.btn_listen = ttk.Button(mb, text=t("Probar micrófono"), width=19, command=self.toggle_listen)
        self.btn_listen.pack(side="left", padx=(0, 4))
        self.btn_rec = ttk.Button(mb, text="● " + t("Grabar"), width=13, command=self.toggle_rec)
        self.btn_rec.pack(side="left", padx=4)
        self.btn_play = ttk.Button(mb, text="▶ " + t("Reproducir"), width=15, command=self.toggle_play, state="disabled")
        self.btn_play.pack(side="left", padx=4)
        self.rec_time = ttk.Label(mb, text=f"0:00 / {REC_MAX_S // 60}:00", width=12)
        self.rec_time.pack(side="left", padx=(8, 0))
        self.mic_note = ttk.Label(mic, text="", wraplength=380)
        self.mic_note.grid(row=3, column=0, columnspan=3, sticky="w", pady=(6, 0))
        ttk.Label(mic, text=t("La grabación (máx. 1 minuto) se escucha por la salida de Windows: con la app\n"
                              "abierta, eso es el control."), foreground=C["hint"]).grid(
            row=4, column=0, columnspan=3, sticky="w", pady=(2, 0))
        self.mictest = MicTest(root, lambda: int(self.mic_gain.get()))
        # El micrófono del control como micrófono de Windows (ds4_routing).
        # Tres modos: audio y micrófono (por defecto), solo audio (como antes de la 2.2.0) o audio y micrófono con
        # Hi-Fi Cable (un segundo cable gratis: la voz va por él y los parlantes del PC no se silencian).
        mw = ttk.LabelFrame(tab_mic, text=t("Micrófono en Discord y en juegos"), padding=(10, 6))
        mw.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(4, 4))
        self.mic_mode = tk.StringVar(value=mic_mode_of(self.cfg))
        ttk.Radiobutton(mw, text=t("Audio y micrófono: usar el micrófono del control en Discord, juegos y otros programas"),
                        variable=self.mic_mode, value="mic").grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(mw, text=t("Solo audio: el sonido del PC va al control, sin usar su micrófono en Windows"),
                        variable=self.mic_mode, value="audio").grid(row=2, column=0, sticky="w", pady=(4, 0))
        ttk.Radiobutton(mw, text=t("Audio y micrófono con Hi-Fi Cable: los parlantes del PC no se silencian"),
                        variable=self.mic_mode, value="hifi").grid(row=3, column=0, sticky="w", pady=(4, 0))
        hifi_box = ttk.Frame(mw)
        hifi_box.grid(row=4, column=0, sticky="w", padx=(22, 0), pady=(2, 0))
        ttk.Label(hifi_box, text=t("La voz va por Hi-Fi Cable, otro cable de audio gratis de VB-Audio, y las teclas de "
                                   "volumen funcionan normal. Sirve también en PCs sin parlantes."),
                  foreground=C["hint"], wraplength=540).pack(anchor="w")
        try:
            import ds4_devname
            hifi_ok = ds4_devname.hifi_installed()
        except Exception:  # noqa: BLE001
            hifi_ok = True                      # sin poder revisarlo, no asustar
        if not hifi_ok:
            ttk.Label(hifi_box, text=t("Hi-Fi Cable no está instalado. Descárgalo gratis, instálalo con «Install Driver» "
                                       "y reinicia el PC."), wraplength=540).pack(anchor="w", pady=(4, 0))

            def open_hifi_page():
                import webbrowser
                webbrowser.open(HIFI_URL)
            ttk.Button(hifi_box, text=t("Descargar Hi-Fi Cable (vb-audio.com)"),
                       command=open_hifi_page).pack(anchor="w", pady=(4, 0))
        ttk.Label(mw, text=t("En Windows aparece como «{nombre}»: elígelo como micrófono en Discord o en el juego. "
                             "Mientras el control esté conectado, los parlantes del PC quedan en silencio y su sonido "
                             "va al control. «Silenciar micrófono» también te silencia ahí.", nombre=t(conf.MIC_NAME)),
                  foreground=C["hint"], wraplength=540).grid(row=1, column=0, sticky="w", padx=(22, 0), pady=(2, 0))
        self.mic_mode.trace_add("write", lambda *_: self.mic_mode_changed())
        self.refresh_input()
        self.meter_level = self.meter_hold = 0.0
        self.meter_hold_t = 0.0
        self.mic_gain.trace_add("write", lambda *_: self.mictest.set_gain(int(self.mic_gain.get())))

        # Prueba del control
        ctl = ttk.LabelFrame(tab_ctl, text=t("Prueba del control"), padding=(10, 6))
        ctl.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 4))
        self.pad = tk.Canvas(ctl, width=PAD_W, height=PAD_H, bg=C["pad_bg"], highlightthickness=0)
        self.pad.grid(row=0, column=0, columnspan=3, pady=(0, 4))
        self.draw_pad()
        self.vib_on = tk.BooleanVar(value=True)
        ttk.Checkbutton(ctl, text=t("Vibrar al presionar un botón (L2 = motor fuerte, R2 = suave, según cuánto aprietes)"),
                        variable=self.vib_on).grid(row=1, column=0, columnspan=3, sticky="w")
        vb = ttk.Frame(ctl)
        vb.grid(row=2, column=0, columnspan=3, sticky="w", pady=(6, 0))
        ttk.Button(vb, text=t("Vibración fuerte"), command=lambda: self.manual_rumble(255, 0)).pack(side="left", padx=(0, 4))
        ttk.Button(vb, text=t("Vibración suave"), command=lambda: self.manual_rumble(0, 255)).pack(side="left", padx=4)
        ttk.Button(vb, text=t("Las dos"), command=lambda: self.manual_rumble(255, 255)).pack(side="left", padx=4)
        self.ctl_note = ttk.Label(ctl, text="", wraplength=440)
        self.ctl_note.grid(row=3, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.ctltest = ControllerTest(self.mictest)

        # Atajos del control (combinaciones que elige el usuario)
        sc = ttk.LabelFrame(tab_ctl, text=t("Atajos del control"), padding=(10, 6))
        sc.grid(row=1, column=0, columnspan=3, sticky="ew", pady=4)
        sc.columnconfigure(1, weight=1)
        self.shortcuts = {k: list(v) for k, v in self.cfg["atajos"].items()}
        self.sc_labels = {}
        names = {"silenciar_mic": t("Silenciar micrófono"), "silenciar_audio": t("Silenciar audio"),
                 "mouse_activo": t("Mouse y teclas"), "xbox_activo": t("Control de Xbox"),
                 "volumen_bajar": t("Bajar volumen"),
                 "volumen_subir": t("Subir volumen")}
        for r, key in enumerate(names):
            ttk.Label(sc, text=names[key] + ":").grid(row=r, column=0, sticky="w", pady=1)
            lab = ttk.Label(sc, font=("Segoe UI", 9, "bold"))
            lab.grid(row=r, column=1, sticky="w", padx=(8, 8))
            self.sc_labels[key] = lab
            ttk.Button(sc, text=t("Grabar…"), command=lambda k=key: self.start_capture(k)).grid(
                row=r, column=2, padx=2, pady=1)
            ttk.Button(sc, text=t("Quitar"), command=lambda k=key: self.set_shortcut(k, [])).grid(
                row=r, column=3, padx=2, pady=1)
        ttk.Button(sc, text=t("Atajos predeterminados"), command=self.default_shortcuts).grid(
            row=len(names), column=0, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Label(sc, text=VOLUME_IN_MOUSE_NOTE(), foreground=C["hint"], wraplength=600).grid(
            row=len(names) + 1, column=0, columnspan=4, sticky="w", pady=(4, 0))
        self.sc_note = ttk.Label(sc, text="", wraplength=600)
        self.sc_note.grid(row=len(names) + 2, column=0, columnspan=4, sticky="w", pady=(4, 0))
        self.capture = None          # {"key", "best", "until"} mientras se graba una combinación
        self.refresh_shortcuts()
        self.prev_buttons = set()
        self.pulse_until = self.manual_until = 0.0
        self.manual = (0, 0)
        self.last_rumble, self.last_rumble_t = (0, 0), 0.0
        tabs.bind("<<NotebookTabChanged>>", lambda e: self.on_tab())

        # Mouse y teclas
        mo = ttk.LabelFrame(tab_mouse, text=t("Usar el control como mouse y teclado"), padding=(10, 6))
        mo.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 4))
        self.m_on = tk.BooleanVar(value=bool(self.cfg["mouse_activo"]))
        ttk.Checkbutton(mo, text=t("Activado (también con el atajo del control, ver pestaña Control)"),
                        variable=self.m_on).grid(row=0, column=0, columnspan=4, sticky="w")
        # Perfil predefinido: los usuarios básicos eligen uno y listo; "Personalizado" muestra todas las opciones.
        ttk.Label(mo, text=t("Perfil:")).grid(row=1, column=0, sticky="w", pady=3)
        self.presets = translated(PRESET_NAMES)
        self.m_preset = tk.StringVar(value=self.presets[preset_of(self.cfg)])
        ttk.Combobox(mo, textvariable=self.m_preset, values=list(self.presets.values()), state="readonly", width=24
                     ).grid(row=1, column=1, columnspan=3, sticky="w", pady=3)
        self.m_preset_info = ttk.Label(mo, text="", foreground=C["hint"], wraplength=560)
        self.m_preset_info.grid(row=2, column=0, columnspan=4, sticky="w", pady=(0, 4))
        self.m_adv = adv = ttk.Frame(mo)
        adv.grid(row=3, column=0, columnspan=4, sticky="w")
        ttk.Label(adv, text=t("Puntero:")).grid(row=0, column=0, sticky="w", pady=3)
        self.sticks = translated(STICKS)
        self.m_stick = tk.StringVar(value=self.sticks.get(self.cfg["mouse_stick"], self.sticks["derecho"]))
        ttk.Combobox(adv, textvariable=self.m_stick, values=list(self.sticks.values()), state="readonly", width=15
                     ).grid(row=0, column=1, sticky="w", pady=3)
        ttk.Label(adv, text=t("Rueda:")).grid(row=0, column=2, sticky="e", padx=(12, 4), pady=3)
        self.m_wheel = tk.StringVar(value=self.sticks.get(self.cfg["mouse_rueda"], self.sticks["izquierdo"]))
        ttk.Combobox(adv, textvariable=self.m_wheel, values=list(self.sticks.values()), state="readonly", width=15
                     ).grid(row=0, column=3, sticky="w", pady=3)
        self.m_panel = tk.BooleanVar(value=bool(self.cfg["mouse_panel"]))
        ttk.Checkbutton(adv, text=t("Panel táctil como touchpad (desliza el dedo para mover el puntero)"),
                        variable=self.m_panel).grid(row=1, column=0, columnspan=4, sticky="w")
        self.m_speed = self.scale(mo, 4, t("Velocidad:"), 0, 100, self.cfg["mouse_velocidad"], suffix=" %")
        self.m_buttons = bt = ttk.LabelFrame(tab_mouse, text=t("Botones (clic o tecla)"), padding=(10, 6))
        bt.grid(row=1, column=0, columnspan=3, sticky="ew", pady=4)
        self.m_map = {}
        mapping = self.cfg["mouse_botones"]
        self.actions = {a: t(a) for a in ACTIONS}          # guardado en español, mostrado traducido
        for i, (key, label) in enumerate(BUTTON_NAMES.items()):
            r, c = i % 9, (i // 9) * 2
            ttk.Label(bt, text=t(label) + ":").grid(row=r, column=c, sticky="w", padx=(0 if c == 0 else 16, 4), pady=1)
            var = tk.StringVar(value=self.actions.get(mapping.get(key, "(nada)"), t("(nada)")))
            ttk.Combobox(bt, textvariable=var, values=list(self.actions.values()), state="readonly", width=16, height=20
                         ).grid(row=r, column=c + 1, sticky="w", pady=1)
            self.m_map[key] = var
        ttk.Label(tab_mouse, text=t("Los juegos también reciben los botones: desactívalo para jugar."),
                  foreground=C["hint"]).grid(row=2, column=0, columnspan=3, sticky="w", pady=(2, 0))
        ttk.Label(tab_mouse, text=VOLUME_IN_MOUSE_NOTE(), foreground=C["hint"], wraplength=600
                  ).grid(row=3, column=0, columnspan=3, sticky="w", pady=(2, 0))
        self.m_preset.trace_add("write", lambda *_: self.on_preset())
        self.show_preset()
        self.build_xbox(tab_xbox)
        self.build_games(tab_games)
        self.build_multi(tab_exp)
        self._my_mtime = conf.mtime()
        self._next_ext_check = 0.0

        # Botones
        self.note = ttk.Label(main, text=t("Los cambios se aplican al instante."), foreground=C["muted"])
        self.note.grid(row=2, column=0, columnspan=3, sticky="w", pady=(8, 0))
        bottom = ttk.Frame(main)
        bottom.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        bottom.columnconfigure(0, weight=1)
        # Siempre a la vista: para qué está hecho (el audio de las copias de DS4 suele fallar).
        ttk.Label(bottom, text="ⓘ " + t("Hecho para un DualShock 4 original y un solo control. Con controles "
                                        "alternativos u OEM puede no funcionar."),
                  foreground=C["hint"], wraplength=520).grid(row=0, column=0, sticky="w")
        btns = ttk.Frame(bottom)
        btns.grid(row=0, column=1, sticky="e")
        ttk.Button(btns, text=t("Valores recomendados"), command=self.reset).pack(side="left", padx=4)
        ttk.Button(btns, text=t("Deshacer cambios"), command=self.undo).pack(side="left", padx=4)
        ttk.Button(btns, text=t("Cerrar"), command=self.close).pack(side="left", padx=4)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind_all("<MouseWheel>", self.wheel, add="+")
        # La rueda sobre una lista desplegable no le cambia la opción sin querer (así se cambiaba «Capturar audio
        # de» al bajar por la pestaña): baja la pestaña como en el resto de la ventana.
        root.bind_class("TCombobox", "<MouseWheel>", lambda e: self.wheel(e, lists=True) or "break")
        root.bind("<Unmap>", self.minimized, add="+")
        self._shown_at, self._next_show_check = time.time(), 0.0
        self.size_pages()
        self.refresh_mutes()
        self.tick()
        # Se puede agrandar, pero no achicar más de lo necesario para que se vea todo.
        root.update_idletasks()
        # Con letra grande puede no caber en la pantalla: nunca más grande que ella (las pestañas se achican
        # y los botones de abajo siguen a la vista).
        sw, sh = root.winfo_screenwidth() - 40, root.winfo_screenheight() - 90
        w, h = min(root.winfo_reqwidth(), sw), min(root.winfo_reqheight(), sh)
        root.minsize(w, h)
        if (w, h) != (root.winfo_reqwidth(), root.winfo_reqheight()):
            root.geometry(f"{w}x{h}+10+10")

        # Aplicar en vivo: cualquier cambio se guarda (con una pausa corta mientras se arrastra un control).
        self.original = dict(self.cfg)
        self._pending = None
        for var in (self.mode, self.bt_quality, self.spk_preset, self.hp_preset, self.spk_vol, self.hp_vol, self.spk_color,
                    self.hp_color, self.gain, self.bright, self.light_fx, self.input, self.mic_gain, self.idle_on, self.idle_min,
                    self.notif, self.rename, self.overlay, self.overlay_pos, self.mute_audio, self.mute_mic, self.m_on, self.m_stick, self.m_wheel, self.m_panel, self.m_speed, *self.m_map.values(),
                    self.x_on, self.x_rumble, self.x_panel, self.move_apps, self.g_on, self.mx_on, self.mx_mode,
                    self.mx_color, self.mic_mode):
            var.trace_add("write", lambda *_: self.schedule_apply())
        self.startup.trace_add("write", lambda *_: self.apply_startup())

    # Volumen alto en audífonos: pedir confirmación (como los celulares)
    def check_high_volume(self):
        if self._asking_volume or self.hp_vol.get() <= conf.SAFE_HP_VOLUME or conf.high_volume_ok(self.cfg):
            return
        self._asking_volume = True
        self.root.after_idle(self.ask_high_volume)

    def ask_high_volume(self):
        from tkinter import messagebox
        ok = messagebox.askyesno(
            t("Volumen alto"),
            t("Escuchar a un volumen alto durante mucho tiempo puede dañar tu audición.") + "\n\n" +
            t("¿Subir el volumen de los audífonos por encima del nivel recomendado? "
              "(Se vuelve a preguntar dentro de {h} horas.)", h=conf.HIGH_VOLUME_HOURS),
            icon="warning", default="no", parent=self.root)
        if ok:                               # guardar ya (collect() parte de self.cfg: no lo vería como cambio)
            cfg = self.collect()
            cfg["volumen_alto_hasta"] = time.time() + conf.HIGH_VOLUME_HOURS * 3600
            try:
                conf.save(cfg)
                self.cfg, self._my_mtime = cfg, conf.mtime()
            except OSError as exc:
                self.note.config(text=t("No se pudo guardar: {e}", e=exc), foreground=C["error"])
        else:
            self.hp_vol.set(conf.SAFE_HP_VOLUME)
        self._asking_volume = False

    # Atajos
    def combo_label(self, key):
        from ds4_input import combo_text
        return combo_text(self.shortcuts.get(key, []), t) or t("(sin atajo)")

    def refresh_shortcuts(self):
        for key, lab in self.sc_labels.items():
            lab.config(text=self.combo_label(key))

    def set_shortcut(self, key, buttons, note=None):
        self.capture = None
        self.shortcuts[key] = list(buttons)
        self.refresh_shortcuts()
        self.sc_note.config(text=note or "", foreground=C["muted"])
        self.schedule_apply()

    def default_shortcuts(self):
        self.capture = None
        self.shortcuts = {k: list(v) for k, v in conf.DEFAULT_SHORTCUTS.items()}
        self.refresh_shortcuts()
        self.sc_note.config(text="")
        self.schedule_apply()

    def start_capture(self, key):
        """Grabar: el usuario mantiene apretada la combinación en el control y la suelta."""
        self.ctltest.start()
        if self.ctltest.error:
            self.sc_note.config(text=self.ctltest.error, foreground=C["error"])
            return
        # «armed»: primero hay que soltar todo (por si tenía algo apretado al hacer clic en Grabar)
        self.capture = {"key": key, "best": set(), "until": time.monotonic() + 10, "armed": False}
        self.sc_note.config(text=t("Mantén apretados juntos los botones de la combinación y suéltalos…"),
                            foreground=C["accent"])
        self.schedule_apply()                        # pausa los atajos mientras se graba

    def end_capture(self, text, color):
        self.capture = None
        self.sc_note.config(text=text, foreground=color)
        self.schedule_apply()

    def capture_tick(self, st):
        cap = self.capture
        if not cap:
            return
        pressed = set(st["botones"]) if st else set()
        if time.monotonic() > cap["until"]:
            self.end_capture(t("No se grabó nada (tiempo agotado)."), C["muted"])
        elif not cap["armed"]:
            cap["armed"] = not pressed
        elif len(pressed) > len(cap["best"]):
            cap["best"] = pressed
        elif cap["best"] and not pressed:            # soltó todo: listo
            from ds4_input import combo_order, combo_problem
            key = cap["key"]
            problem = combo_problem(cap["best"], [v for k, v in self.shortcuts.items() if k != key])
            if problem:
                self.end_capture(t(problem), C["error"])
            else:
                self.capture = None
                self.set_shortcut(key, combo_order(cap["best"]))

    # Accesibilidad
    def check_tip(self, parent, row, text, var, tip):
        """Casilla con su explicación (al pasar el mouse por ella o por el ⓘ)."""
        fr = ttk.Frame(parent)
        fr.grid(row=row, column=0, columnspan=3, sticky="w", pady=(2, 0))
        cb = ttk.Checkbutton(fr, text=text, variable=var)
        cb.pack(side="left")
        info = ttk.Label(fr, text="ⓘ", foreground=C["accent"], cursor="question_arrow")
        info.pack(side="left", padx=(6, 0))
        Tooltip(cb, tip)
        Tooltip(info, tip, click=True)
        return fr

    # Dos controles a la vez (experimental, ds4_multi.py)
    def build_multi(self, tab):
        import ds4_multi
        tab.columnconfigure(0, weight=1)
        ttk.Label(tab, text=t("⚠ Experimental: puede fallar. Si algo no anda bien, desactívalo y todo vuelve a como "
                              "estaba."), foreground=C["warn"], wraplength=620).grid(row=0, column=0, sticky="w",
                                                                                   pady=(0, 6))
        box = ttk.LabelFrame(tab, text=t("Dos controles a la vez"), padding=(10, 6))
        box.grid(row=1, column=0, sticky="ew", pady=4)
        self.mx_on = tk.BooleanVar(value=bool(self.cfg["multi_activo"]))
        self.mx_check = self.check_tip(box, 0, t("Usar 2 controles"), self.mx_on,
                       t("Con 2 DS4 conectados por Bluetooth, elige qué hace cada uno. Desactivado, la app usa solo "
                         "el primer control que encuentra."))
        self.mx_mode = tk.StringVar(value=self.cfg["multi_modo"])
        tips = {"elegir": t("El audio y el micrófono van al control que elijas abajo. El otro funciona como un control "
                            "normal de Windows, sin las funciones de esta app."),
                "jugar": t("Los dos sirven para jugar: con la pestaña Xbox activada aparecen 2 controles de Xbox "
                           "(jugador 1 y 2). Cada uno tiene su batería, su luz y su vibración. El audio, el micrófono, "
                           "el mouse y los atajos van solo al control elegido."),
                "audio_dos": t("Como el anterior, y además el mismo sonido sale por los audífonos de los dos "
                               "controles (conecta audífonos en los dos). Es solo audio: el micrófono no funciona "
                               "mientras uses esta opción. El Bluetooth del PC tiene que llevar el doble de audio, así "
                               "que puede cortarse.")}
        self.mx_radios = []
        for r, (key, name) in enumerate(ds4_multi.MODES.items(), start=1):
            fr = ttk.Frame(box)
            fr.grid(row=r, column=0, columnspan=3, sticky="w", padx=(22, 0), pady=1)
            rb = ttk.Radiobutton(fr, text=t(name), value=key, variable=self.mx_mode)
            rb.pack(side="left")
            info = ttk.Label(fr, text="ⓘ", foreground=C["accent"], cursor="question_arrow")
            info.pack(side="left", padx=(6, 0))
            Tooltip(rb, tips[key])
            Tooltip(info, tips[key], click=True)
            self.mx_radios.append(rb)

        who = ttk.LabelFrame(tab, text=t("Controles"), padding=(10, 6))
        who.grid(row=2, column=0, sticky="ew", pady=4)
        lab = ttk.Label(who, text=t("Audio y micrófono en:"))
        lab.grid(row=0, column=0, sticky="w", pady=3)
        self.mx_audio = tk.StringVar()
        self.mx_serials = {}
        self.mx_box = ttk.Combobox(who, textvariable=self.mx_audio, state="readonly", width=44)
        self.mx_box.grid(row=0, column=1, sticky="w", padx=(8, 0), pady=3)
        tip = t("Para saber cuál es cuál: el control del audio tiene la luz del audio y el otro, la luz del control 2.")
        for w in (lab, self.mx_box):
            Tooltip(w, tip)
        ttk.Button(who, text=t("Actualizar"), command=self.refresh_multi).grid(row=0, column=2, padx=(8, 0))
        self.mx_color = self.color(who, 1, t("Luz del control 2:"), self.cfg["color_control2"])
        self.mx_status = ttk.Label(who, text="", foreground=C["muted"], wraplength=600)
        self.mx_status.grid(row=2, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.mx_on.trace_add("write", lambda *_: self.show_multi_enabled())
        ttk.Label(box, text=t("Con audio en los 2 es solo audio: el micrófono no funciona."), foreground=C["hint"]).grid(
            row=len(ds4_multi.MODES) + 1, column=0, columnspan=3, sticky="w", padx=(22, 0), pady=(4, 0))
        self.mx_choice = self.cfg.get("control_audio", "")      # se guarda solo si lo eliges tú en la lista
        self.mx_box.bind("<<ComboboxSelected>>", lambda e: self.choose_audio_controller())
        self.refresh_multi()
        self.show_multi_enabled()

    def refresh_multi(self):
        """Lista de controles conectados (en segundo plano: leer la serie abre cada control)."""
        def look():
            import ds4_multi
            try:
                found = ds4_multi.controllers()
            except Exception:  # noqa: BLE001
                found = []
            self.root.after(0, lambda: self.fill_multi(found))
        threading.Thread(target=look, daemon=True).start()

    def fill_multi(self, found):
        import ds4_multi
        if len(found) != self._ds4_count:
            self._ds4_count = len(found)
            self.show_two_controllers()
        saved = (self.mx_choice or "").lower()
        self.mx_serials = {}
        clones = []
        for _p, ser in found:
            if ser:
                name = ds4_multi.short_name(ser)
                if ds4_multi.maybe_clone(ser):
                    clones.append(name)
                    self.mx_serials[t("Control {nombre} (conectado, parece no original)", nombre=name)] = ser
                else:
                    self.mx_serials[t("Control {nombre} (conectado)", nombre=name)] = ser
        if saved and saved not in self.mx_serials.values():
            self.mx_serials[t("Control {nombre} (no conectado)", nombre=ds4_multi.short_name(saved))] = saved
        names = list(self.mx_serials)
        self.mx_box.config(values=names)
        chosen = next((n for n, s in self.mx_serials.items() if s == saved), names[0] if names else "")
        if chosen != self.mx_audio.get():
            self.mx_audio.set(chosen)
        n = len(found)
        self.mx_status.config(text=t("Conectados ahora: {n}.", n=n) + (
            "" if n > 1 else "  " + t("Conecta el segundo DS4 por Bluetooth y pulsa Actualizar.")) + "".join(
            "\n⚠ " + t("El control {nombre} parece no ser original: sirve para jugar, pero el audio y el micrófono "
                        "pueden no funcionar (por ejemplo, no detecta los audífonos o suena por el parlante).",
                        nombre=c) for c in clones))

    def choose_audio_controller(self):
        self.mx_choice = self.mx_serials.get(self.mx_audio.get(), self.mx_choice)
        self.schedule_apply()

    def show_multi_enabled(self):
        two = self._ds4_count >= 2
        on = bool(self.mx_on.get())
        # Con un solo control se bloquea (si ya estaba activado, se deja poder desactivarlo).
        self.mx_check.winfo_children()[0].config(state="normal" if two or on else "disabled")
        state = "normal" if on and two else "disabled"
        for rb in self.mx_radios:
            rb.config(state=state)
        self.mx_box.config(state="readonly" if on and two else "disabled")

    # Configuración por juego (ds4_games.py: la aplica la bandeja)
    def build_games(self, tab):
        import ds4_games
        tab.columnconfigure(0, weight=1)
        top = ttk.LabelFrame(tab, text=t("Configuración según el juego"), padding=(10, 6))
        top.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        self.g_on = tk.BooleanVar(value=bool(self.cfg["perfiles_juego"]))
        self.check_tip(top, 0, t("Cambiar la configuración según el juego que esté abierto"), self.g_on,
                       t("Cuando abras un juego de esta lista, DS4 Wireless Audio pone la configuración que elegiste "
                         "para él. Al cerrar el juego, todo vuelve a como estaba."))
        ttk.Label(top, text=t("Ejemplo: activa el control de Xbox en los juegos de Epic o Game Pass y desactívalo en "
                              "los de Steam, que ya reconoce el DS4."), foreground=C["hint"], wraplength=600).grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(4, 0))

        lst = ttk.LabelFrame(tab, text=t("Mis juegos"), padding=(10, 6))
        lst.grid(row=1, column=0, sticky="ew", pady=4)
        lst.columnconfigure(0, weight=1)
        self.g_list = tk.Listbox(lst, activestyle="none", exportselection=False, height=6, relief="solid",
                                 borderwidth=1, font=("Segoe UI", 9), selectbackground=C["accent"],
                                 selectforeground="#000000" if C["bg"] else "#ffffff", bg=C["field_bg"], fg=C["fg"],
                                 highlightthickness=0)
        self.g_list.grid(row=0, column=0, rowspan=4, sticky="nsew", padx=(0, 8))
        self.g_list.bind("<<ListboxSelect>>", lambda e: self.show_game())
        b1 = ttk.Button(lst, text=t("Agregar un juego abierto…"), command=self.add_open_game)
        b1.grid(row=0, column=1, sticky="ew", pady=1)
        Tooltip(b1, t("Abre el juego, vuelve aquí y elígelo de la lista de programas abiertos."))
        b2 = ttk.Button(lst, text=t("Buscar el .exe del juego…"), command=self.add_game_file)
        b2.grid(row=1, column=1, sticky="ew", pady=1)
        Tooltip(b2, t("Elige el archivo .exe del juego, por ejemplo en la carpeta «Epic Games» o «XboxGames»."))
        ttk.Button(lst, text=t("Quitar de la lista"), command=self.remove_game).grid(row=2, column=1, sticky="ew",
                                                                                   pady=1)
        self.g_empty = ttk.Label(lst, text=t("Todavía no agregaste juegos."), foreground=C["muted"])

        ed = ttk.LabelFrame(tab, text=t("Opciones del juego elegido"), padding=(10, 6))
        ed.grid(row=2, column=0, sticky="ew", pady=4)
        self.g_title = ttk.Label(ed, text="", font=("Segoe UI", 9, "bold"))
        self.g_title.grid(row=0, column=0, columnspan=3, sticky="w")
        self.g_path = ttk.Label(ed, text="", foreground=C["muted"], wraplength=600)
        self.g_path.grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 4))
        self.g_choices = {k: t(v) for k, v in ds4_games.CHOICES.items()}
        tips = {"xbox": t("Activado: el juego ve un control de Xbox. Desactivado: ve el DS4 (mejor en Steam, para no "
                          "tener botones dobles). Sin cambiar: queda como esté en la pestaña Xbox."),
                "mouse": t("Desactivado: los botones no mueven el mouse ni escriben mientras juegas."),
                "vibracion": t("Puedes desactivar la vibración solo en un juego, si en ese vibra demasiado.")}
        self.g_vars, self.g_boxes = {}, []
        for r, (opt, name) in enumerate(ds4_games.SETTING_NAMES.items(), start=2):
            lab = ttk.Label(ed, text=t(name) + ":")
            lab.grid(row=r, column=0, sticky="w", pady=2)
            var = tk.StringVar()
            box = ttk.Combobox(ed, textvariable=var, values=list(self.g_choices.values()), state="readonly", width=16)
            box.grid(row=r, column=1, sticky="w", padx=(8, 0), pady=2)
            info = ttk.Label(ed, text="ⓘ", foreground=C["accent"], cursor="question_arrow")
            info.grid(row=r, column=2, sticky="w", padx=(6, 0))
            for w in (lab, box):
                Tooltip(w, tips[opt])
            Tooltip(info, tips[opt], click=True)
            var.trace_add("write", lambda *_, o=opt: self.game_option_changed(o))
            self.g_vars[opt] = var
            self.g_boxes.append(box)
        self.g_status = ttk.Label(tab, text="", wraplength=620)
        self.g_status.grid(row=3, column=0, sticky="w", pady=(6, 0))
        self.games = [dict(g) for g in (self.cfg.get("juegos") or [])]
        self._g_loading = False
        self._g_shown = None
        self.refresh_games()
        self.show_game_status()

    def refresh_games(self, select=None):
        if not hasattr(self, "g_list"):
            return
        cur = self.g_list.curselection()
        index = select if select is not None else (cur[0] if cur else 0)
        self.g_list.delete(0, "end")
        for g in self.games:
            self.g_list.insert("end", "  " + g.get("nombre", "?"))
        if self.games:
            self.g_empty.grid_remove()
            index = max(0, min(index, len(self.games) - 1))
            self.g_list.selection_set(index)
            self.g_list.see(index)
        else:
            self.g_empty.grid(row=3, column=1, sticky="w", pady=(6, 0))
        self.show_game()

    def selected_game(self):
        cur = self.g_list.curselection()
        return self.games[cur[0]] if cur and cur[0] < len(self.games) else None

    def show_game(self):
        g = self.selected_game()
        self._g_loading = True
        try:
            for opt, var in self.g_vars.items():
                var.set(self.g_choices.get(g.get(opt, "igual"), "") if g else "")
            for box in self.g_boxes:
                box.config(state="readonly" if g else "disabled")
            self.g_title.config(text=g.get("nombre", "") if g else t("Elige un juego de la lista."))
            self.g_path.config(text=g.get("exe", "") if g else "")
        finally:
            self._g_loading = False

    def game_option_changed(self, opt):
        g = self.selected_game()
        if self._g_loading or not g:
            return
        shown = self.g_vars[opt].get()
        g[opt] = next((k for k, v in self.g_choices.items() if v == shown), "igual")
        self.schedule_apply()

    def add_game(self, path, name=None):
        import ds4_games
        if not path:
            return
        for i, g in enumerate(self.games):
            if (g.get("exe") or "").lower() == path.lower():
                self.refresh_games(select=i)          # ya estaba: solo elegirlo
                return
        self.games.append(ds4_games.new_game(path, name))
        self.refresh_games(select=len(self.games) - 1)
        self.schedule_apply()

    def add_game_file(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename(parent=self.root, title=t("Buscar el .exe del juego…"),
                                          filetypes=[(t("Programas"), "*.exe")])
        if path:
            self.add_game(os.path.normpath(path))

    def add_open_game(self):
        import ds4_games
        win = tk.Toplevel(self.root)
        win.title(t("Agregar un juego abierto…"))
        win.transient(self.root)
        if C["bg"]:
            win.configure(bg=C["bg"])
        fr = ttk.Frame(win, padding=12)
        fr.pack(fill="both", expand=True)
        ttk.Label(fr, text=t("Programas abiertos ahora (si no aparece tu juego, ábrelo y pulsa Actualizar):"),
                  wraplength=460).pack(anchor="w", pady=(0, 6))
        lb = tk.Listbox(fr, activestyle="none", exportselection=False, width=64, height=12, relief="solid",
                        borderwidth=1, font=("Segoe UI", 9), selectbackground=C["accent"],
                        selectforeground="#000000" if C["bg"] else "#ffffff", bg=C["field_bg"], fg=C["fg"],
                        highlightthickness=0)
        lb.pack(fill="both", expand=True)
        items = []

        def fill():
            items[:] = ds4_games.open_windows()
            lb.delete(0, "end")
            for title, path in items:
                lb.insert("end", f"  {title[:48]}   ({os.path.basename(path)})")

        def choose(*_):
            cur = lb.curselection()
            if not cur:
                return
            title, path = items[cur[0]]
            win.destroy()
            self.add_game(path, title.strip()[:48] or None)

        lb.bind("<Double-Button-1>", choose)
        btns = ttk.Frame(fr)
        btns.pack(fill="x", pady=(8, 0))
        ttk.Button(btns, text=t("Agregar"), command=choose).pack(side="right")
        ttk.Button(btns, text=t("Actualizar"), command=fill).pack(side="right", padx=6)
        ttk.Button(btns, text=t("Cancelar"), command=win.destroy).pack(side="left")
        fill()
        try:
            import ds4_theme
            ds4_theme.dark_title_bar(win) if C["bg"] else None
        except Exception:  # noqa: BLE001 - cosmético
            pass
        win.grab_set()

    def remove_game(self):
        cur = self.g_list.curselection()
        if not cur:
            return
        del self.games[cur[0]]
        self.refresh_games(select=cur[0])
        self.schedule_apply()

    def show_game_status(self):
        import ds4_games
        act = ds4_games.active_game()
        if not self.g_on.get():
            text, color = t("Desactivado: la configuración no cambia sola."), C["muted"]
        elif act:
            text, color = t("✅ {juego} está abierto: su configuración está puesta. Al cerrarlo vuelve todo a como "
                            "estaba.", juego=act.get("nombre", "?")), C["ok"]
        elif not self.games:
            text, color = t("Agrega tus juegos para que la configuración cambie sola."), C["muted"]
        else:
            text, color = t("Ningún juego de la lista está abierto ahora."), C["muted"]
        if (text, color) != self._g_shown:
            self._g_shown = (text, color)
            self.g_status.config(text=text, foreground=color)

    # Control de Xbox virtual (ds4_xbox.py: lo crea la bandeja)
    def build_xbox(self, tab):
        box = ttk.LabelFrame(tab, text=t("Control de Xbox para juegos fuera de Steam"), padding=(10, 6))
        box.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 4))
        ttk.Label(box, text=t("Muchos juegos de Xbox Game Pass, Epic Games y emuladores solo reconocen el control "
                              "de Xbox. Con esto, tu DS4 se presenta como uno, sin perder el audio ni el micrófono."),
                  foreground=C["hint"], wraplength=600).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        import ds4_images
        pics = [ds4_images.photo("ds4.png", 120), ds4_images.photo("xbox.png", 120)]
        if all(pics):                                     # tu DS4 → se presenta como un control de Xbox
            art = ttk.Frame(box)
            art.grid(row=0, column=2, rowspan=4, sticky="ne", padx=(12, 0))
            ttk.Label(art, image=pics[0]).pack(side="left")
            ttk.Label(art, text="→", font=("Segoe UI", 18)).pack(side="left", padx=6)
            ttk.Label(art, image=pics[1]).pack(side="left")
            art.pics = pics
        self.x_on = tk.BooleanVar(value=bool(self.cfg["xbox_activo"]))
        self.x_rumble = tk.BooleanVar(value=bool(self.cfg["xbox_vibracion"]))
        self.x_panel = tk.BooleanVar(value=bool(self.cfg["xbox_panel"]))
        options = (
            (self.x_on, t("Emular un control de Xbox"),
             t("Windows y los juegos verán un control de Xbox conectado, que hace lo mismo que tu DS4. "
               "El audio y el micrófono del control siguen funcionando. Actívalo para los juegos que no "
               "reconocen el DS4; en Steam no hace falta.")),
            (self.x_rumble, t("Vibración de los juegos"),
             t("Cuando el juego haga vibrar el control, tu DS4 vibrará. Desactívalo si la vibración te molesta.")),
            (self.x_panel, t("Clic del panel táctil = botón View (Back)"),
             t("Al hacer clic en el panel táctil, el juego recibe el botón View, que suele abrir el mapa o un menú. "
               "Los atajos con el panel (por ejemplo panel + L1) siguen funcionando.")),
        )
        for r, (var, text, tip) in enumerate(options, start=1):
            self.check_tip(box, r, text, var, tip)
        self.x_status = ttk.Label(box, text="", wraplength=600)
        self.x_status.grid(row=len(options) + 1, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self._x_shown = None

        bt = ttk.LabelFrame(tab, text=t("Botones"), padding=(10, 6))
        bt.grid(row=1, column=0, columnspan=3, sticky="ew", pady=4)
        pairs = (("✕", "A"), ("○", "B"), ("□", "X"), ("△", "Y"), ("L1 / R1", "LB / RB"), ("L2 / R2", "LT / RT"),
                 ("L3 / R3", "LS / RS"), ("Share", "View (Back)"), ("Options", "Menu (Start)"), ("PS", "Xbox"))
        for i, (ds4, xbox) in enumerate(pairs):
            r, c = i % 5, (i // 5) * 3
            ttk.Label(bt, text=ds4).grid(row=r, column=c, sticky="e", padx=(0 if c == 0 else 28, 0), pady=1)
            ttk.Label(bt, text="→", foreground=C["hint"]).grid(row=r, column=c + 1, padx=6)
            ttk.Label(bt, text=xbox, font=("Segoe UI", 9, "bold")).grid(row=r, column=c + 2, sticky="w")
        ttk.Label(bt, text=t("Cruceta y sticks: igual que en el DS4. El botón PS abre la Xbox Game Bar de Windows, "
                             "como el botón Xbox."), foreground=C["hint"], wraplength=600).grid(
            row=5, column=0, columnspan=6, sticky="w", pady=(6, 0))

        notes = ttk.LabelFrame(tab, text=t("Bueno saber"), padding=(10, 6))
        notes.grid(row=2, column=0, columnspan=3, sticky="ew", pady=4)
        for r, text in enumerate((
                t("Mientras está activado mouse y teclas, el control de Xbox queda en pausa."),
                t("Si un juego recibe cada botón dos veces, desactiva Steam Input para ese juego o cierra Steam."),
                t("Puedes elegir un atajo para activarlo o desactivarlo en la pestaña Control."))):
            ttk.Label(notes, text="•  " + text, wraplength=600).grid(row=r, column=0, sticky="w", pady=1)
        self.show_xbox()

    def show_xbox(self):
        import ds4_xbox
        on = bool(self.x_on.get())
        st = ds4_xbox.read_status()
        fresh = st and time.time() - st.get("t", 0) < 15
        state = st.get("estado") if fresh else None
        if not ds4_xbox.driver_installed():
            text, color = t("❌ Falta ViGEmBus, el controlador de Windows que crea el control de Xbox virtual. "
                            "Vuelve a instalar DS4 Wireless Audio para agregarlo."), C["error"]
        elif not on:
            text, color = t("Desactivado: los juegos solo ven el DS4."), C["muted"]
        elif state == "activo":
            text, color = t("✅ Control de Xbox conectado: los juegos ya lo pueden usar."), C["ok"]
        elif state == "pausa":
            text, color = t("⏸ En pausa mientras está activado mouse y teclas."), C["warn"]
        elif state == "error":
            text, color = t("❌ No se pudo crear el control de Xbox. Reinicia el PC y vuelve a intentarlo."), C["error"]
        elif state == "sin_control" or not fresh:
            text, color = t("Se conectará cuando el DS4 esté conectado por Bluetooth."), C["muted"]
        else:
            text, color = t("Conectando…"), C["muted"]
        if (text, color) != self._x_shown:
            self._x_shown = (text, color)
            self.x_status.config(text=text, foreground=color)

    def build_accessibility(self, tab):
        import ds4_theme
        tab.columnconfigure(0, weight=1)
        box = ttk.LabelFrame(tab, text=t("Accesibilidad"), padding=(10, 6))
        box.grid(row=0, column=0, sticky="ew")
        ttk.Label(box, text=t("Tamaño del texto:")).grid(row=0, column=0, sticky="w", pady=3)
        sizes = {s: f"{s} %" for s in ds4_theme.TEXT_SIZES}
        self.a11y_size = tk.StringVar(value=sizes.get(int(self.cfg["tamano_texto"]), "100 %"))
        ttk.Combobox(box, textvariable=self.a11y_size, values=list(sizes.values()), state="readonly", width=8
                     ).grid(row=0, column=1, sticky="w", padx=(6, 0), pady=3)
        ttk.Label(box, text=t("Tema:")).grid(row=1, column=0, sticky="w", pady=3)
        self.themes = translated(ds4_theme.THEMES)
        self.a11y_theme = tk.StringVar(value=self.themes.get(self.cfg.get("tema"), self.themes["auto"]))
        ttk.Combobox(box, textvariable=self.a11y_theme, values=list(self.themes.values()), state="readonly",
                     width=38).grid(row=1, column=1, sticky="w", padx=(6, 0), pady=3)
        ttk.Label(box, text=t("Los temas oscuros usan grises suaves en vez de negro y blanco puros, para cansar "
                              "menos la vista. El cálido además quita casi toda la luz azul. Alto contraste tiene prioridad."),
                  foreground=C["hint"], wraplength=520, justify="left").grid(row=2, column=0, columnspan=2,
                                                                             sticky="w", pady=(0, 6))
        self.a11y_contrast = tk.BooleanVar(value=bool(self.cfg["alto_contraste"]))
        ttk.Checkbutton(box, text=t("Alto contraste (fondo negro, texto blanco, bordes amarillos)"),
                        variable=self.a11y_contrast).grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.a11y_cb = tk.BooleanVar(value=bool(self.cfg["daltonismo"]))
        ttk.Checkbutton(box, text=t("Colores para daltonismo (azul y naranja en lugar de verde y rojo)"),
                        variable=self.a11y_cb).grid(row=4, column=0, columnspan=2, sticky="w", pady=(2, 0))
        ttk.Label(box, text=t("Al cambiar estas opciones la ventana se vuelve a abrir. También se aplican al "
                              "cartel en pantalla."), foreground=C["hint"], wraplength=520, justify="left").grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(8, 0))

        def changed(*_):
            size = int(self.a11y_size.get().split()[0])
            new = {"tamano_texto": size, "alto_contraste": bool(self.a11y_contrast.get()),
                   "daltonismo": bool(self.a11y_cb.get()),
                   "tema": next((k for k, v in self.themes.items() if v == self.a11y_theme.get()), "auto")}
            if all(self.cfg.get(k) == v for k, v in new.items()):
                return
            self.cfg.update(new)
            self.reopen()

        for var in (self.a11y_size, self.a11y_contrast, self.a11y_cb, self.a11y_theme):
            var.trace_add("write", changed)

    def reopen(self):
        """Guardar y volver a abrir la ventana (para idioma y accesibilidad, que se arman al crearla)."""
        if self._pending:
            self.root.after_cancel(self._pending)
            self.apply()
        conf.save(self.cfg)
        args = [sys.executable] + ([] if getattr(sys, "frozen", False) else [os.path.abspath(__file__)])
        if getattr(sys, "frozen", False):
            args.append("settings")
        args.append(REOPEN_ARG)                       # la nueva espera a que esta se cierre (una sola ventana)
        subprocess.Popen(args, cwd=HERE, creationflags=CREATE_NO_WINDOW)
        self.close()

    # Ayuda
    def build_about(self, tab):
        import ds4_version as v
        tab.columnconfigure(0, weight=1)
        ttk.Label(tab, text="DS4 Wireless Audio", font=("Segoe UI", 16, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(tab, text=t("Versión {v}", v=v.VERSION) + "   ·   " +
                  t("Última modificación: {fecha}", fecha=v.last_modified().isoformat()),
                  foreground=C["muted"]).grid(row=1, column=0, sticky="w", pady=(0, 10))
        wrap = 620
        ttk.Label(tab, text=t("Usa el parlante, el jack de audífonos y el micrófono del DualShock 4 por Bluetooth "
                              "en Windows, como en una PS4."), wraplength=wrap).grid(row=2, column=0, sticky="w")
        made = ttk.Frame(tab)
        made.grid(row=3, column=0, sticky="w", pady=(10, 4))
        ttk.Label(made, text=t("Hecho por {autor} con la ayuda de Claude, una inteligencia artificial de Anthropic.",
                               autor=v.AUTHOR), wraplength=wrap, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        ttk.Label(made, text=t("Código libre bajo la licencia MIT: puedes usarlo, cambiarlo y compartirlo, "
                               "manteniendo el nombre del autor."), wraplength=wrap).pack(anchor="w", pady=(2, 0))
        req = ttk.Frame(tab)                 # requisitos: el audio solo funciona bien con DS4 originales
        req.grid(row=4, column=0, sticky="w", pady=(4, 0))
        ttk.Label(req, text=t("Requisitos"), font=("Segoe UI", 9, "bold")).pack(anchor="w")
        for line in (t("Windows 10 u 11 de 64 bits, con Bluetooth."),
                     t("Un DualShock 4 original de Sony (v1 o v2), conectado por Bluetooth."),
                     t("VB-Cable (lo instala el instalador si falta)."),
                     t("Para el micrófono: audífonos con micrófono de 3,5 mm de 4 polos, enchufados al control.")):
            ttk.Label(req, text="•  " + line, wraplength=wrap).pack(anchor="w", padx=(8, 0))
        ttk.Label(req, text="⚠ " + t("Solo se da soporte a controles originales: con controles no originales "
                                     "(copias) el audio y el micrófono pueden no funcionar."),
                  foreground=C["warn"], wraplength=wrap).pack(anchor="w", pady=(4, 0))
        tip = ttk.Frame(tab)
        tip.grid(row=5, column=0, sticky="w", pady=(10, 10))
        if v.DONATE_URL:                     # donaciones: botón que abre PayPal, y el QR para el celular
            import webbrowser
            import ds4_images
            left = ttk.Frame(tip)
            left.pack(side="left", anchor="n")
            ttk.Label(left, text=t("¿Te sirvió? Puedes apoyar el proyecto con una donación:"), wraplength=330).pack(
                anchor="w")
            ttk.Button(left, text="💙 " + t("Donar con PayPal"),
                       command=lambda: webbrowser.open(v.DONATE_URL)).pack(anchor="w", pady=(6, 0))
            try:
                qr = tk.PhotoImage(file=os.path.join(ds4_images.IMG, v.DONATE_QR))
            except (tk.TclError, OSError):
                qr = None
            if qr:
                right = ttk.Frame(tip)
                right.pack(side="left", anchor="n", padx=(24, 0))
                ttk.Label(right, text=t("O escanea el código con tu celular:"), foreground=C["muted"]).pack(anchor="w")
                pic = tk.Label(right, image=qr, borderwidth=0, cursor="hand2")
                pic.pack(anchor="w", pady=(4, 0))
                pic.bind("<Button-1>", lambda e: webbrowser.open(v.DONATE_URL))
                pic.image = qr
        # Contacto: errores y sugerencias por correo
        contact = ttk.Frame(tab)
        contact.grid(row=6, column=0, sticky="w", pady=(0, 14))
        ttk.Label(contact, text=t("¿Encontraste un error o tienes una sugerencia? Escribe a:")).pack(side="left")
        mail = ttk.Label(contact, text=v.CONTACT_EMAIL, foreground=C["accent"], cursor="hand2",
                         font=("Segoe UI", 9, "underline"))
        mail.pack(side="left", padx=(6, 0))

        def write_mail(_e=None):
            import urllib.parse
            import webbrowser
            webbrowser.open(f"mailto:{v.CONTACT_EMAIL}?subject=" +
                            urllib.parse.quote(f"DS4 Wireless Audio {v.VERSION}"))
        mail.bind("<Button-1>", write_mail)
        Tooltip(mail, t("Abre tu programa de correo. Si mandas un error, cuenta qué pasó y adjunta el registro "
                        "(clic derecho en el ícono > Ver registro)."))

        def copy_mail():
            self.root.clipboard_clear()
            self.root.clipboard_append(v.CONTACT_EMAIL)
            copied.config(text=t("Copiado."))
            self.root.after(2000, lambda: copied.config(text=""))
        ttk.Button(contact, text=t("Copiar"), command=copy_mail).pack(side="left", padx=(8, 0))
        copied = ttk.Label(contact, text="", foreground=C["muted"])
        copied.pack(side="left", padx=(6, 0))
        ttk.Label(tab, text=t("Componentes de terceros:")).grid(row=7, column=0, sticky="w")
        ttk.Label(tab, text="•  VB-Audio Virtual Cable (VB-Audio Software)\n•  FFmpeg (LGPL / GPL)\n"
                            "•  Python, NumPy, soundcard, pystray, Pillow",
                  foreground=C["muted"], justify="left").grid(row=8, column=0, sticky="w", padx=(8, 0), pady=(2, 14))
        ttk.Label(tab, text=t("DualShock y PlayStation son marcas de Sony Interactive Entertainment. "
                              "Este programa no está afiliado a Sony."),
                  foreground=C["muted"], wraplength=wrap).grid(row=9, column=0, sticky="w")

    def build_help(self, tab):
        from ds4_help import FAQ
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(1, weight=1)
        ttk.Label(tab, text=t("Preguntas frecuentes"), font=("Segoe UI", 10, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        self.faq = [(t(q), [t(s) for s in steps]) for q, steps in FAQ]
        lb = tk.Listbox(tab, activestyle="none", exportselection=False, width=44, height=14, relief="solid",
                        borderwidth=1,
                        font=("Segoe UI", 9), selectbackground=C["accent"], selectforeground="#000000" if C["bg"] else "#ffffff",
                        bg=C["field_bg"], fg=C["fg"], highlightthickness=0)
        for q, _ in self.faq:
            lb.insert("end", "  " + q)
        lb.grid(row=1, column=0, sticky="nsw", padx=(0, 8))
        from ds4_i18n import language
        no_spaces = language() in ("ja", "zh", "th")     # sin espacios entre palabras: cortar por carácter
        box = tk.Text(tab, wrap="char" if no_spaces else "word", width=40, height=14, relief="solid", borderwidth=1,
                      padx=10, pady=8,
                      font=("Segoe UI", 9), cursor="arrow", spacing1=2, spacing3=6, bg=C["field_bg"], fg=C["fg"])
        box.grid(row=1, column=1, sticky="nsew")
        box.tag_configure("title", font=("Segoe UI", 10, "bold"), spacing3=8)
        box.tag_configure("num", font=("Segoe UI", 9, "bold"), foreground=C["accent"])
        box.tag_configure("step", lmargin1=0, lmargin2=22)
        self.help_list, self.help_box = lb, box

        def show(_=None):
            sel = lb.curselection()
            box.config(state="normal")
            box.delete("1.0", "end")
            if not sel:
                box.insert("end", t("Elige una pregunta para ver los pasos."))
            else:
                q, steps = self.faq[sel[0]]
                box.insert("end", q + "\n", "title")
                for i, s in enumerate(steps, 1):
                    box.insert("end", f"{i}.  ", ("num", "step"))
                    box.insert("end", s + "\n", "step")
            box.config(state="disabled")

        lb.bind("<<ListboxSelect>>", show)
        lb.selection_set(0)
        show()

    # Controles
    def combo(self, parent, row, label, options, value, tip=None):
        options = translated(options)
        lab = ttk.Label(parent, text=label)
        lab.grid(row=row, column=0, sticky="w", pady=3)
        if tip:
            self.info(parent, row, lab, tip)
        var = tk.StringVar(value=options.get(value, next(iter(options.values()))))
        cb = ttk.Combobox(parent, textvariable=var, values=list(options.values()), state="readonly", width=42)
        cb.grid(row=row, column=1, columnspan=2, sticky="w", pady=3)
        var.options = options
        var.box = cb
        return var

    def preset_key(self):
        return next((k for k, v in self.presets.items() if v == self.m_preset.get()), "personalizado")

    def show_preset(self):
        """Con un perfil predefinido se ocultan las opciones detalladas (solo queda la velocidad)."""
        key = self.preset_key()
        self.m_preset_info.config(text=t(PRESET_INFO[key]))
        if key == "personalizado":
            self.m_adv.grid()
            self.m_buttons.grid()
        else:
            self.m_adv.grid_remove()
            self.m_buttons.grid_remove()

    def on_preset(self):
        key = self.preset_key()
        if key != "personalizado":              # aplicar el perfil (lo de "Personalizado" queda como está)
            p = PRESETS[key]
            self.m_stick.set(self.sticks[p["stick"]])
            self.m_wheel.set(self.sticks[p["rueda"]])
            self.m_panel.set(p["panel"])
            for k, var in self.m_map.items():
                var.set(self.actions.get(p["botones"].get(k, "(nada)"), t("(nada)")))
        self.show_preset()

    def info(self, parent, row, label, tip):
        """Explicación de una opción: al pasar el mouse por su nombre, o con clic en el ⓘ (al final de la fila)."""
        Tooltip(label, tip)
        mark = ttk.Label(parent, text="ⓘ", foreground=C["accent"], cursor="question_arrow")
        mark.grid(row=row, column=3, sticky="w", padx=(6, 0))
        Tooltip(mark, tip, click=True)

    def page(self, title, padding=(8, 6)):
        """Pestaña con barra para bajar: con letra grande, lo que no entra se ve deslizando (no se pierde)."""
        bg = C["bg"] or ttk.Style().lookup("TFrame", "background")
        outer = ttk.Frame(self.tabs)
        outer.rowconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)
        canvas = tk.Canvas(outer, highlightthickness=0, borderwidth=0, bg=bg)
        canvas.grid(row=0, column=0, sticky="nsew")
        bar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=bar.set)
        inner = ttk.Frame(canvas, padding=padding)
        item = canvas.create_window(0, 0, window=inner, anchor="nw")

        def fit(_event=None):
            canvas.itemconfigure(item, width=max(canvas.winfo_width(), inner.winfo_reqwidth()))
            canvas.configure(scrollregion=(0, 0, inner.winfo_reqwidth(), inner.winfo_reqheight()))
            if inner.winfo_reqheight() > canvas.winfo_height() + 2:
                bar.grid(row=0, column=1, sticky="ns")
            else:
                bar.grid_remove()
                canvas.yview_moveto(0)
        inner.bind("<Configure>", fit)
        canvas.bind("<Configure>", fit)
        inner.outer, inner.canvas = outer, canvas
        self.tabs.add(outer, text="  " + title + "  ")
        self.pages.append(inner)
        return inner

    def wheel(self, event, lists=False):
        """Rueda del mouse: baja la pestaña abierta si tiene más contenido del que se ve."""
        page = next((p for p in self.pages if str(p.outer) == self.tabs.select()), None)
        if page is None or not str(event.widget).startswith(str(page.outer)):
            return
        if isinstance(event.widget, (ttk.Combobox, ttk.Scale, tk.Listbox, tk.Text)) and not lists:
            return
        if page.winfo_reqheight() > page.canvas.winfo_height() + 2:
            page.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")

    def size_pages(self):
        """Tamaño inicial de cada pestaña: el de su contenido (la ventana después se limita a la pantalla)."""
        for p in self.pages:
            p.update_idletasks()
            p.canvas.configure(width=p.winfo_reqwidth(), height=p.winfo_reqheight())

    def scale(self, parent, row, label, lo, hi, value, suffix="", tip=None):
        lab = ttk.Label(parent, text=label)
        lab.grid(row=row, column=0, sticky="w", pady=3)
        if tip:
            self.info(parent, row, lab, tip)
        var = tk.IntVar(value=int(value))
        txt = ttk.Label(parent, width=6)
        ttk.Scale(parent, from_=lo, to=hi, orient="horizontal", length=220, variable=var,
                  command=lambda v: var.set(round(float(v)))).grid(row=row, column=1, sticky="w", pady=3)
        var.trace_add("write", lambda *_: txt.config(text=f"{var.get()}{suffix}"))
        txt.config(text=f"{var.get()}{suffix}")
        txt.grid(row=row, column=2, sticky="w")
        return var

    def color(self, parent, row, label, value, tip=None):
        lab = ttk.Label(parent, text=label)
        lab.grid(row=row, column=0, sticky="w", pady=3)
        if tip:
            self.info(parent, row, lab, tip)
        var = tk.StringVar(value=value)
        swatch = tk.Label(parent, width=4, bg="#" + value, relief="groove")
        swatch.grid(row=row, column=1, sticky="w", pady=3)

        def pick():
            rgb, hexcode = colorchooser.askcolor(color="#" + var.get(), parent=self.root, title=label)
            if hexcode:
                var.set(hexcode.lstrip("#").upper())
                swatch.config(bg=hexcode)

        ttk.Button(parent, text=t("Elegir…"), command=pick).grid(row=row, column=1, sticky="w", padx=(44, 0))
        var.swatch = swatch
        return var

    @staticmethod
    def key_of(var):
        return next((k for k, v in var.options.items() if v == var.get()), next(iter(var.options)))

    # Acciones
    def reset(self):
        self.load_values(dict(conf.DEFAULTS, entrada=self.input_value(), juegos=self.games))   # la lista no se borra
    def collect(self):
        return {
            **self.cfg,                      # claves sin control en la ventana (p. ej. nombre_salida)
            "modo": self.key_of(self.mode),
            "calidad_multi": self.key_of(self.bt_quality),
            "perfil_parlante": self.key_of(self.spk_preset),
            "perfil_audifonos": self.key_of(self.hp_preset),
            "volumen_parlante": int(self.spk_vol.get()),
            "volumen_audifonos": int(self.hp_vol.get()),
            "ganancia": round(self.gain.get() / 100, 2),
            "color_parlante": self.spk_color.get(),
            "color_audifonos": self.hp_color.get(),
            "brillo": int(self.bright.get()),
            "luz_patron": self.key_of(self.light_fx),
            "entrada": self.input_value(),
            "ganancia_mic": int(self.mic_gain.get()),
            "apagado_auto": bool(self.idle_on.get()),
            "apagado_min": int(self.idle_min.get() or conf.DEFAULTS["apagado_min"]),
            "notificaciones": bool(self.notif.get()),
            "renombrar_salida": bool(self.rename.get()),
            "overlay": bool(self.overlay.get()),
            "overlay_posicion": next((k for k, v in self.overlay_opts.items() if v == self.overlay_pos.get()),
                                     "arriba_derecha"),
            "silenciar_audio": bool(self.mute_audio.get()),
            "silenciar_mic": bool(self.mute_mic.get()),
            "mic_windows": self.mic_mode.get() != "audio",
            "mic_hifi": self.mic_mode.get() == "hifi",
            "mouse_activo": bool(self.m_on.get()),
            "mouse_stick": self.stick_key(self.m_stick),
            "mouse_rueda": self.stick_key(self.m_wheel),
            "mouse_panel": bool(self.m_panel.get()),
            "mouse_velocidad": int(self.m_speed.get()),
            "mouse_botones": {k: self.action_key(v.get()) for k, v in self.m_map.items()
                              if self.action_key(v.get()) != "(nada)"},
            "mover_audio_apps": bool(self.move_apps.get()),
            "perfiles_juego": bool(self.g_on.get()),
            "multi_activo": bool(self.mx_on.get()),
            "multi_modo": self.mx_mode.get(),
            "control_audio": self.mx_choice,
            "color_control2": self.mx_color.get(),
            "juegos": [dict(g) for g in self.games],
            "xbox_activo": bool(self.x_on.get()),
            "xbox_vibracion": bool(self.x_rumble.get()),
            "xbox_panel": bool(self.x_panel.get()),
            "atajos": {k: list(v) for k, v in self.shortcuts.items()},
            "atajos_pausa": time.time() + 12 if self.capture else 0,
        }

    def refresh_mutes(self):
        a, m = self.mute_audio.get(), self.mute_mic.get()
        self.btn_mute_audio.config(text="🔇 " + t("Activar audio") if a else "🔊 " + t("Silenciar audio"))
        self.btn_mute_mic.config(text="🎤 " + (t("Activar micrófono") if m else t("Silenciar micrófono")))
        if hasattr(self, "mictest"):
            self.mictest.set_muted(m)

    def stick_key(self, var):
        return next((k for k, v in self.sticks.items() if v == var.get()), "ninguno")

    def action_key(self, shown):
        return next((k for k, v in self.actions.items() if v == shown), "(nada)")

    def mic_mode_changed(self):
        """Al cambiar de modo, el sonido que va al control vuelve a ser el de Windows (lo que casi siempre se quiere)."""
        self.input.set(self.input_shown(conf.DEFAULTS["entrada"]))
        self.refresh_input()

    def refresh_input(self):
        """«Audio y micrófono» siempre manda el sonido de Windows: ahí la lista no se puede cambiar (antes se podía
        elegir otra entrada y no hacía nada)."""
        mic = self.mic_mode.get() == "mic"
        if mic:
            self.input.set(self.input_shown(conf.DEFAULTS["entrada"]))
        self.input_box.config(state="disabled" if mic else self.input_state)
        note = t("«Audio de Windows» manda al control todo lo que suena en el PC: juegos, música, videos y Discord. "
                 "Otro dispositivo manda solo lo que entra por él (por ejemplo, un micrófono), no el sonido del PC.")
        if mic:
            note += "\n" + t("Con «Audio y micrófono» (pestaña Micrófono) siempre se usa «Audio de Windows».")
        self.input_note.config(text=note)

    def input_shown(self, saved):
        """Texto de la lista para lo guardado (que puede ser solo el comienzo del nombre, p. ej. 'CABLE Output')."""
        real = next((n for n in self.inputs.values() if saved.lower() in n.lower()), saved)
        return shown_input(real)

    def input_value(self):
        """Conserva el texto guardado si sigue apuntando al mismo dispositivo (p. ej. 'CABLE Output')."""
        shown = self.input.get()
        chosen = self.inputs.get(shown, shown) or conf.DEFAULTS["entrada"]
        saved = self.cfg["entrada"]
        return saved if saved and saved.lower() in chosen.lower() else chosen

    def schedule_apply(self):
        # Como mucho cada 80 ms, también mientras se arrastra un control (antes se esperaba a soltarlo y el
        # volumen cambiaba de golpe al final). apply() lee los valores al momento de correr: guarda el último.
        if not self._pending:
            self._pending = self.root.after(80, self.apply)

    def apply(self, force=False):
        self._pending = None
        try:
            cfg = self.collect()
        except (tk.TclError, ValueError):
            return
        if cfg == self.cfg and not force:
            return
        restart = any(cfg[k] != self.cfg[k] for k in ("modo", "perfil_parlante", "perfil_audifonos", "entrada",
                                                      "calidad_multi",
                                                      "multi_activo", "multi_modo", "control_audio"))
        if cfg["renombrar_salida"] != self.cfg["renombrar_salida"]:
            import ds4_devname
            ds4_devname.apply(cfg)
        try:
            conf.save(cfg)
        except OSError as exc:
            self.note.config(text=t("No se pudo guardar: {e}", e=exc), foreground=C["error"])
            return
        self.cfg = cfg
        self._my_mtime = conf.mtime()
        self.note.config(text=t("Aplicando el nuevo formato (el audio se corta un segundo)...") if restart
                         else t("Aplicado."), foreground=C["muted"])

    # Guardar y cargar .sds4
    SDS4_EXTRAS = ("tema", "tamano_texto", "alto_contraste", "daltonismo", "idioma", "nombre_salida")   # sin control
    SDS4_REOPEN = ("tema", "tamano_texto", "alto_contraste", "daltonismo", "idioma")    # se arman al abrir

    def sds4_types(self):
        return [(t("Configuración DS4 (*.sds4)"), "*.sds4"), (t("Todos los archivos"), "*.*")]

    def save_config_file(self):
        import ds4_sds4
        from tkinter import filedialog
        path = filedialog.asksaveasfilename(parent=self.root, title=t("Guardar configuración…"),
                                            defaultextension=ds4_sds4.EXTENSION, filetypes=self.sds4_types(),
                                            initialfile=t("mi-configuracion") + ds4_sds4.EXTENSION)
        if not path:
            return
        try:
            ds4_sds4.save(path, self.collect())
        except (OSError, tk.TclError, ValueError) as exc:
            self.sv_note.config(text=t("No se pudo guardar: {e}", e=exc), foreground=C["error"])
            return
        self.sv_note.config(text=t("Configuración guardada en {archivo}.", archivo=os.path.basename(path)),
                            foreground=C["muted"])

    def load_config_file(self):
        import ds4_sds4
        from tkinter import filedialog
        path = filedialog.askopenfilename(parent=self.root, title=t("Cargar configuración…"),
                                          filetypes=self.sds4_types())
        if not path:
            return
        try:
            good, skipped = ds4_sds4.load(path)
        except ds4_sds4.SDS4Error:
            messagebox.showerror(t("Cargar configuración…"), t("Ese archivo no es una configuración .sds4 que esta "
                                                               "versión de la app pueda cargar."), parent=self.root)
            return
        if not good:
            messagebox.showerror(t("Cargar configuración…"), t("El archivo no tiene opciones que se puedan usar."),
                                 parent=self.root)
            return
        if not messagebox.askokcancel(t("Cargar configuración…"), t(
                "Tus opciones actuales se reemplazan por las de «{archivo}». Puedes volver atrás con «Deshacer "
                "cambios» mientras la ventana siga abierta.", archivo=os.path.basename(path)), parent=self.root):
            return
        reopen = any(k in good and good[k] != self.cfg.get(k) for k in self.SDS4_REOPEN)
        self.cfg.update({k: good[k] for k in self.SDS4_EXTRAS if k in good})
        if "atajos" in good:
            self.shortcuts = {k: list(good["atajos"].get(k, v)) for k, v in conf.DEFAULT_SHORTCUTS.items()}
            self.refresh_shortcuts()
        merged = dict(self.collect(), **{k: v for k, v in good.items() if k != "atajos"})
        self.load_values(merged)
        if self._pending:
            self.root.after_cancel(self._pending)
        self.apply(force=True)
        msg = t("Configuración cargada.")
        if skipped:
            msg += " " + t("Se ignoraron {n} opciones que no se reconocieron.", n=len(skipped))
        self.sv_note.config(text=msg, foreground=C["muted"])
        if reopen:
            self.reopen()

    def change_language(self):
        """Guardar el idioma y volver a abrir la ventana con los textos nuevos."""
        code = next((k for k, v in self.langs.items() if v == self.lang.get()), "auto")
        if code == self.cfg.get("idioma", "auto"):
            return
        self.cfg["idioma"] = code
        self.reopen()

    def apply_startup(self):
        try:
            set_startup(self.startup.get())
        except OSError as exc:
            messagebox.showerror("DS4 Wireless Audio", t("No se pudo cambiar el inicio con Windows:") + f"\n{exc}")

    def load_values(self, d):
        self.mode.set(self.mode.options.get(d["modo"], self.mode.options["auto"]))
        self.bt_quality.set(self.bt_quality.options.get(d["calidad_multi"], self.bt_quality.options["igual"]))
        self.spk_preset.set(self.spk_preset.options[d["perfil_parlante"]])
        self.hp_preset.set(self.hp_preset.options[d["perfil_audifonos"]])
        self.spk_vol.set(d["volumen_parlante"])
        self.hp_vol.set(d["volumen_audifonos"])
        self.bright.set(d["brillo"])
        self.light_fx.set(self.light_fx.options.get(d["luz_patron"], self.light_fx.options["fijo"]))
        self.gain.set(round(d["ganancia"] * 100))
        for var, key in ((self.spk_color, "color_parlante"), (self.hp_color, "color_audifonos")):
            var.set(d[key])
            var.swatch.config(bg="#" + d[key])
        self.input.set(self.input_shown(d["entrada"]))
        self.mic_gain.set(d["ganancia_mic"])
        self.idle_on.set(bool(d["apagado_auto"]))
        self.mic_mode.set(mic_mode_of(d))
        self.idle_min.set(str(d["apagado_min"]))
        self.notif.set(bool(d["notificaciones"]))
        self.rename.set(bool(d["renombrar_salida"]))
        self.overlay.set(bool(d["overlay"]))
        self.overlay_pos.set(self.overlay_opts.get(d["overlay_posicion"], self.overlay_opts["arriba_derecha"]))
        self.mute_audio.set(bool(d["silenciar_audio"]))
        self.mute_mic.set(bool(d["silenciar_mic"]))
        self.m_on.set(bool(d["mouse_activo"]))
        self.m_stick.set(self.sticks.get(d["mouse_stick"], self.sticks["derecho"]))
        self.m_wheel.set(self.sticks.get(d["mouse_rueda"], self.sticks["izquierdo"]))
        self.m_panel.set(bool(d["mouse_panel"]))
        self.m_speed.set(d["mouse_velocidad"])
        mapping = d["mouse_botones"] if isinstance(d["mouse_botones"], dict) else DEFAULT_MAP
        for k, var in self.m_map.items():
            var.set(self.actions.get(mapping.get(k, "(nada)"), t("(nada)")))
        self.m_preset.set(self.presets[preset_of(dict(d, mouse_botones=mapping))])
        self.move_apps.set(bool(d["mover_audio_apps"]))
        self.g_on.set(bool(d["perfiles_juego"]))
        self.mx_on.set(bool(d["multi_activo"]))
        self.mx_mode.set(d["multi_modo"])
        self.mx_color.set(d["color_control2"])
        self.mx_choice = d.get("control_audio", "")
        self.mx_color.swatch.config(bg="#" + d["color_control2"])
        self.games = [dict(g) for g in (d.get("juegos") or [])]
        self.refresh_games()
        self.x_on.set(bool(d["xbox_activo"]))
        self.x_rumble.set(bool(d["xbox_vibracion"]))
        self.x_panel.set(bool(d["xbox_panel"]))

    def undo(self):
        self.load_values(self.original)

    # Prueba de micrófono
    @staticmethod
    def db_to_x(db):
        return round((max(METER_MIN_DB, min(0, db)) - METER_MIN_DB) / -METER_MIN_DB * METER_W)

    def toggle_listen(self):
        m = self.mictest
        if m.active:
            if m.recording:
                self.toggle_rec()
            m.stop()
        else:
            m.start()
        self.refresh_buttons()

    def toggle_rec(self):
        m = self.mictest
        if m.recording:
            m.stop_recording()
        else:
            m.start_recording()
        self.refresh_buttons()

    def toggle_play(self):
        m = self.mictest
        if m.playing:
            m.stop_playback()
        else:
            if m.recording:
                m.stop_recording()
            m.play(self.refresh_buttons)
        self.refresh_buttons()

    def refresh_buttons(self):
        m = self.mictest
        self.btn_listen.config(text=t("Detener prueba") if m.active else t("Probar micrófono"))
        self.btn_rec.config(text="■ " + t("Detener") if m.recording else "● " + t("Grabar"))
        has_take = m.take is not None and len(m.take) > 0
        self.btn_play.config(text="■ " + t("Detener") if m.playing else "▶ " + t("Reproducir"),
                             state="normal" if has_take or m.playing else "disabled")

    def show_battery(self, b):
        """Visor de batería de arriba: dibujo con el nivel, porcentaje y si está cargando."""
        key = (b["pct"], bool(b["cargando"])) if b else None
        if key == self._batt_shown:
            return
        self._batt_shown = key
        if not b:
            self.batt_box.pack_forget()
            return
        pct, charging = key
        color = (C["ok"] if charging or pct > 20 else C["warn"] if pct > conf.LOW_BATTERY_PCT else C["error"])
        c = self.batt_icon
        c.delete("all")
        c.create_rectangle(1, 1, 25, 13, outline=C["fg"], width=1)
        c.create_rectangle(26, 4, 29, 10, fill=C["fg"], outline="")
        c.create_rectangle(3, 3, 3 + round(21 * max(pct, 5) / 100), 11, fill=color, outline="")
        text = (t("Batería: {pct} % (cargando)", pct=pct) if charging else t("Batería: {pct} %", pct=pct))
        if conf.battery_low(b):
            text += "  —  " + t("¡Cárgalo pronto!")
        self.batt_label.config(text=text, foreground=color if conf.battery_low(b) else C["muted"])
        self.batt_box.pack(side="left")

    def show_battery2(self, b):
        """Batería del segundo control, al lado de la del primero (solo con 2 controles)."""
        key = (b["pct"], bool(b["cargando"])) if b else None
        if key == self._batt2_shown:
            return
        self._batt2_shown = key
        if not b:
            self.batt2_label.pack_forget()
            return
        pct, charging = key
        text = "  ·  " + t("Control 2: {pct} %", pct=pct) + (" ⚡" if charging else "")
        low = conf.battery_low(b)
        self.batt2_label.config(text=text + ("  —  " + t("¡Cárgalo pronto!") if low else ""),
                                foreground=C["error"] if low else C["muted"])
        self.batt2_label.pack(side="left")

    def show_fx_warning(self):
        fx = self.key_of(self.light_fx) != "fijo"
        self.fx_warn.config(text=("⚠ " + t("Los efectos de luz le piden más trabajo al control: pueden gastar más "
                                          "batería, causar cortes en el audio y exigir más al hardware de la luz. "
                                          "Úsalos bajo tu responsabilidad.")) if fx else "")

    def show_two_controllers(self):
        """Se conectó o desconectó un control: activar o bloquear las opciones para 2 controles."""
        self.show_bt_warning()
        self.show_multi_enabled()

    def show_bt_warning(self):
        many = self._ds4_count >= 2
        same = self.key_of(self.bt_quality) == "igual"
        self.bt_quality.box.config(state="readonly" if many else "disabled")
        if many:
            self.bt_warn.config(text=("⚠ " + t("Hay {n} controles conectados: si el audio se corta, elige arriba una "
                                              "calidad más liviana.", n=self._ds4_count)) if same else "",
                                foreground=C["warn"])
        else:
            self.bt_warn.config(text=t("Se puede elegir cuando hay 2 controles conectados."), foreground=C["hint"])

    def status_now(self):
        """Volver a mirar si el DS4 está conectado (en segundo plano: buscarlo tarda un poco)."""
        self._next_status = time.monotonic() + 2

        def look():
            n = controller_count()
            self._status_text = controller_status(n)
            if n is not None and n != self._ds4_count:
                self._ds4_count = n
                self.root.after(0, self.show_two_controllers)
        threading.Thread(target=look, daemon=True).start()

    def minimized(self, event):
        """Minimizar = esconder la ventana: queda solo el ícono junto al reloj (doble clic la vuelve a mostrar)."""
        if event.widget is self.root and self.root.state() == "iconic":
            self.root.withdraw()

    def check_show_request(self):
        """Otra parte del programa pidió mostrar la ventana (doble clic en el ícono, otro acceso directo)."""
        try:
            stamp = os.path.getmtime(SHOW_PATH)
        except OSError:
            return
        if stamp > self._shown_at:
            self._shown_at = stamp
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()

    def tick(self):
        """Refresca la barra (cada 40 ms): sube rápido, baja suave, con marca de pico de 1.5 s."""
        if time.monotonic() >= self._next_show_check:
            self._next_show_check = time.monotonic() + 0.3
            self.check_show_request()
        m = self.mictest
        if time.monotonic() >= self._next_status:        # estado del control arriba, siempre al día
            self.status_now()
        if time.monotonic() >= self._next_batt:
            self._next_batt = time.monotonic() + 1.0
            self.show_battery(conf.battery())
            self.show_battery2(conf.battery(2))
            self.show_xbox()
            self.show_game_status()
        if self._status_text is not None:
            if self._status_text != self.status.cget("text"):
                self.status.config(text=self._status_text)
            self._status_text = None
        if time.monotonic() >= self._next_ext_check:      # ¿alguien más cambió el modo mouse (PS + Options)?
            self._next_ext_check = time.monotonic() + 0.5
            mt = conf.mtime()
            if mt != self._my_mtime and not self._pending:
                self._my_mtime = mt
                ext_cfg = conf.load()            # cambios desde la bandeja o con PS + Options
                for key, var in (("mouse_activo", self.m_on), ("xbox_activo", self.x_on),
                                 ("xbox_vibracion", self.x_rumble),
                                 ("silenciar_audio", self.mute_audio),
                                 ("silenciar_mic", self.mute_mic)):
                    if bool(ext_cfg[key]) != bool(var.get()):
                        self.cfg[key] = ext_cfg[key]
                        var.set(ext_cfg[key])
                if mic_mode_of(ext_cfg) != self.mic_mode.get():     # cambiado desde el menú del ícono
                    self.cfg["mic_windows"], self.cfg["mic_hifi"] = ext_cfg["mic_windows"], ext_cfg["mic_hifi"]
                    self.cfg["entrada"] = ext_cfg["entrada"]
                    self.mic_mode.set(mic_mode_of(ext_cfg))
                for key in ("volumen_cambio", "volumen_tope"):       # sin control en la ventana: no pisarlos
                    self.cfg[key] = ext_cfg[key]
                for key, var in (("volumen_parlante", self.spk_vol), ("volumen_audifonos", self.hp_vol)):
                    if int(ext_cfg[key]) != int(var.get()):          # subido o bajado con el control
                        self.cfg[key] = ext_cfg[key]
                        var.set(int(ext_cfg[key]))
        peak, m.peak = m.peak, 0.0
        now = time.monotonic()
        level = peak if m.active else 0.0
        self.meter_level = max(level, self.meter_level * 0.80)
        if self.meter_level >= self.meter_hold or now - self.meter_hold_t > 1.5:
            self.meter_hold, self.meter_hold_t = self.meter_level, now
        db = 20 * math.log10(self.meter_level) if self.meter_level > 1e-5 else METER_MIN_DB
        x = self.db_to_x(db)
        color = C["meter_clip"] if db > -3 else C["meter_mid"] if db > -12 else C["meter_ok"]
        self.meter.coords(self.meter_bar, 0, 0, x, 20)
        self.meter.itemconfig(self.meter_bar, fill=color)
        hold_db = 20 * math.log10(self.meter_hold) if self.meter_hold > 1e-5 else METER_MIN_DB
        hx = self.db_to_x(hold_db)
        self.meter.coords(self.meter_peak, hx, 0, hx, 20)
        self.meter_db.config(text=(f"{db:.0f} dB" + (" ⚠" if db > -3 else "")) if m.active and db > METER_MIN_DB else "")

        if m.recording:
            secs = m.rec_len / MIC_RATE
            if secs >= REC_MAX_S:
                self.toggle_rec()
            self.rec_time.config(text=f"● {int(secs) // 60}:{int(secs) % 60:02d} / {REC_MAX_S // 60}:00")
        elif m.playing and m.take is not None:
            a, b = m.play_pos / MIC_RATE, len(m.take) / MIC_RATE
            self.rec_time.config(text=f"▶ {int(a) // 60}:{int(a) % 60:02d} / {int(b) // 60}:{int(b) % 60:02d}")
        elif m.take is not None:
            b = len(m.take) / MIC_RATE
            self.rec_time.config(text=t("Grabado {tiempo}", tiempo=f"{int(b) // 60}:{int(b) % 60:02d}"))
        text, color = m.state_text()
        self.mic_note.config(text=text, foreground=color)
        self.controller_tick()
        self.root.after(40, self.tick)

    # Prueba del control
    def draw_pad(self):
        import ds4_images
        size, box = ds4_images.size_for("ds4.png", PHOTO_W), ds4_images.crop_box("ds4.png")
        img = ds4_images.photo("ds4.png", PHOTO_W) if size and box else None
        self.pad_photo = None
        if img:
            self.draw_pad_photo(img, size, box)
            return
        c, it = self.pad, {}
        body = C["pad_body"]
        c.create_oval(20, 60, 150, 205, fill=body, outline="")
        c.create_oval(290, 60, 420, 205, fill=body, outline="")
        c.create_rectangle(80, 40, 360, 160, fill=body, outline="")

        def box(name, x0, y0, x1, y1, label=None):
            it[name] = c.create_rectangle(x0, y0, x1, y1, fill=OFF, outline=EDGE)
            if label:
                c.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=label, font=("Segoe UI", -9), fill=C["pad_text"])

        for side, x in (("L", 70), ("R", 330)):          # gatillos (barra) y bumpers
            c.create_rectangle(x, 4, x + 40, 22, fill=OFF, outline=EDGE)
            it[side + "2bar"] = c.create_rectangle(x, 4, x, 22, fill=C["pad_on"], width=0, state="hidden")
            c.create_text(x + 20, 13, text=side + "2", font=("Segoe UI", -9), fill=C["pad_text"])
            box(side + "1", x, 26, x + 40, 36, side + "1")
        for name, (x0, y0) in {"arriba": (97, 66), "abajo": (97, 98), "izquierda": (81, 82),
                               "derecha": (113, 82)}.items():
            box(name, x0, y0, x0 + 16, y0 + 16)
        for name, (x, y, sym) in {"triangulo": (335, 68, "△"), "equis": (335, 112, "✕"), "cuadrado": (313, 90, "□"),
                                  "circulo": (357, 90, "○")}.items():
            it[name] = c.create_oval(x - 10, y - 10, x + 10, y + 10, fill=OFF, outline=EDGE)
            c.create_text(x, y, text=sym, font=("Segoe UI", -12, "bold"), fill=C["pad_text"])
        box("share", 148, 50, 166, 60)
        c.create_text(157, 42, text="Share", font=("Segoe UI", -9), fill=C["pad_text"])
        box("options", 274, 50, 292, 60)
        c.create_text(283, 42, text="Options", font=("Segoe UI", -9), fill=C["pad_text"])
        box("panel", 176, 44, 264, 100, t("panel táctil"))
        it["PS"] = c.create_oval(212, 118, 228, 134, fill=OFF, outline=EDGE)
        c.create_text(220, 142, text="PS", font=("Segoe UI", -9), fill=C["pad_text"])
        for name, cx in (("L3", 165), ("R3", 275)):
            it[name] = c.create_oval(cx - 24, 150 - 24, cx + 24, 150 + 24, fill=OFF, outline=EDGE)
            it[name + "dot"] = c.create_oval(cx - 8, 142, cx + 8, 158, fill=C["pad_dot"], outline="")
        self.pad_items = it

    def draw_pad_photo(self, img, size, box):
        """El control dibujado con la foto: las marcas aparecen sobre cada botón solo mientras se aprieta."""
        c, it = self.pad, {}
        ox = (PAD_W - size[0]) // 2
        sc = size[0] / (box[2] - box[0])
        c.config(height=PHOTO_TOP + size[1])
        c.create_image(ox, PHOTO_TOP, image=img, anchor="nw")

        def xy(x, y):
            return ox + (x - box[0]) * sc, PHOTO_TOP + (y - box[1]) * sc
        self.pad_xy, self.pad_sc = xy, sc
        for name, (shape, x, y, rx, ry) in PHOTO_BUTTONS.items():
            (x0, y0), (x1, y1) = xy(x - rx, y - ry), xy(x + rx, y + ry)
            make = c.create_rectangle if shape == "r" else c.create_oval
            it[name] = make(x0, y0, x1, y1, outline=FACE_COLORS.get(name, C["pad_on"]), width=3, state="hidden")
        for side, x in (("L", 208), ("R", 818)):          # gatillos: barra arriba de cada uno
            cx = xy(x, 0)[0]
            c.create_rectangle(cx - 22, 4, cx + 22, 22, fill=OFF, outline=EDGE)
            it[side + "2bar"] = c.create_rectangle(cx - 22, 4, cx - 22, 22, fill=C["pad_on"], width=0, state="hidden")
            c.create_text(cx, 13, text=side + "2", font=("Segoe UI", -9), fill="#202124")
            it[side + "2x"] = cx - 22
        for name in ("L3", "R3"):                         # punto que sigue al stick
            _, x, y, _, _ = PHOTO_BUTTONS[name]
            cx, cy = xy(x, y)
            it[name + "dot"] = c.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill=C["pad_on"], outline="#202124")
        self.pad_items = it
        self.pad_photo = img

    def update_pad_photo(self, st):
        c, it = self.pad, self.pad_items
        pressed = st["botones"] if st else set()
        for name in PHOTO_BUTTONS:
            c.itemconfig(it[name], state="normal" if name in pressed else "hidden")
        for side in ("L", "R"):
            v = st[side.lower() + "2"] if st else 0
            x0 = it[side + "2x"]
            c.coords(it[side + "2bar"], x0, 4, x0 + 44 * v / 255, 22)
            c.itemconfig(it[side + "2bar"], state="normal" if v > 2 else "hidden")
        reach = 40 * self.pad_sc                       # cuánto se mueve el punto (en la foto, ~el borde del stick)
        for name, kx, ky in (("L3", "lx", "ly"), ("R3", "rx", "ry")):
            _, x, y, _, _ = PHOTO_BUTTONS[name]
            cx, cy = self.pad_xy(x, y)
            dx = (st[kx] - 128) / 128 * reach if st else 0
            dy = (st[ky] - 128) / 128 * reach if st else 0
            c.coords(it[name + "dot"], cx + dx - 5, cy + dy - 5, cx + dx + 5, cy + dy + 5)

    def update_pad(self, st):
        if self.pad_photo:
            self.update_pad_photo(st)
            return
        c, it = self.pad, self.pad_items
        pressed = st["botones"] if st else set()
        for name in ("arriba", "abajo", "izquierda", "derecha", "L1", "R1", "share", "options", "panel", "PS",
                     "triangulo", "circulo", "equis", "cuadrado"):
            on = FACE_COLORS.get(name, C["pad_on"])
            down = name in pressed            # apretado: color y además borde grueso (no solo el color)
            c.itemconfig(it[name], fill=on if down else OFF, outline=C["pad_edge_on"] if down else EDGE,
                         width=C["pad_edge_w"] if down else 1)
        for side, x in (("L", 70), ("R", 330)):
            v = st[side.lower() + "2"] if st else 0
            c.coords(it[side + "2bar"], x, 4, x + 40 * v / 255, 22)
            c.itemconfig(it[side + "2bar"], state="normal" if v > 2 else "hidden")
        for name, cx, kx, ky in (("L3", 165, "lx", "ly"), ("R3", 275, "rx", "ry")):
            c.itemconfig(it[name], fill=C["pad_on"] if name in pressed else OFF,
                         width=C["pad_edge_w"] if name in pressed else 1)
            dx = (st[kx] - 128) / 128 * 16 if st else 0
            dy = (st[ky] - 128) / 128 * 16 if st else 0
            c.coords(it[name + "dot"], cx + dx - 8, 150 + dy - 8, cx + dx + 8, 150 + dy + 8)

    def on_tab(self):
        if self.tabs.select() == str(self.tab_ctl):
            self.ctltest.start()
        else:
            self.ctltest.end()
            self.last_rumble = (0, 0)
            if self.capture:
                self.end_capture("", C["muted"])

    def manual_rumble(self, strong, weak):
        if not self.ctltest.stop:
            self.ctltest.start()
        self.manual, self.manual_until = (strong, weak), time.monotonic() + 0.7

    def controller_tick(self):
        c = self.ctltest
        if not c.stop and self.tabs.select() == str(self.tab_ctl) and time.monotonic() >= self._ctl_retry:
            self._ctl_retry = time.monotonic() + 1.5     # ¿se conectó (o reconectó) el control?
            c.start()
            if c.stop:
                self.status_now()
        if not c.stop and not self.manual_until:
            if c.error:
                self.ctl_note.config(text=c.error, foreground=C["error"])
            return
        now = time.monotonic()
        st = c.state
        self.update_pad(st)
        self.capture_tick(st)
        desired = (0, 0)
        if st and self.vib_on.get():
            if st["botones"] - self.prev_buttons:
                self.pulse_until = now + 0.18
            if now < self.pulse_until:
                desired = (0xB0, 0xB0)
            if st["l2"] > 10 or st["r2"] > 10:
                desired = (max(desired[0], st["l2"]), max(desired[1], st["r2"]))
        self.prev_buttons = st["botones"] if st else set()
        if now < self.manual_until:
            desired = self.manual
        elif self.manual_until:
            self.manual_until = 0.0
        if desired != self.last_rumble or (desired != (0, 0) and now - self.last_rumble_t > 0.15):
            c.rumble(desired[0], desired[1], 300 if desired != (0, 0) else 0)
            self.last_rumble, self.last_rumble_t = desired, now
        if c.error:
            self.ctl_note.config(text=c.error, foreground=C["error"])
        elif st is None:
            self.ctl_note.config(text=t("Esperando datos del control…"), foreground=C["muted"])
        else:
            s = st["estado"]
            parts = [t("Presiona botones, mueve los sticks y aprieta L2/R2.")]
            if s is not None:
                pct, _ = conf.battery_from_state(s)
                parts.append(t("Batería:\u00a0~{pct}\u00a0% (cargando).", pct=pct) if s & 0x10
                             else t("Batería:\u00a0~{pct}\u00a0%.", pct=pct))
                parts.append(t("Audífonos: sí; micrófono: sí.") if s & 0x60 == 0x60 else
                             t("Audífonos: sí.") if s & 0x20 else t("Audífonos: no."))
            pressed = sorted(st["botones"])
            if pressed:
                parts.append(t("Presionado:") + " " + ", ".join(t(BUTTON_NAMES.get(b, b)) for b in pressed))
            self.ctl_note.config(text="  ".join(parts), foreground=C["muted"])

    def power_off_now(self):
        if not messagebox.askyesno("DS4 Wireless Audio", t("¿Apagar el control ahora?") + "\n" +
                                   t("Para volver a encenderlo, pulsa el botón PS."), parent=self.root):
            return
        self.mictest.stop()
        self.refresh_buttons()
        from ds4_power import power_off
        if power_off():
            self.note.config(text=t("Control apagado."), foreground=C["muted"])
        else:
            self.note.config(text=t("No se pudo apagar el control (¿está conectado por Bluetooth?)."), foreground=C["error"])

    def close(self):
        self.ctltest.end()
        self.mictest.stop_playback()
        self.mictest.stop()
        self.root.destroy()

# Una sola ventana: si ya hay una abierta, otro clic en el ícono la trae al frente en vez de abrir otra.
WINDOW_MUTEX = "Local\\DS4WirelessAudio_Configuracion"
HWND_PATH = os.path.join(conf.CONFIG_DIR, "ventana_configuracion.txt")
REOPEN_ARG = "--reabrir"
SHOW_PATH = os.path.join(conf.CONFIG_DIR, "mostrar_ventana.txt")    # pedido de mostrar la ventana escondida


def single_instance(wait_s=0.0):
    """Tomar el mutex de la ventana. Devuelve su handle, o None si otra ventana ya lo tiene
    (con wait_s, espera a que se cierre: así funciona «reabrir» al cambiar idioma o accesibilidad)."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = ctypes.c_void_p
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    deadline = time.monotonic() + wait_s
    while True:
        h = k32.CreateMutexW(None, False, WINDOW_MUTEX)
        if h and ctypes.get_last_error() != 183:        # 183 = ERROR_ALREADY_EXISTS
            return h
        if h:
            k32.CloseHandle(h)
        if time.monotonic() >= deadline:
            return None
        time.sleep(0.1)


def bring_to_front():
    """Mostrar la ventana que ya está abierta (aunque esté escondida junto al reloj)."""
    try:
        with open(SHOW_PATH, "w", encoding="utf-8") as f:     # la ventana lo ve y se muestra (0,3 s)
            f.write(str(time.time()))
    except OSError:
        pass
    try:
        with open(HWND_PATH, encoding="utf-8") as f:
            hwnd = int(f.read().strip())
        u32 = ctypes.windll.user32
        if u32.IsWindow(hwnd):
            u32.ShowWindow(hwnd, 9)                   # SW_RESTORE (por si está minimizada)
            u32.SetForegroundWindow(hwnd)
    except (OSError, ValueError):
        pass


def main():
    mutex = single_instance(wait_s=5.0 if REOPEN_ARG in sys.argv else 0.0)
    if not mutex:
        bring_to_front()
        return
    try:      # en la barra de tareas, como «DS4 Wireless Audio» (no agrupada con Python)
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MarcOSJoestar.DS4WirelessAudio")
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    try:      # ícono de la ventana y de la barra de tareas
        import ds4_images
        from PIL import ImageTk
        icons = [ImageTk.PhotoImage(ds4_images.app_icon(s)) for s in (64, 32)]
        root.iconphoto(True, *icons)
        root._app_icons = icons            # que no se borren
    except Exception:  # noqa: BLE001 - sin ícono propio, el de siempre
        pass
    SettingsWindow(root)
    try:
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id()) or root.winfo_id()
        with open(HWND_PATH, "w", encoding="utf-8") as f:
            f.write(str(hwnd))
    except OSError:
        pass
    root.mainloop()


if __name__ == "__main__":
    main()
