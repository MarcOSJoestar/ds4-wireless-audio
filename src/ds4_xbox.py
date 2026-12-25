"""El DS4 como un control de Xbox 360 virtual (para juegos fuera de Steam que solo entienden XInput).

Usa ViGEmBus (el controlador de Windows que crea mandos virtuales, el mismo que usa DS4Windows) a través
de la librería vgamepad. Corre dentro de la bandeja, en el mismo hilo que ya lee el control (ds4_input.Mapper):
el DS4 sigue abierto solo por nosotros, así que el audio y el micrófono por Bluetooth no se cortan.

La vibración que pide el juego va al envío de audio por su puerto de órdenes (UDP), igual que la prueba de
vibración de la ventana; si el envío no está corriendo, se escribe directo al control.
"""
import os
import threading
import time

# Botón del DS4 (nombres de ds4_input.parse_state) -> botón de Xbox (XUSB_BUTTON de vgamepad).
BUTTONS = {
    "equis": 0x1000, "circulo": 0x2000, "cuadrado": 0x4000, "triangulo": 0x8000,      # A B X Y
    "L1": 0x0100, "R1": 0x0200, "L3": 0x0040, "R3": 0x0080,
    "share": 0x0020, "options": 0x0010, "PS": 0x0400,                                 # Back, Start, Guide
    "arriba": 0x0001, "abajo": 0x0002, "izquierda": 0x0004, "derecha": 0x0008,
}
BACK = 0x0020
PANEL_TAP_S = 0.08           # un toque corto del panel se mantiene apretado un momento (para que el juego lo vea)
RUMBLE_REFRESH_S = 1.0       # al envío se le renueva la vibración mientras dure (si la bandeja muere, se apaga sola)


def driver_installed():
    """¿Está instalado ViGEmBus? (sin conectarse: la ventana solo lo muestra)."""
    import winreg
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\ViGEmBus"))
        return True
    except OSError:
        return False


def axis(v, invert=False):
    """Eje del DS4 (0-255, 128 al centro, Y hacia abajo) -> eje de Xbox (-32768..32767, Y hacia arriba)."""
    x = round((v - 127.5) / 127.5 * 32767)
    x = max(-32768, min(32767, x))
    return max(-32768, min(32767, -x - 1 if invert else x))


class XboxPad:
    """Un control de Xbox 360 virtual. Se crea al activarlo y se quita al desactivarlo o al perder el DS4."""

    def __init__(self, log=print):
        self.log = log
        self.pad = None
        self.error = None            # texto (en español) si no se pudo crear
        self.last = None
        self.rumble = (0, 0)         # lo último que pidió el juego (motor fuerte, suave)
        self.rumble_sent = (0, 0)
        self.rumble_at = 0.0
        self.lock = threading.Lock()
        self.panel_until = 0.0
        self.panel_since = None

    # --- crear / quitar ---
    def open(self):
        if self.pad is not None:
            return True
        try:
            import vgamepad
            self.pad = vgamepad.VX360Gamepad()
            self.pad.register_notification(self._on_rumble)
        except Exception as exc:  # noqa: BLE001 - sin ViGEmBus, o el controlador no responde
            self.pad = None
            self.error = "No está instalado ViGEmBus" if not driver_installed() else f"ViGEmBus no respondió ({exc})"
            self.log(f"Xbox: {self.error}")
            return False
        self.error = None
        self.last = None
        self.log("Xbox: control virtual conectado")
        return True

    def close(self):
        if self.pad is None:
            return
        try:
            self.pad.reset()
            self.pad.update()
        except Exception:  # noqa: BLE001
            pass
        pad, self.pad = self.pad, None
        del pad                      # vgamepad lo desconecta del bus al liberarlo
        with self.lock:
            self.rumble = (0, 0)
        self.log("Xbox: control virtual desconectado")

    @property
    def active(self):
        return self.pad is not None

    # --- estado del DS4 -> reporte de Xbox ---
    def update(self, st, skip=(), panel_back=False, now=None):
        """Manda el estado `st` (de parse_state). `skip`: botones que se están usando en un atajo del programa
        (no le llegan al juego). `panel_back`: el clic del panel táctil hace de botón Back/View."""
        if self.pad is None:
            return
        now = time.monotonic() if now is None else now
        pressed = st["botones"] - set(skip)
        buttons = 0
        for name in pressed:
            buttons |= BUTTONS.get(name, 0)
        if panel_back:
            # El panel también empieza los atajos (panel + L1...): solo es Back si se suelta solo o se mantiene.
            if "panel" in pressed:
                if self.panel_since is None:
                    self.panel_since = now
                if now - self.panel_since >= 0.18:
                    buttons |= BACK
            else:
                if self.panel_since is not None and "panel" not in skip and now - self.panel_since < 0.18:
                    self.panel_until = now + PANEL_TAP_S
                self.panel_since = None
            if now < self.panel_until:
                buttons |= BACK
        if "panel" in skip:
            self.panel_since = None
        report = (buttons,
                  0 if "L2b" in skip else st["l2"], 0 if "R2b" in skip else st["r2"],
                  axis(st["lx"]), axis(st["ly"], True), axis(st["rx"]), axis(st["ry"], True))
        self._send(report)

    def neutral(self):
        """Todo suelto (p. ej. mientras está activo el modo mouse)."""
        if self.pad is not None:
            self._send((0, 0, 0, 0, 0, 0, 0))

    def _send(self, report):
        if report == self.last:
            return
        r = self.pad.report
        r.wButtons, r.bLeftTrigger, r.bRightTrigger = report[0], report[1], report[2]
        r.sThumbLX, r.sThumbLY, r.sThumbRX, r.sThumbRY = report[3:]
        self.pad.update()
        self.last = report

    # --- vibración ---
    def _on_rumble(self, client, target, large_motor, small_motor, led_number, user_data):
        with self.lock:                  # llega desde un hilo de ViGEm: solo se anota
            self.rumble = (int(large_motor), int(small_motor))

    def pending_rumble(self, enabled, now):
        """(fuerte, suave, ms) para mandar ahora al control, o None si no hay nada nuevo."""
        with self.lock:
            want = self.rumble if enabled and self.pad is not None else (0, 0)
        if want != self.rumble_sent:
            self.rumble_sent, self.rumble_at = want, now
            return (*want, 0 if want == (0, 0) else int(RUMBLE_REFRESH_S * 1500))
        if want != (0, 0) and now - self.rumble_at >= RUMBLE_REFRESH_S:
            self.rumble_at = now
            return (*want, int(RUMBLE_REFRESH_S * 1500))
        return None


