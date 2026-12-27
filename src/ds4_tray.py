"""DS4 Wireless Audio: programa en segundo plano con ícono en la bandeja.

- Espera a que el DS4 se conecte por Bluetooth y lanza ds4_audio.py --cable (audio de "CABLE Input").
- Si el control se apaga o se desconecta, el envío termina y vuelve a esperar.
- Ícono gris = esperando el control; verde = enviando audio.
Ejecutar con pythonw.exe (sin ventana). Registro en %LOCALAPPDATA%\\DS4Audio\\ds4_audio.log
"""
import ctypes
import os
import subprocess
import sys
import threading
import time

import pystray
from PIL import Image, ImageDraw

import ds4_config
import ds4_images
from ds4_i18n import t
from probe_ds4 import find_ds4_path

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(os.environ.get("LOCALAPPDATA", HERE), "DS4Audio")
LOG = os.path.join(LOG_DIR, "ds4_audio.log")
STREAM_LOG = os.path.join(LOG_DIR, "ds4_audio_envio.log")   # salida del proceso de envío (aparte: no pisa LOG)
CREATE_NO_WINDOW = 0x08000000
POLL_SECONDS = 2


FROZEN = getattr(sys, "frozen", False)   # versión instalable (un solo DS4WirelessAudio.exe)


def app_command(mode, *extra):
    """Cómo lanzar una parte del programa: 'audio' (envío) o 'settings' (ventana)."""
    if FROZEN:
        return [sys.executable, mode, *extra]
    script = {"audio": "ds4_audio.py", "settings": "ds4_settings.py"}[mode]
    exe = python_console_exe() if mode == "audio" else sys.executable
    return [exe, os.path.join(HERE, script), *extra]


def python_console_exe():
    """python.exe junto a pythonw.exe (el hijo necesita consola oculta para ffmpeg)."""
    exe = sys.executable
    if exe.lower().endswith("pythonw.exe"):
        candidate = exe[:-len("pythonw.exe")] + "python.exe"
        if os.path.exists(candidate):
            return candidate
    return exe


def make_icon(color):
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((4, 16, 60, 48), radius=14, fill=color)       # silueta de control
    d.ellipse((14, 26, 24, 36), fill=(255, 255, 255, 230))
    d.ellipse((40, 26, 50, 36), fill=(255, 255, 255, 230))
    return img


# Ícono propio (pixel art): a color enviando audio, en grises esperando el control. Si falta, el dibujado.
ICON_WAIT = ds4_images.app_icon(64, waiting=True) or make_icon((120, 120, 120, 255))
ICON_ON = ds4_images.app_icon(64) or make_icon((30, 170, 80, 255))


def log(msg):
    os.makedirs(LOG_DIR, exist_ok=True)
    if os.path.exists(LOG) and os.path.getsize(LOG) > 1_000_000:
        os.replace(LOG, LOG + ".1")
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")


