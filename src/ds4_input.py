"""El DS4 como mouse y teclado: puntero con un stick o el panel táctil, rueda con el otro stick,
y cada botón convertido en un clic o una tecla (SendInput de Windows).

Corre dentro de la bandeja (ds4_tray.py) mientras la app está abierta. Se activa en la configuración
(pestaña "Mouse y teclas") o con un atajo del control (pestaña Control).
"""
import ctypes
import threading
import time
from ctypes import wintypes

DPAD = {0: "arriba", 1: "arriba derecha", 2: "derecha", 3: "abajo derecha", 4: "abajo", 5: "abajo izquierda",
        6: "izquierda", 7: "arriba izquierda"}

# Nombre interno -> nombre para mostrar (orden de la pestaña).
BUTTON_NAMES = {
    "equis": "✕ (equis)", "circulo": "○ (círculo)", "cuadrado": "□ (cuadrado)", "triangulo": "△ (triángulo)",
    "R2b": "R2", "L2b": "L2", "R1": "R1", "L1": "L1", "R3": "R3 (hundir stick der.)", "L3": "L3 (hundir stick izq.)",
    "arriba": "Cruceta arriba", "abajo": "Cruceta abajo", "izquierda": "Cruceta izquierda", "derecha": "Cruceta derecha",
    "panel": "Clic del panel táctil", "options": "Options", "share": "Share", "PS": "PS",
}


def parse_state(raw):
    """Estado del control desde un reporte de entrada (0x01 básico o 0x11-0x19 completo por Bluetooth).
    Incluye el primer dedo del panel táctil (solo en reportes completos)."""
    if raw[0] == 0x01:
        o = 1
    elif 0x11 <= raw[0] <= 0x19 and raw[1] & 0x80:
        o = 3
    else:
        return None
    b5, b6, b7 = raw[o + 4], raw[o + 5], raw[o + 6]
    pressed = set()
    for i, name in enumerate(("cuadrado", "equis", "circulo", "triangulo")):
        if b5 & (0x10 << i):
            pressed.add(name)
    for i, name in enumerate(("L1", "R1", "L2b", "R2b", "share", "options", "L3", "R3")):
        if b6 & (1 << i):
            pressed.add(name)
    if b7 & 0x01:
        pressed.add("PS")
    if b7 & 0x02:
        pressed.add("panel")
    dpad = DPAD.get(b5 & 0x0F)
    if dpad:
        pressed.update(dpad.split())
    st = {"lx": raw[o], "ly": raw[o + 1], "rx": raw[o + 2], "ry": raw[o + 3], "l2": raw[o + 7], "r2": raw[o + 8],
          "botones": pressed, "estado": raw[o + 29] if o == 3 else None, "toque": None}
    if o == 3 and len(raw) > o + 37:
        t = o + 34                       # primer dedo: [id + bit 7 = sin tocar][x 12 bits][y 12 bits]
        if not raw[t] & 0x80:
            x = raw[t + 1] | (raw[t + 2] & 0x0F) << 8
            y = raw[t + 2] >> 4 | raw[t + 3] << 4
            st["toque"] = (raw[t] & 0x7F, x, y)
    return st


# Acciones: nombre para mostrar -> ("mouse", botón) | ("tecla", código virtual, extendida)
_VK = {"Enter": 0x0D, "Esc": 0x1B, "Espacio": 0x20, "Tab": 0x09, "Retroceso": 0x08, "Suprimir": 0x2E,
       "Flecha arriba": 0x26, "Flecha abajo": 0x28, "Flecha izquierda": 0x25, "Flecha derecha": 0x27,
       "Inicio": 0x24, "Fin": 0x23, "Re Pág": 0x21, "Av Pág": 0x22,
       "Ctrl": 0x11, "Alt": 0x12, "Shift": 0x10, "Windows": 0x5B,
       "Subir volumen": 0xAF, "Bajar volumen": 0xAE, "Silenciar": 0xAD,
       "Reproducir/Pausa": 0xB3, "Siguiente pista": 0xB0, "Pista anterior": 0xB1}
_EXTENDED = {0x2E, 0x26, 0x28, 0x25, 0x27, 0x24, 0x23, 0x21, 0x22, 0x5B, 0xAF, 0xAE, 0xAD, 0xB3, 0xB0, 0xB1}
ACTIONS = {"(nada)": None, "Clic izquierdo": ("mouse", "izq"), "Clic derecho": ("mouse", "der"),
           "Clic central": ("mouse", "centro")}