class RumbleOut:
    """Hace vibrar el DS4 (y pone la luz del segundo control): por el envío de audio si ese control está en el
    envío (así el audio no se corta), o escribiendo directo al control."""

    def __init__(self, handle, slot=1, path=None):
        import socket
        self.h, self.slot, self.path = handle, slot, path
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.port, self.port_at = None, 0.0
        self.direct = None
        self.rgb = (0x00, 0x00, 0x20)    # luz azul tenue, como sin el programa

    def _stream_port(self, now):
        """Puerto del envío si el envío maneja este control (el del audio, o el segundo con audio en los 2)."""
        import ds4_config as conf
        if now - self.port_at > 1.0:
            self.port_at = now
            port = conf.stream_command_port()
            if port and self.slot != 1:
                info = conf.stream_info() or {}
                if not self.path or info.get("espejo") != self.path:
                    port = None
            self.port = port
        return self.port

    def send(self, strong, weak, ms, now):
        import ds4_config as conf
        port = self._stream_port(now)
        if port:
            try:
                self.sock.sendto(conf.rumble_packet(strong, weak, ms, self.slot), ("127.0.0.1", port))
                return
            except OSError:
                self.port = None
        if self.direct is None:
            if not strong and not weak:
                return
            self._new_direct()
        self.direct[7], self.direct[6] = int(strong), int(weak)
        self._write()

    def set_light(self, rgb, now):
        """Color de la luz (solo si este control no lo maneja el envío de audio)."""
        self.rgb = tuple(rgb)
        if self._stream_port(now):
            return
        if self.direct is None:
            self._new_direct()
        self.direct[8:11] = bytes(self.rgb)
        self._write()

    def _new_direct(self):
        from tone_test import control_block
        self.direct = control_block(0x40, self.rgb)
        self.direct[3] = 0x03      # solo vibración y luz: no tocar los volúmenes (los maneja el envío de audio)

    def _write(self):
        import ctypes
        from ctypes import wintypes
        from probe_ds4 import k32
        from tone_test import with_crc
        data = with_crc(self.direct)
        k32.WriteFile(self.h, data, len(data), ctypes.byref(wintypes.DWORD()), None)

    def close(self):
        self.sock.close()


def write_status(state, error=None):
    """La bandeja anota cómo está el control virtual (para la ventana): activo / apagado / error."""
    import json
    import ds4_config as conf
    path = os.path.join(conf.CONFIG_DIR, "xbox.json")
    try:
        os.makedirs(conf.CONFIG_DIR, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"estado": state, "error": error, "t": time.time()}, f)
        os.replace(tmp, path)
    except OSError:
        pass


def read_status():
    import json
    import ds4_config as conf
    try:
        with open(os.path.join(conf.CONFIG_DIR, "xbox.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None