class Supervisor:
    def __init__(self):
        self.proc = None
        self.stop = threading.Event()
        self.icon = None
        self.status = t("Esperando el DS4...")
        self.off_until_gone = 0.0   # tras apagarlo: no relanzar hasta que Windows lo dé por desconectado
        self.on_cable = True        # la salida de Windows es el cable (False = devuelta al PC, sin control)
        self.mic_route = False      # con on_cable: modo micrófono en Windows (ds4_routing) en vez del cable
        self.hifi_route = False     # con on_cable: la voz del control va a Windows por Hi-Fi Cable
        self.mode_applied = None    # modo del micrófono aplicado la última vez (aunque fallara): no reintentar
        self.was_present = None     # para avisar solo cuando cambia (conectado / desconectado)
        self.audio_kind = None      # "parlante" / "audifonos" ya avisado
        self.detected_at = 0.0      # recién conectado: falta el aviso
        self.battery = None         # (porcentaje, cargando) del control conectado
        self.low_warned = False     # ya se avisó la batería baja (se rearma al cargar)
        self.low_warned2 = False    # lo mismo, del segundo control (opción experimental)

    def battery_text(self):
        if not self.battery:
            return ""
        pct, charging = self.battery
        text = (t("Batería: {pct} % (cargando)", pct=pct) if charging
                else t("Batería: {pct} %", pct=pct))
        b2 = ds4_config.battery(2)
        if b2:
            text += " · " + t("Control 2: {pct} %", pct=b2["pct"]) + (" ⚡" if b2.get("cargando") else "")
        return text

    def battery_changed(self, pct, charging, slot=1):
        """Lo llama el lector del control (cada vez que cambia la batería)."""
        if slot != 1:
            if charging or pct >= ds4_config.LOW_BATTERY_RESET_PCT:
                self.low_warned2 = False
            elif pct <= ds4_config.LOW_BATTERY_PCT and not self.low_warned2:
                self.low_warned2 = True
                log(f"Batería baja del control 2: {pct} %")
                self.notify(t("Batería del control 2 baja ({pct} %). Conéctalo con un cable USB para cargarlo.",
                              pct=pct))
            self.update_title()
            if self.icon:
                self.icon.update_menu()
            return
        self.battery = (pct, charging)
        if charging or pct >= ds4_config.LOW_BATTERY_RESET_PCT:
            self.low_warned = False
        elif pct <= ds4_config.LOW_BATTERY_PCT and not self.low_warned:
            self.low_warned = True
            log(f"Batería baja: {pct} %")
            self.notify(t("Batería del control baja ({pct} %). Conéctalo con un cable USB para cargarlo.", pct=pct))
        self.update_title()
        if self.icon:
            self.icon.update_menu()

    def update_title(self):
        if self.icon:
            extra = f" · {self.battery_text()}" if self.battery else ""
            self.icon.title = f"DS4 Wireless Audio: {self.status}{extra}"[:127]

    def notify(self, message):
        """Aviso de Windows junto al reloj (si está activado en la configuración)."""
        if not self.icon or not ds4_config.load().get("notificaciones", True):
            return
        try:
            self.icon.notify(message, "DS4 Wireless Audio")
        except Exception as exc:  # noqa: BLE001 - el aviso es opcional
            log(f"No se pudo mostrar la notificación: {exc!r}")

    def presence_changed(self, present):
        if present == self.was_present:
            return
        first, self.was_present = self.was_present is None, present
        self.audio_kind = None
        if not present:
            self.battery = None
            self.update_title()
        if present:
            self.detected_at = time.time()    # el aviso sale junto con el del audio (uno tapa al otro)
        elif not first and not self.off_until_gone:
            self.detected_at = 0.0
            self.notify(t("DS4 desconectado. Esperando a que vuelva a conectarse."))

    def check_audio(self, running):
        """Avisar por dónde sale el audio cuando empieza o cambia (no en cada reinicio del envío)."""
        info = ds4_config.stream_info() if running else None
        kind = info.get("salida") if info and info.get("pid") == self.proc.pid else None
        if kind and kind != self.audio_kind:
            self.audio_kind = kind
            msg = (t("El sonido de Windows sale por los audífonos del DS4.") if kind == "audifonos"
                   else t("El sonido de Windows sale por el parlante del DS4."))
            if ds4_config.load()["silenciar_audio"]:
                msg += " " + t("(El audio está silenciado.)")
            self.notify((t("DS4 detectado.") + " " + msg) if self.detected_at else msg)
            self.detected_at = 0.0
        elif self.detected_at and time.time() - self.detected_at > 10:
            self.detected_at = 0.0            # el audio no arrancó: al menos avisar que está conectado
            self.notify(t("DS4 detectado."))

    def toggle(self, key):
        """Silenciar/activar audio o micrófono (el envío lo aplica en vivo al leer la configuración)."""
        cfg = ds4_config.load()
        cfg[key] = not cfg[key]
        ds4_config.save(cfg)
        log(f"{key} = {cfg[key]} desde el menú")
        if self.icon:
            self.icon.update_menu()

    def set_mic_mode(self, mode):
        """«Audio y micrófono» ("mic"), «Solo audio» ("audio") o «Audio y micrófono con Hi-Fi Cable» ("hifi"):
        el bucle de la bandeja cambia la ruta del sonido."""
        cfg = ds4_config.load()
        if config_mic_mode(cfg) != mode:
            cfg["mic_windows"] = mode != "audio"
            cfg["mic_hifi"] = mode == "hifi"
            cfg["entrada"] = ds4_config.DEFAULTS["entrada"]   # al cambiar de modo, el sonido vuelve a ser el de Windows
            ds4_config.save(cfg)
            log(f"Modo del micrófono = {mode} desde el menú")
        if self.icon:
            self.icon.update_menu()

    def mark_powered_off(self, why):
        self.off_until_gone = time.time() + 60
        self.set_state(False, t("Control apagado ({motivo})", motivo=t(why)))
        self.notify(t("Control apagado ({motivo})", motivo=t(why)) + ". " + t("Pulsa PS para encenderlo."))

    def power_off(self, icon=None, item=None):
        from ds4_power import power_off
        log("Apagar el control pedido desde el menú")
        self.stop_stream()
        if power_off():
            self.mark_powered_off("desde el menú")
        else:
            log("No se pudo apagar el control")
            self.set_state(False, t("No se pudo apagar el control"))

    def set_state(self, streaming, status):
        self.status = status
        if self.icon:
            self.icon.icon = ICON_ON if streaming else ICON_WAIT
        self.update_title()

    def start_stream(self):
        os.makedirs(LOG_DIR, exist_ok=True)
        # El registro acumula (con fecha) para poder ver por qué terminó un envío anterior.
        if os.path.exists(STREAM_LOG) and os.path.getsize(STREAM_LOG) > 1_000_000:
            os.replace(STREAM_LOG, STREAM_LOG + ".1")
        out = open(STREAM_LOG, "a", encoding="utf-8")
        out.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} inicio del envío =====\n")
        out.flush()
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONWARNINGS="ignore")
        self.proc = subprocess.Popen(app_command("audio", "--cable", "--auto"),
                                     cwd=HERE, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                     env=env, creationflags=CREATE_NO_WINDOW)
        out.close()
        self.started = time.time()
        log(f"Audio iniciado (pid {self.proc.pid})")
        self.set_state(True, t("Enviando audio al control"))

    def stop_stream(self):
        proc, self.proc = self.proc, None
        if proc and proc.poll() is None:
            # taskkill /T cierra también ffmpeg (hijo del envío), que de otro modo podría quedar suelto.
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True,
                           creationflags=CREATE_NO_WINDOW)
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()

    def run(self):
        backoff = 0
        cfg_mtime = ds4_config.mtime()
        log("DS4 Wireless Audio iniciado")
        while not self.stop.is_set():
            running = self.proc is not None and self.proc.poll() is None
            if self.proc is not None and not running:
                code = self.proc.returncode
                log(f"Audio terminado (código {code})")
                # Si terminó enseguida (p. ej. falta VB-Cable), esperar más antes de reintentar.
                # 3 = cambio de audífonos: reiniciar ya con el otro formato.
                backoff = 15 if code not in (3, 4) and time.time() - self.started < 10 else 0
                self.proc = None
                if code == 4:
                    log("El control se apagó por inactividad")
                    self.mark_powered_off("sin uso")
                else:
                    self.set_state(False, t("Esperando el DS4..."))

            elif running and not find_ds4_path():
                log("El DS4 se desconectó")
                self.stop_stream()
                self.set_state(False, t("Esperando el DS4..."))
            present = bool(find_ds4_path())
            self.presence_changed(present)
            self.check_audio(self.proc is not None and self.proc.poll() is None)
            if self.off_until_gone and (not present or time.time() > self.off_until_gone):
                self.off_until_gone = 0.0     # ya se fue (o pasó el plazo): al volver a encenderlo, arrancar
                if not present:
                    self.set_state(False, t("Control apagado.") + " " + t("Pulsa PS para encenderlo."))
            if self.on_cable and self.proc is None and (not present or self.off_until_gone):
                self.output_to_pc()               # control apagado o desconectado: el sonido vuelve al PC
            if self.on_cable and present:
                self.check_mic_route()
            if self.proc is None and backoff <= 0 and present and not self.off_until_gone:
                if not self.on_cable:
                    self.output_to_controller()
                cfg_mtime = ds4_config.mtime()   # el envío arranca ya con la configuración actual
                self.start_stream()
            backoff -= POLL_SECONDS
            self.stop.wait(POLL_SECONDS)
        self.stop_stream()
        log("DS4 Wireless Audio cerrado")

    def check_mic_route(self):
        """Con el control conectado: si cambió la opción del micrófono en Windows, pasar al otro modo; con el
        modo micrófono, que la salida real siga silenciada y que el envío tome el sonido de la salida actual."""
        import ds4_routing
        try:
            wanted = ds4_routing.mode(ds4_config.load())
            if wanted != self.mode_applied:
                log(f"Modo del micrófono: {self.mode_applied} -> {wanted}")
                self.output_to_pc()
                self.output_to_controller()
                self.stop_stream()                  # el envío vuelve a arrancar en el modo nuevo
                return
            import audio_default as ad
            if self.hifi_route:
                cur_id, cur_name = ad.current_output()
                if ad.is_hifi(cur_name, cur_id):     # p. ej. el instalador de Hi-Fi Cable se puso como salida
                    log("La salida de Windows pasó a Hi-Fi Cable (el sonido se oiría en el micrófono): vuelvo al control")
                    switch_to_cable()
                    self.stop_stream()
                return
            if not self.mic_route:
                return
            cur_id, cur_name = ad.current_output()
            if ad.is_cable(cur_name, cur_id):        # alguien eligió el cable como salida: el PC se oiría en el micrófono
                log("La salida de Windows pasó al cable: vuelvo a la salida real")
                self.output_to_controller()
                self.stop_stream()
            elif cur_id != ds4_routing.muted_output_id():
                log(f"La salida de Windows cambió a {cur_name}: el sonido del control sale de ahí")
                ds4_routing.mute_output(cur_id, cur_name)
                self.stop_stream()
            elif ds4_routing.mute_output(cur_id, cur_name):
                log(f"{cur_name} se había activado: silenciada otra vez (el sonido va al control)")
        except Exception as exc:  # noqa: BLE001 - nunca tumbar la bandeja por esto
            log(f"No se pudo revisar el micrófono en Windows: {exc!r}")

    def output_to_pc(self):
        """Sin control: Windows vuelve a la salida de antes (y los programas que sonaban por el cable, con ella)."""
        self.on_cable = False
        if self.hifi_route:
            self.hifi_route = False
            import ds4_routing
            ds4_routing.restore_input()              # el micrófono predeterminado de antes
            log("Micrófono de Windows como estaba")
        if self.mic_route:
            self.mic_route = False
            import ds4_routing
            ds4_routing.restore_all()                # parlantes y micrófono predeterminado como estaban
            log("Parlantes y micrófono de Windows como estaban")
            return
        prev_id = restore_output()
        self.move_apps_back(prev_id)

    def move_apps_back(self, prev_id):
        """Los programas que sonaban por el cable, a la salida `prev_id` (en segundo plano)."""
        if prev_id and ds4_config.load().get("mover_audio_apps", True):
            def move_back():
                try:
                    import audio_apps
                    import audio_default as ad
                    cable = ad.find_cable_output()
                    if cable:
                        audio_apps.move_apps(cable[0], prev_id, log=log)
                except Exception as exc:  # noqa: BLE001 - es una ayuda
                    log(f"No se pudo devolver el audio de los programas: {exc!r}")
            threading.Thread(target=move_back, daemon=True).start()

    def output_to_controller(self):
        """El control volvió: el cable otra vez como salida de Windows (o, con el micrófono en Windows, la salida
        real silenciada y el cable como micrófono)."""
        import ds4_routing
        wanted = self.mode_applied = ds4_routing.mode(ds4_config.load())
        if wanted == "mic" and self.route_mic():
            self.on_cable = self.mic_route = True
            return
        if wanted == "mic":
            log("No se pudo usar el micrófono en Windows: sigo con el modo normal")
        self.mic_route = False
        switched = switch_to_cable()
        self.on_cable = switched is not False
        if wanted == "hifi" and self.on_cable:
            self.hifi_route = self.route_hifi()
        if switched:
            threading.Thread(target=move_open_apps, args=(self, switched), daemon=True).start()

    def route_mic(self):
        """Modo micrófono en Windows: salida real silenciada (de ahí sale el sonido del control) y el cable
        como micrófono predeterminado. True si quedó así."""
        import audio_default as ad
        import ds4_devname
        import ds4_routing
        try:
            cable_in = ds4_routing.cable_input_device()
            if not cable_in or not ad.find_cable_output():
                log("No encontré VB-Cable para el micrófono")
                return False
            cur_id, cur_name = ad.current_output()
            if ad.is_cable(cur_name, cur_id):        # venía del modo normal: la salida real otra vez
                real_id = restore_output()
                if not real_id:
                    log("No hay otra salida de sonido además del cable")
                    return False
                self.move_apps_back(real_id)
                cur_id, cur_name = ad.current_output()
            ds4_routing.mute_output(cur_id, cur_name)
            ds4_routing.use_cable_as_input(cable_in[0])
            try:
                ds4_devname.apply(ds4_config.load(), mic_mode=True)   # «Micrófono DS4 Wireless»
            except Exception as exc:  # noqa: BLE001 - el nombre es cosmético
                log(f"No se pudo renombrar el micrófono: {exc!r}")
            log(f"Micrófono del control en Windows: sonido desde {cur_name} (silenciada), voz por el cable")
            return True
        except Exception as exc:  # noqa: BLE001
            log(f"No se pudo preparar el micrófono en Windows: {exc!r}")
            return False

    def route_hifi(self):
        """Modo Hi-Fi Cable (con el cable ya como salida): «Hi-Fi Cable Output» como micrófono predeterminado.
        True si quedó así."""
        import ds4_routing
        try:
            dev = ds4_routing.hifi_input_device()
            if not dev:
                log("No encontré Hi-Fi Cable: la voz del control no va a Windows (se descarga de vb-audio.com/Cable)")
                return False
            ds4_routing.use_cable_as_input(dev[0])
            log(f"Micrófono del control en Windows por Hi-Fi Cable ({dev[1]}); el sonido sigue por VB-Cable")
            return True
        except Exception as exc:  # noqa: BLE001
            log(f"No se pudo preparar el micrófono con Hi-Fi Cable: {exc!r}")
            return False

    # Menú
    def restart(self, icon, item):
        log("Reinicio pedido desde el menú")
        self.stop_stream()

    def open_settings(self, icon=None, item=None):
        subprocess.Popen(app_command("settings"), cwd=HERE)

    def open_log(self, icon, item):
        if os.path.exists(LOG):
            os.startfile(LOG)

    def quit(self, icon, item):
        """Salir de verdad: detener el envío (y ffmpeg), devolver la luz a la normal y cerrar el ícono."""
        log("Salir pedido desde el menú")
        self.stop.set()
        if getattr(self, "mapper", None):
            self.mapper.stop.set()
        if getattr(self, "overlay", None):
            self.overlay.stop.set()
        self.stop_stream()
        restore_controller()
        restore_output()
        restore_mic_route()
        close_settings_window()
        log("DS4 Wireless Audio cerrado")
        icon.stop()


