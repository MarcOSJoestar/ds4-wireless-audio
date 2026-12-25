"""Configuración por juego: al abrirse un juego de la lista se aplican sus opciones (control de Xbox, mouse y
teclas, vibración) y al cerrarse se vuelve a lo que había.

La lista vive en config.json ("juegos"); lo que estaba antes de aplicar un perfil se anota aparte, en
juego_activo.json (la ventana de configuración guarda config.json entero y no debe pisarlo). Si la bandeja
se cierra mal con un perfil puesto, al abrir de nuevo se devuelve todo.
"""
import ctypes
import json
import os
import threading
import time
from ctypes import wintypes

# Opción del juego -> clave de config.json. Cada una: "igual" (no tocar), "si" o "no".
SETTINGS = {"xbox": "xbox_activo", "mouse": "mouse_activo", "vibracion": "xbox_vibracion"}
SETTING_NAMES = {"xbox": "Control de Xbox", "mouse": "Mouse y teclas", "vibracion": "Vibración de los juegos"}
CHOICES = {"igual": "Sin cambiar", "si": "Activado", "no": "Desactivado"}
CHECK_S = 2.0

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)
user32 = ctypes.WinDLL("user32", use_last_error=True)
k32.OpenProcess.restype = wintypes.HANDLE


def new_game(path, name=None):
    return {"nombre": name or os.path.splitext(os.path.basename(path))[0], "exe": path,
            "xbox": "si", "mouse": "no", "vibracion": "igual"}


def exe_path(pid):
    h = k32.OpenProcess(0x1000, False, pid)              # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(len(buf))
        return buf.value if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)) else None
    finally:
        k32.CloseHandle(h)


def running_exes():
    """Rutas (en minúsculas) de los programas abiertos."""
    arr = (wintypes.DWORD * 4096)()
    got = wintypes.DWORD()
    if not psapi.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(got)):
        return set()
    out = set()
    for pid in arr[:got.value // ctypes.sizeof(wintypes.DWORD)]:
        if pid:
            p = exe_path(pid)
            if p:
                out.add(p.lower())
    return out


def is_running(game, running):
    path = (game.get("exe") or "").lower()
    if path in running:
        return True
    # Si el juego se movió de carpeta (o se reinstaló en otra), basta el nombre del .exe.
    if path and not os.path.exists(game["exe"]):
        base = os.path.basename(path)
        return any(os.path.basename(r) == base for r in running)
    return False


def open_windows():
    """[(nombre de la ventana, ruta del .exe)] de los programas con ventana visible (para elegir un juego)."""
    found = {}
    me = os.getpid()

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd) or user32.GetWindow(hwnd, 4):     # 4 = GW_OWNER (diálogos)
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        if not n:
            return True
        title = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, title, n + 1)
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == me:
            return True
        path = exe_path(pid.value)
        if path and "\\windows\\" not in path.lower() and path.lower() not in found:
            found[path.lower()] = (title.value, path)
        return True

    user32.EnumWindows(cb, 0)
    return sorted(found.values(), key=lambda x: x[0].lower())


# ---------- lo que hace la bandeja ----------
def _active_path():
    import ds4_config as conf
    return os.path.join(conf.CONFIG_DIR, "juego_activo.json")


def active_game():
    """{"nombre", "exe", "antes": {clave: valor}} del perfil puesto ahora, o None."""
    try:
        with open(_active_path(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _set_active(data):
    path = _active_path()
    if data is None:
        try:
            os.remove(path)
        except OSError:
            pass
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


def changes_for(game):
    """{clave de config: valor} que pide el juego (sin las opciones "Sin cambiar")."""
    return {key: game.get(opt) == "si" for opt, key in SETTINGS.items() if game.get(opt) in ("si", "no")}


class GameWatcher:
    """Hilo de la bandeja: mira cada 2 s qué juegos de la lista están abiertos."""

    def __init__(self, log=print, on_change=None):
        self.log = log
        self.on_change = on_change          # on_change(nombre, aplicado: bool, cambios: dict)
        self.stop = threading.Event()

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while not self.stop.is_set():
            try:
                self.check()
            except Exception as exc:  # noqa: BLE001 - nunca tumbar la bandeja
                self.log(f"Juegos: error {exc!r}")
            self.stop.wait(CHECK_S)

    def check(self, running=None):
        import ds4_config as conf
        cfg = conf.load()
        games = cfg.get("juegos") or []
        act = active_game()
        if running is None:
            running = running_exes() if (games and cfg.get("perfiles_juego", True)) or act else set()
        if act:
            game = next((g for g in games if (g.get("exe") or "").lower() == (act.get("exe") or "").lower()), None)
            still = cfg.get("perfiles_juego", True) and game is not None and is_running(game, running)
            if still:
                return
            self.restore(cfg, act)
        if not cfg.get("perfiles_juego", True):
            return
        for game in games:
            if is_running(game, running):
                self.apply(cfg, game)
                return

    def apply(self, cfg, game):
        import ds4_config as conf
        changes = changes_for(game)
        before = {k: cfg.get(k) for k in changes}
        _set_active({"nombre": game.get("nombre"), "exe": game.get("exe"), "antes": before})
        if any(cfg.get(k) != v for k, v in changes.items()):
            cfg.update(changes)
            conf.save(cfg)
        self.log(f"Juego abierto: {game.get('nombre')} -> {changes}")
        if self.on_change:
            self.on_change(game.get("nombre"), True, changes)

    def restore(self, cfg, act):
        import ds4_config as conf
        before = act.get("antes") or {}
        _set_active(None)
        if any(cfg.get(k) != v for k, v in before.items()):
            cfg.update(before)
            conf.save(cfg)
        self.log(f"Juego cerrado: {act.get('nombre')} -> de vuelta {before}")
        if self.on_change:
            self.on_change(act.get("nombre"), False, before)