ACTIONS.update({k: ("tecla", v, v in _EXTENDED) for k, v in _VK.items()})
ACTIONS.update({f"F{i}": ("tecla", 0x6F + i, False) for i in range(1, 13)})
ACTIONS.update({c: ("tecla", ord(c), False) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"})

DEFAULT_MAP = {"R2b": "Clic izquierdo", "L2b": "Clic derecho", "R3": "Clic central", "panel": "Clic izquierdo",
               "equis": "Enter", "circulo": "Esc", "arriba": "Flecha arriba", "abajo": "Flecha abajo",
               "izquierda": "Flecha izquierda", "derecha": "Flecha derecha"}
# Perfiles predefinidos (para no tener que elegir botón por botón). "personalizado" = lo que elija el usuario.
PRESETS = {
    "estandar": {"stick": "derecho", "rueda": "izquierdo", "panel": True, "botones": dict(DEFAULT_MAP)},
    "solo_mouse": {"stick": "derecho", "rueda": "izquierdo", "panel": True,
                   "botones": {"R2b": "Clic izquierdo", "L2b": "Clic derecho", "R3": "Clic central",
                               "panel": "Clic izquierdo"}},
    "multimedia": {"stick": "derecho", "rueda": "izquierdo", "panel": True,
                   "botones": dict(DEFAULT_MAP, triangulo="Reproducir/Pausa", L1="Pista anterior",
                                   R1="Siguiente pista")},
}
PRESET_NAMES = {"estandar": "Estándar (recomendado)", "solo_mouse": "Solo mouse",
                "multimedia": "Videos y música", "personalizado": "Personalizado"}
PRESET_INFO = {
    "estandar": "Stick derecho: puntero · stick izquierdo: rueda · R2 o clic del panel: clic · L2: clic derecho · "
                "✕: Enter · ○: Esc · cruceta: flechas.",
    "solo_mouse": "Solo el puntero y los clics: R2 o clic del panel: clic · L2: clic derecho · R3: clic central. "
                  "Los demás botones no hacen nada.",
    "multimedia": "Como Estándar, y además △: reproducir/pausa · L1 / R1: pista anterior / siguiente.",
    "personalizado": "Elige qué hace cada botón.",
}


def preset_of(cfg):
    """Perfil que coincide con la configuración (o "personalizado")."""
    for key, p in PRESETS.items():
        if (cfg.get("mouse_stick"), cfg.get("mouse_rueda"), bool(cfg.get("mouse_panel")),
                cfg.get("mouse_botones")) == (p["stick"], p["rueda"], p["panel"], p["botones"]):
            return key
    return "personalizado"


STICKS = {"derecho": "Stick derecho", "izquierdo": "Stick izquierdo", "ninguno": "Ninguno"}

# --- SendInput ---
ULONG_PTR = ctypes.c_size_t


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class _U(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


_user32 = ctypes.WinDLL("user32", use_last_error=True)
_user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
_user32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
MOUSE_MOVE, MOUSE_WHEEL, MOUSE_HWHEEL = 0x0001, 0x0800, 0x01000
_MOUSE_FLAGS = {"izq": (0x0002, 0x0004), "der": (0x0008, 0x0010), "centro": (0x0020, 0x0040)}
KEYUP, KEY_EXTENDED = 0x0002, 0x0001


def _send(inp):
    _user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def mouse_move(dx, dy):
    inp = INPUT(type=0)
    inp.u.mi = MOUSEINPUT(int(dx), int(dy), 0, MOUSE_MOVE, 0, 0)
    _send(inp)


def mouse_wheel(amount, horizontal=False):
    inp = INPUT(type=0)
    inp.u.mi = MOUSEINPUT(0, 0, ctypes.c_uint32(int(amount)).value, MOUSE_HWHEEL if horizontal else MOUSE_WHEEL, 0, 0)
    _send(inp)


def do_action(action, down):
    """Presionar (down=True) o soltar una acción de ACTIONS."""
    a = ACTIONS.get(action)
    if not a:
        return
    if a[0] == "mouse":
        inp = INPUT(type=0)
        inp.u.mi = MOUSEINPUT(0, 0, 0, _MOUSE_FLAGS[a[1]][0 if down else 1], 0, 0)
    else:
        vk, ext = a[1], a[2]
        flags = (0 if down else KEYUP) | (KEY_EXTENDED if ext else 0)
        inp = INPUT(type=1)
        inp.u.ki = KEYBDINPUT(vk, _user32.MapVirtualKeyW(vk, 0), flags, 0, 0)
    _send(inp)


def stick_speed(value, deadzone=0.15):
    """-1..1 con zona muerta y curva (movimientos finos con poca inclinación)."""
    v = (value - 128) / 127
    m = min(1.0, max(0.0, (abs(v) - deadzone) / (1 - deadzone)))
    return m * m * (1 if v > 0 else -1)


# Atajos del control (siempre activos, con o sin modo mouse): combinación de botones -> opción que se alterna.
# Los elige el usuario (config "atajos"). PS + Share no se permite: pone el DS4 en modo emparejar.
SHORT_NAMES = {"PS": "PS", "panel": "panel táctil", "share": "Share", "options": "Options",   # primero los "modificadores"
               "L1": "L1", "R1": "R1", "L2b": "L2", "R2b": "R2", "L3": "L3", "R3": "R3",
               "equis": "✕", "circulo": "○", "cuadrado": "□", "triangulo": "△",
               "arriba": "↑", "abajo": "↓", "izquierda": "←", "derecha": "→"}
COMBO_WAIT_S = 0.18
VOLUME_REPEAT_S = (0.45, 0.12)   # volumen manteniendo el atajo: primera repetición y las siguientes          # en modo mouse, cuánto se espera a ver si un botón empieza un atajo


def combo_order(buttons):
    order = list(SHORT_NAMES)
    return sorted(buttons, key=lambda b: order.index(b) if b in order else 99)


def combo_text(buttons, translate=lambda s: s):
    """['panel', 'L1'] -> 'panel táctil + L1' (vacío = sin atajo)."""
    return " + ".join(translate(SHORT_NAMES.get(b, b)) for b in combo_order(buttons))


def combo_problem(buttons, others=()):
    """Motivo por el que una combinación no sirve (en español, para t()), o None."""
    if len(set(buttons)) < 2:
        return "Usa al menos 2 botones, para no activarlo sin querer al jugar."
    if {"PS", "share"} <= set(buttons):
        return "PS + Share no se puede usar: pone el control en modo emparejar."
    if any(set(buttons) == set(o) for o in others if o):
        return "Esa combinación ya la usa otro atajo."
    return None


class Mapper:
    """Hilo que lee el DS4 y lo traduce a mouse/teclado según la configuración."""

    def __init__(self, on_toggle=None, log=print, on_battery=None):
        self.on_toggle = on_toggle          # aviso al usar un atajo: on_toggle(clave, activo)
        self.on_battery = on_battery        # batería: on_battery(porcentaje, cargando)
        self.log = log
        self.stop = threading.Event()
        self.thread = None

    def start(self):
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        """Una sesión (hilo) por control que se usa para jugar: el del audio y, con la opción experimental de
        2 controles, también el segundo."""
        import ds4_config as conf
        import ds4_multi
        from ds4_xbox import write_status
        sessions = {}                    # ruta -> (hilo, número de control, aviso para terminar)
        while not self.stop.is_set():
            try:
                want = {p: slot for slot, (p, _ser) in enumerate(ds4_multi.players(conf.load()), start=1)}
            except Exception as exc:  # noqa: BLE001 - nunca tumbar la bandeja
                self.log(f"Mouse/teclas: error {exc!r}")
                want = {}
            if not want:
                write_status("sin_control")
            for p, (th, slot, quit_) in list(sessions.items()):
                if not th.is_alive():
                    del sessions[p]
                elif want.get(p) != slot:
                    quit_.set()          # ya no se usa (o cambió de número): termina y se vuelve a abrir
            for p, slot in want.items():
                if p not in sessions:
                    quit_ = threading.Event()
                    th = threading.Thread(target=self._safe_session, args=(p, slot, quit_), daemon=True)
                    sessions[p] = (th, slot, quit_)
                    th.start()
            self.stop.wait(2)
        for _th, _slot, quit_ in sessions.values():
            quit_.set()

    def _safe_session(self, path, slot, quit_):
        try:
            self._session(path, slot, quit_)
        except Exception as exc:  # noqa: BLE001 - nunca tumbar la bandeja
            self.log(f"Mouse/teclas (control {slot}): error {exc!r}")

    def _session(self, path, slot=1, quit_=None):
        import ds4_config as conf
        from ds4_audio import enable_full_mode
        from probe_ds4 import FILE_SHARE_RW, GENERIC_READ, GENERIC_WRITE, INVALID, OPEN_EXISTING, k32
        h = k32.CreateFileW(path, GENERIC_READ | GENERIC_WRITE, FILE_SHARE_RW, None, OPEN_EXISTING, 0, None)
        if h == INVALID:
            return
        enable_full_mode(h)
        buf = ctypes.create_string_buffer(547)
        n = wintypes.DWORD()
        cfg, cfg_mtime, next_cfg = conf.load(), conf.mtime(), 0.0
        held = {}                        # botón -> acción presionada (para soltar la misma)
        pending = {}                     # botón -> momento en que se apretó (¿empieza un atajo?)
        prev = set()
        prev_mapped = set()              # botones ya tratados (no repetir la acción mientras se mantienen)
        repeat_at = {}                   # atajo de volumen -> cuándo repetir el paso si se mantiene
        acc = [0.0, 0.0, 0.0]            # restos de movimiento y rueda
        last_touch = None
        batt, next_batt, batt_written = None, 0.0, 0.0
        from ds4_xbox import RumbleOut, XboxPad, write_status
        xbox, rumble_out = XboxPad(self.log), RumbleOut(h, slot, path)     # control de Xbox virtual (ds4_xbox.py)
        second = slot != 1               # segundo control: solo juego (sin atajos ni mouse), con su propia luz
        light2 = None
        xbox_retry, xbox_state, xbox_written = 0.0, None, 0.0
        t_prev = time.perf_counter()
        try:
            while not self.stop.is_set() and not (quit_ and quit_.is_set()):
                if not k32.ReadFile(h, buf, len(buf), ctypes.byref(n), None):
                    break
                st = parse_state(buf.raw[:n.value])
                if st is None:
                    continue
                now = time.perf_counter()
                dt, t_prev = min(0.05, now - t_prev), now
                if st["estado"] is not None and now >= next_batt:      # batería: una vez por segundo
                    next_batt = now + 1.0
                    b = conf.battery_from_state(st["estado"])
                    if b != batt or now - batt_written >= 5:
                        conf.write_battery(*b, slot=slot)
                        batt_written = now
                        if b != batt and self.on_battery:
                            if second:
                                self.on_battery(*b, slot=slot)
                            else:
                                self.on_battery(*b)
                        batt = b
                    if second:           # su luz (con audio en los 2 la pone el envío)
                        low = conf.battery_low({"pct": batt[0], "cargando": batt[1]})
                        rgb = conf.light_rgb(conf.LOW_BATTERY_COLOR, max(cfg["brillo"], 60)) if low else \
                            conf.light_rgb(cfg.get("color_control2") or "ff2020", cfg["brillo"])
                        if tuple(rgb) != light2:
                            light2 = tuple(rgb)
                            rumble_out.set_light(rgb, now)
                if now >= next_cfg:
                    next_cfg = now + 0.5
                    m = conf.mtime()
                    if m != cfg_mtime:
                        cfg, cfg_mtime = conf.load(), m
                pressed = st["botones"]
                # Atajos: se disparan cuando la combinación queda completa (no mientras se mantiene).
                # (en pausa mientras la ventana graba una combinación nueva)
                # Con mouse y teclas activado no hay atajos de volumen: L2/R2 y el panel hacen clic.
                combos = {} if second or time.time() < cfg.get("atajos_pausa", 0) else \
                    {k: set(v) for k, v in cfg["atajos"].items() if len(v) >= 2
                     and not (cfg["mouse_activo"] and k in conf.VOLUME_SHORTCUTS)}
                in_combo = set()
                for key, need in combos.items():
                    if need <= pressed:
                        in_combo |= need
                        if key in conf.VOLUME_SHORTCUTS:     # volumen: un paso, y se repite si se mantiene
                            if not need <= prev:
                                repeat_at[key] = now + VOLUME_REPEAT_S[0]
                            elif now >= repeat_at.get(key, float("inf")):
                                repeat_at[key] = now + VOLUME_REPEAT_S[1]
                            else:
                                continue
                            cfg = conf.step_volume(conf.VOLUME_SHORTCUTS[key])
                            cfg_mtime = conf.mtime()
                            continue
                        if not need <= prev:
                            cfg = conf.load()            # lo último (la ventana o el menú pudieron cambiarlo)
                            cfg[key] = not cfg[key]
                            conf.save(cfg)
                            cfg_mtime = conf.mtime()
                            self.log(f"{key} = {cfg[key]} con {combo_text(need)}")
                            if self.on_toggle:
                                self.on_toggle(key, cfg[key])
                prev = pressed
                # Control de Xbox virtual: se crea al activarlo; en pausa (todo suelto) con mouse y teclas.
                if cfg.get("xbox_activo"):
                    if not xbox.active and now >= xbox_retry:
                        xbox_retry = now + 5
                        xbox.open()
                elif xbox.active:
                    xbox.close()
                mouse_on = cfg["mouse_activo"] and not second      # el mouse es solo del control del audio
                if xbox.active:
                    if mouse_on:
                        xbox.neutral()
                    else:
                        xbox.update(st, in_combo, bool(cfg.get("xbox_panel")), now)
                r = xbox.pending_rumble(bool(cfg.get("xbox_vibracion")) and not mouse_on, now)
                if r:
                    rumble_out.send(*r, now)
                state = ("pausa" if mouse_on else "activo") if xbox.active else \
                    ("error" if cfg.get("xbox_activo") and xbox.error else "apagado")
                if not second and (state != xbox_state or now - xbox_written >= 5):
                    write_status(state, xbox.error if state == "error" else None)
                    xbox_state, xbox_written = state, now
                if not mouse_on:
                    for btn, action in held.items():
                        do_action(action, False)
                    held.clear()
                    pending.clear()
                    last_touch = None
                    continue
                mapping = cfg["mouse_botones"]
                members = set().union(*combos.values()) if combos else set()
                for btn in set(held) - pressed:
                    do_action(held.pop(btn), False)
                for btn in list(pending):
                    action = mapping.get(btn, "(nada)")
                    if btn in in_combo:                  # era parte de un atajo: no hace su acción
                        del pending[btn]
                    elif btn not in pressed:             # toque corto: apretar y soltar
                        del pending[btn]
                        do_action(action, True)
                        do_action(action, False)
                    elif now - pending[btn] >= COMBO_WAIT_S:
                        del pending[btn]
                        do_action(action, True)
                        held[btn] = action
                for btn in pressed - set(held) - set(pending) - in_combo - prev_mapped:
                    action = mapping.get(btn, "(nada)")
                    if not ACTIONS.get(action):
                        continue
                    if btn in members:                   # podría empezar un atajo: esperar un poco
                        pending[btn] = now
                    else:
                        do_action(action, True)
                        held[btn] = action
                prev_mapped = pressed
                speed = 200 + 2000 * cfg["mouse_velocidad"] / 100        # px/s a tope
                stick = cfg["mouse_stick"]
                if stick != "ninguno":
                    kx, ky = ("rx", "ry") if stick == "derecho" else ("lx", "ly")
                    acc[0] += stick_speed(st[kx]) * speed * dt
                    acc[1] += stick_speed(st[ky]) * speed * dt
                wheel = cfg["mouse_rueda"]
                if wheel != "ninguno" and wheel != stick:
                    ky = "ry" if wheel == "derecho" else "ly"
                    acc[2] += -stick_speed(st[ky]) * 1200 * dt           # 120 = una "muesca"
                if cfg["mouse_panel"] and st["toque"]:
                    fid, x, y = st["toque"]
                    if last_touch and last_touch[0] == fid:
                        k = 0.4 + 1.6 * cfg["mouse_velocidad"] / 100
                        acc[0] += (x - last_touch[1]) * k
                        acc[1] += (y - last_touch[2]) * k
                    last_touch = (fid, x, y)
                else:
                    last_touch = None
                mx, my = int(acc[0]), int(acc[1])
                if mx or my:
                    mouse_move(mx, my)
                    acc[0] -= mx
                    acc[1] -= my
                if abs(acc[2]) >= 30:
                    w = int(acc[2])
                    mouse_wheel(w)
                    acc[2] -= w
        finally:
            for action in held.values():
                do_action(action, False)
            xbox.close()
            try:
                r = xbox.pending_rumble(False, time.perf_counter())
                if r:
                    rumble_out.send(*r, time.perf_counter())
            except OSError:
                pass
            rumble_out.close()
            if not second:
                write_status("sin_control")
            k32.CloseHandle(h)