_mutex = None


def close_settings_window():
    """Cerrar la ventana de configuración si está abierta (es otro proceso): como apretar su X."""
    import ctypes
    from ctypes import wintypes
    u32, k32 = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
    k32.OpenMutexW.restype = wintypes.HANDLE
    m = k32.OpenMutexW(0x00100000, False, "Local\\DS4WirelessAudio_Configuracion")   # SYNCHRONIZE
    if not m:
        return                                         # no hay ventana abierta
    k32.CloseHandle(m)
    try:
        with open(os.path.join(LOG_DIR, "ventana_configuracion.txt"), encoding="utf-8") as f:
            hwnd = int(f.read().strip())
    except (OSError, ValueError):
        return
    cls = ctypes.create_unicode_buffer(64)
    u32.GetClassNameW(wintypes.HWND(hwnd), cls, 64)
    if u32.IsWindow(wintypes.HWND(hwnd)) and cls.value == "TkTopLevel":   # que sea nuestra ventana (Tk)
        u32.PostMessageW(wintypes.HWND(hwnd), 0x0010, 0, 0)               # WM_CLOSE
        log("Ventana de configuración cerrada")


PREV_OUTPUT = os.path.join(LOG_DIR, "salida_anterior.json")


def ds4_routing_wanted():
    import ds4_routing
    return ds4_routing.wanted(ds4_config.load())


def leave_hifi_defaults():
    """El instalador de Hi-Fi Cable se pone como salida y micrófono predeterminados: así el PC no suena y no hay
    micrófono. Hi-Fi Cable solo sirve para la voz del control (y eso lo pone la app): volver a los reales."""
    try:
        import audio_default as ad
        import soundcard as sc
        cur_id, cur_name = ad.current_output()
        if ad.is_hifi(cur_name, cur_id):
            restore_output()
        mic = sc.default_microphone()
        if "hi-fi cable" in mic.name.lower():                 # sin renombrar: no lo puso la app
            import ds4_routing
            cables = {d[0] for d in (ds4_routing.cable_input_device(), ds4_routing.hifi_input_device()) if d}
            real = [m for m in sc.all_microphones() if m.id not in cables and "vb-audio" not in m.name.lower()
                    and "cable" not in m.name.lower()]
            if real and ad.set_default_output(real[0].id):
                log(f"Micrófono de Windows: {real[0].name} (antes: {mic.name}, puesto por su instalador)")
    except Exception as exc:  # noqa: BLE001
        log(f"No se pudo revisar Hi-Fi Cable como predeterminado: {exc!r}")


def config_mic_mode(cfg):
    """La opción elegida (para el menú), aunque el audio en los 2 controles no use micrófono."""
    if not cfg.get("mic_windows"):
        return "audio"
    return "hifi" if cfg.get("mic_hifi") else "mic"


def restore_mic_route():
    """Parlantes y micrófono predeterminado como antes del modo micrófono (no hace nada si no se usó)."""
    try:
        import ds4_routing
        if not ds4_routing.restore_all():
            log("No se pudo devolver todo lo del micrófono en Windows")
    except Exception as exc:  # noqa: BLE001
        log(f"No se pudo devolver lo del micrófono en Windows: {exc!r}")


def switch_to_cable(change=True):
    """Guardar la salida actual de Windows y poner el cable virtual como predeterminado.
    Devuelve (id anterior, nombre anterior, id del cable) si cambió la salida, False si falta VB-Cable."""
    import json
    import audio_default as ad
    try:
        try:
            import ds4_devname
            if change:                              # con el micrófono en Windows, los nombres los pone route_mic
                import ds4_routing
                cfg = ds4_config.load()             # «Audífonos Wireless DS4» en vez de «CABLE Input»
                ds4_devname.apply(cfg, hifi=ds4_routing.hifi_wanted(cfg))
        except Exception as exc:  # noqa: BLE001 - el nombre es cosmético
            log(f"No se pudo renombrar la salida: {exc!r}")
        cable = ad.find_cable_output()
        if not cable:
            log("No encontré VB-Cable; no cambio la salida de Windows")
            return False
        if not change:
            return None                        # solo revisar que VB-Cable esté (sin cambiar la salida)
        cur_id, cur_name = ad.current_output()
        if not ad.is_cable(cur_name, cur_id):   # si ya era el cable (cierre anterior abrupto), conservar lo guardado
            os.makedirs(LOG_DIR, exist_ok=True)
            with open(PREV_OUTPUT, "w", encoding="utf-8") as f:
                json.dump({"id": cur_id, "nombre": cur_name}, f, ensure_ascii=False)
        if ad.set_default_output(cable[0]):
            log(f"Salida de Windows: {cable[1]} (antes: {cur_name})")
            if not ad.is_cable(cur_name, cur_id):
                return cur_id, cur_name, cable[0]
    except Exception as exc:  # noqa: BLE001
        log(f"No se pudo cambiar la salida de Windows: {exc!r}")
    return None


def move_open_apps(sup, switched):
    """Programas abiertos antes que nosotros que siguen sonando por la salida anterior: intentar pasarlos al
    control y, si no se dejan (muchos juegos eligen la salida solo al abrirse), avisar que hay que reiniciarlos."""
    if not switched or not ds4_config.load().get("mover_audio_apps", True):
        return
    prev_id, prev_name, cable_id = switched
    time.sleep(2)                      # que los programas que siguen solos a Windows alcancen a cambiarse
    try:
        import audio_apps
        moved, stuck = audio_apps.move_apps(prev_id, cable_id, log=log)
    except Exception as exc:  # noqa: BLE001 - es una ayuda: nunca tumbar la bandeja
        log(f"No se pudo revisar el audio de los programas abiertos: {exc!r}")
        return
    if moved:
        log(f"Audio pasado al control: {', '.join(moved)}")
    if stuck:
        log(f"Siguen sonando por {prev_name}: {', '.join(stuck)}")
        names = ", ".join(dict.fromkeys(stuck))
        msg = t("{programa} se abrió antes que DS4 Wireless Audio y sigue sonando por {salida}. Reinícialo para "
                "escucharlo en el control.", programa=names, salida=prev_name) if len(set(stuck)) == 1 else \
            t("{programas} se abrieron antes que DS4 Wireless Audio y siguen sonando por {salida}. Reinícialos "
              "para escucharlos en el control.", programas=names, salida=prev_name)
        sup.notify(msg)


def restore_output():
    """Volver a la salida que había antes de abrir el programa (si sigue puesto el cable).
    Devuelve el id de la salida puesta, o None si no cambió nada."""
    import json
    import audio_default as ad
    try:
        cur_id, cur_name = ad.current_output()
        if not ad.is_cable(cur_name, cur_id):
            return              # la cambiaste tú mientras corría: respetarla
        prev = None
        if os.path.exists(PREV_OUTPUT):
            with open(PREV_OUTPUT, encoding="utf-8") as f:
                prev = json.load(f)
        import soundcard as sc
        ids = {s.id: s.name for s in sc.all_speakers()}
        if not prev or prev["id"] not in ids:   # ya no existe: la primera salida real
            real = [(i, n) for i, n in ids.items() if not ad.is_cable(n, i)]
            if not real:
                return
            prev = {"id": real[0][0], "nombre": real[0][1]}
        if ad.set_default_output(prev["id"]):
            log(f"Salida de Windows restaurada: {prev['nombre']}")
            return prev["id"]
    except Exception as exc:  # noqa: BLE001
        log(f"No se pudo restaurar la salida de Windows: {exc!r}")


def restore_controller():
    """Luz azul tenue y reportes normales, como un DS4 conectado sin audio."""
    try:
        from ctypes import wintypes
        from probe_ds4 import FILE_SHARE_RW, GENERIC_READ, GENERIC_WRITE, INVALID, OPEN_EXISTING, k32
        from tone_test import control_block, with_crc
        for path in find_ds4_path():           # todos (con 2 controles, también el segundo)
            h = k32.CreateFileW(path, GENERIC_READ | GENERIC_WRITE, FILE_SHARE_RW, None, OPEN_EXISTING, 0, None)
            if h == INVALID:
                continue
            r = control_block(0x40, (0x00, 0x00, 0x20))
            r[3] |= 0x04                        # y sin parpadeo (11 y 12 en 0), por si había un efecto de luz
            data = with_crc(r)
            k32.WriteFile(h, data, len(data), ctypes.byref(wintypes.DWORD()), None)
            k32.CloseHandle(h)
    except Exception as exc:  # noqa: BLE001 - al salir, nunca fallar por esto
        log(f"No se pudo restaurar la luz: {exc!r}")


def single_instance():
    """True si somos la única instancia (mutex con nombre; 183 = ERROR_ALREADY_EXISTS)."""
    global _mutex
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = ctypes.c_void_p
    _mutex = k32.CreateMutexW(None, False, "Local\\DS4WirelessAudioTray")
    return ctypes.get_last_error() != 183


APP_ID = "MarcOSJoestar.DS4WirelessAudio"


def app_identity():
    """Que los avisos de Windows digan «DS4 Wireless Audio» y no «Python» (o el nombre del .exe).
    Windows toma el título del identificador de la app (AppUserModelID) y su nombre registrado para el usuario."""
    try:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\AppUserModelId\{APP_ID}") as k:
            winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, "DS4 Wireless Audio")
            if os.path.exists(ds4_images.APP_ICON_PATH):          # ícono en los avisos
                winreg.SetValueEx(k, "IconUri", 0, winreg.REG_SZ, ds4_images.APP_ICON_PATH)
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception as exc:  # noqa: BLE001 - solo cambia el título del aviso
        log(f"No se pudo poner el nombre de la app en los avisos: {exc!r}")


STARTUP_ARG = "--inicio"     # lo pasa el acceso directo de «Iniciar con Windows»: sin abrir la ventana


def main():
    if not single_instance():
        # Ya está abierta (p. ej. otro doble clic en el acceso directo): mostrar su ventana de configuración.
        if STARTUP_ARG not in sys.argv:
            subprocess.Popen(app_command("settings"), cwd=HERE)
        return
    app_identity()                                  # antes de crear el ícono
    present = bool(find_ds4_path())
    restore_mic_route()                             # si la app se cerró de golpe con el micrófono en Windows
    leave_hifi_defaults()                           # el instalador de Hi-Fi Cable se pone como predeterminado
    mic_mode = ds4_routing_wanted()
    # Sin control todavía, o con el micrófono en Windows (lo prepara el bucle): el sonido sigue en el PC.
    switched = switch_to_cable(change=present and not mic_mode)
    if switched is False:
        # Sin VB-Cable no hay de dónde tomar el audio de Windows: avisar y no quedar a medias.
        ctypes.windll.user32.MessageBoxW(
            None, t("No está instalado VB-Cable (el cable de audio virtual que usa DS4 Wireless Audio).") + "\n\n" +
            t("Instálalo con «Instalar.bat» o desde vb-audio.com/Cable, reinicia el PC y vuelve a abrir "
              "DS4 Wireless Audio."), "DS4 Wireless Audio", 0x30)
        return
    sup = Supervisor()
    sup.on_cable = present and not mic_mode
    if sup.on_cable:
        import ds4_routing
        sup.mode_applied = ds4_routing.mode(ds4_config.load())
        if sup.mode_applied == "hifi":
            sup.hifi_route = sup.route_hifi()
    threading.Thread(target=move_open_apps, args=(sup, switched), daemon=True).start()
    menu = pystray.Menu(
        pystray.MenuItem(lambda item: sup.status, None, enabled=False),
        pystray.MenuItem(lambda item: "🔋 " + sup.battery_text(), None, enabled=False,
                         visible=lambda item: sup.battery is not None),
        pystray.MenuItem(lambda item: t("Configuración…"), sup.open_settings, default=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(lambda item: t("Silenciar audio"), lambda icon, item: sup.toggle("silenciar_audio"),
                         checked=lambda item: bool(ds4_config.load()["silenciar_audio"])),
        pystray.MenuItem(lambda item: t("Silenciar micrófono"), lambda icon, item: sup.toggle("silenciar_mic"),
                         checked=lambda item: bool(ds4_config.load()["silenciar_mic"])),
        pystray.MenuItem(lambda item: t("Control de Xbox"), lambda icon, item: sup.toggle("xbox_activo"),
                         checked=lambda item: bool(ds4_config.load()["xbox_activo"])),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(lambda item: t("Audio y micrófono"), lambda icon, item: sup.set_mic_mode("mic"),
                         checked=lambda item: config_mic_mode(ds4_config.load()) == "mic", radio=True),
        pystray.MenuItem(lambda item: t("Solo audio"), lambda icon, item: sup.set_mic_mode("audio"),
                         checked=lambda item: config_mic_mode(ds4_config.load()) == "audio", radio=True),
        pystray.MenuItem(lambda item: t("Audio y micrófono con Hi-Fi Cable"), lambda icon, item: sup.set_mic_mode("hifi"),
                         checked=lambda item: config_mic_mode(ds4_config.load()) == "hifi", radio=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(lambda item: t("Reiniciar audio"), sup.restart),
        pystray.MenuItem(lambda item: t("Apagar el control"), sup.power_off),
        pystray.MenuItem(lambda item: t("Ver registro"), sup.open_log),
        pystray.MenuItem(lambda item: t("Salir"), sup.quit),
    )
    sup.icon = pystray.Icon("DS4WirelessAudio", ICON_WAIT, "DS4 Wireless Audio: " + t("Esperando el DS4..."), menu)
    threading.Thread(target=sup.run, daemon=True).start()
    if STARTUP_ARG not in sys.argv:          # abierta a mano: mostrar también la ventana
        sup.open_settings()

    # El control como mouse/teclado (si está activado en la configuración o con PS + Options).
    from ds4_input import Mapper

    def toggled(key, active):
        if key == "mouse_activo":
            sup.notify(t("Mouse y teclas activado") if active
                       else t("Mouse y teclas desactivado"))
        elif key == "xbox_activo":
            sup.notify(t("Control de Xbox activado") if active else t("Control de Xbox desactivado"))
        if sup.icon:
            sup.icon.update_menu()        # marcas de Silenciar en el menú (el overlay ya lo muestra en pantalla)

    sup.mapper = Mapper(on_toggle=toggled, log=log, on_battery=sup.battery_changed)
    sup.mapper.start()
    # Configuración por juego: al abrir un juego de la lista se aplica la suya, al cerrarlo vuelve la de antes.
    import ds4_games

    def game_changed(name, applied, changes):
        if applied:
            parts = [t(ds4_games.SETTING_NAMES[opt]) + ": " + t("Activado" if changes[key] else "Desactivado")
                     for opt, key in ds4_games.SETTINGS.items() if key in changes]
            sup.notify(t("{juego}: se puso su configuración.", juego=name) + ("\n" + ", ".join(parts) if parts else ""))
        else:
            sup.notify(t("Se cerró {juego}: la configuración volvió a como estaba.", juego=name))
        if sup.icon:
            sup.icon.update_menu()

    sup.games = ds4_games.GameWatcher(log=log, on_change=game_changed)
    sup.games.start()
    from ds4_overlay import Overlay
    sup.overlay = Overlay()
    sup.overlay.start()
    sup.icon.run()


if __name__ == "__main__":
    main()
