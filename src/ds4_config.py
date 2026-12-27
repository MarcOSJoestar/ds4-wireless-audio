"""Configuración de DS4 Wireless Audio, compartida por la bandeja, la ventana y el envío de audio.

Se guarda en %LOCALAPPDATA%\\DS4Audio\\config.json.
"""
import json
import os
import time

CONFIG_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.dirname(os.path.abspath(__file__))), "DS4Audio")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")

# Perfiles medidos en este PC (ver ds4-bt-audio-working-format en la memoria del proyecto).
# El DS4 elige la salida por el formato: mono -> parlante, dual -> audífonos.
SPEAKER_PRESETS = {
    "sin_cortes":  {"nombre": "Sin cortes (recomendado)", "mono": True, "bitpool": 12, "report": "12"},
    "equilibrado": {"nombre": "Equilibrado", "mono": True, "bitpool": 18, "report": "12"},
    "calidad":     {"nombre": "Máxima calidad (puede cortarse)", "mono": True, "bitpool": 25, "report": "13"},
}
HEADPHONE_PRESETS = {
    "calidad":     {"nombre": "Máxima calidad, como la PS4 (recomendado)", "mono": False, "bitpool": 25, "report": "14"},
    "equilibrado": {"nombre": "Equilibrado", "mono": False, "bitpool": 21, "report": "13"},
    "sin_cortes":  {"nombre": "Menos datos (si se corta)", "mono": False, "bitpool": 12, "report": "12"},
}
# Con 2 o más DS4 conectados el Bluetooth del PC se reparte: menos datos = menos cortes.
MULTI_QUALITY = {"igual": "Igual que siempre", "menos": "Un poco menos (menos cortes)",
                 "minima": "La más liviana (casi sin cortes)"}
PRESET_ORDER = ("calidad", "equilibrado", "sin_cortes")     # de más datos a menos (parlante y audífonos)


def preset_for(key, level, controllers):
    """Clave de calidad a usar: la elegida, o más liviana si hay 2+ controles y así se pidió."""
    if controllers < 2 or level not in ("menos", "minima") or key not in PRESET_ORDER:
        return key
    if level == "minima":
        return PRESET_ORDER[-1]
    return PRESET_ORDER[min(len(PRESET_ORDER) - 1, PRESET_ORDER.index(key) + 1)]


MODES = {"auto": "Automático (según los audífonos)", "parlante": "Siempre el parlante",
         "audifonos": "Siempre los audífonos"}

MIC_NAME = "Micrófono DS4 Wireless"   # nombre en Windows del micrófono del control (modo mic_windows)

DEFAULTS = {
    "modo": "auto",
    "perfil_parlante": "sin_cortes",
    "perfil_audifonos": "calidad",
    "volumen_parlante": 64,      # 0-79
    "volumen_audifonos": 60,     # 0-79 (por encima de SAFE_HP_VOLUME hay que confirmarlo)
    "ganancia": 0.7,             # antes de codificar; menos = menos saturación
    "color_parlante": "00C000",
    "color_audifonos": "C000FF",
    "brillo": 25,                # % (0 = luz apagada)
    "luz_patron": "fijo",        # efecto de la luz (LIGHT_PATTERNS)
    "entrada": "CABLE Output",
    "ganancia_mic": 50,          # % de la ganancia máxima del micrófono del DS4 (100 % satura la voz)
    "silenciar_audio": False,    # volumen del parlante y audífonos a 0 (en el control)
    "silenciar_mic": False,      # micrófono con ganancia 0 y sin entregar audio
    "mic_windows": True,         # el micrófono del control como micrófono de Windows (Discord, juegos): ds4_routing
    "mic_hifi": False,           # con mic_windows: la voz por Hi-Fi Cable (sin silenciar los parlantes del PC)
    "tamano_texto": 100,         # % del tamaño de las letras (100, 125, 150, 175)
    "tema": "auto",              # auto (como Windows) / claro / oscuro / calido
    "alto_contraste": False,     # fondo negro, texto blanco, bordes amarillos
    "daltonismo": False,         # azul/naranja (Okabe-Ito) en vez de verde/rojo
    "idioma": "auto",            # "auto" = el de Windows; o es, en, pt, fr, de, it, ja, zh, ko, ru, th, sv, pl, tr
    "overlay": True,            # cartel semitransparente en pantalla mientras algo está silenciado
    "overlay_posicion": "arriba_derecha",
    "mover_audio_apps": True,
    "calidad_multi": "igual",    # calidad con 2+ DS4 conectados: igual / menos / minima (MULTI_QUALITY)
    # Dos controles a la vez (experimental, ds4_multi.py).
    "multi_activo": False,
    "multi_modo": "jugar",       # elegir / jugar / audio_dos
    "control_audio": "",         # serie del control que lleva el audio ("" = el primero que aparezca)
    "color_control2": "ff2020",  # luz del segundo control
    "perfiles_juego": True,      # aplicar la configuración de cada juego de la lista mientras está abierto
    "juegos": None,              # [{nombre, exe, xbox, mouse, vibracion}] (ds4_games.py); None = ninguno   # al abrir: pasar al control los programas que sonaban por la salida anterior
    "notificaciones": True,     # avisos de Windows: DS4 detectado / desconectado / apagado / audio
    "renombrar_salida": True,    # mostrar el cable en Windows como «Audífonos Wireless DS4 (DualShock 4)»
    "nombre_salida": "Audífonos Wireless DS4",
    "apagado_auto": False,       # apagar el control si no se usa
    "apagado_min": 10,           # minutos sin sonido, sin voz en el micrófono y sin tocar botones/sticks
    # El control como mouse y teclado (ds4_input.py); también se alterna con un atajo del control.
    "mouse_activo": False,
    "mouse_stick": "derecho",    # stick que mueve el puntero: derecho / izquierdo / ninguno
    "mouse_rueda": "izquierdo",  # stick que hace de rueda (vertical)
    "mouse_panel": True,         # el panel táctil mueve el puntero como un touchpad
    "mouse_velocidad": 50,       # %
    "mouse_botones": None,       # botón -> acción; None = DEFAULT_MAP de ds4_input
    # El control como un control de Xbox virtual (ds4_xbox.py), para juegos fuera de Steam.
    "xbox_activo": False,
    "xbox_vibracion": True,      # la vibración que pide el juego llega al DS4
    "xbox_panel": False,         # el clic del panel táctil hace de botón Back/View
    # Atajos del control: opción que se alterna -> botones que hay que apretar juntos ([] = sin atajo).
    # Sin PS por defecto: Steam usa PS + botón para sus propios atajos.
    "atajos": None,
    "atajos_pausa": 0,
    "volumen_alto_hasta": 0,     # time.time() hasta el que vale la confirmación de volumen alto (audífonos)
    "volumen_cambio": 0,         # time.time() del último cambio de volumen con el control (para el cartel)
    "volumen_tope": 0,           # time.time() en que el control quiso pasar el nivel recomendado sin confirmar           # hasta cuándo (time.time()) no se disparan: la ventana está grabando uno
}
DEFAULT_SHORTCUTS = {"silenciar_mic": ["panel", "L1"], "silenciar_audio": ["panel", "R1"],
                     "mouse_activo": ["panel", "options"], "xbox_activo": [],
                     "volumen_bajar": ["panel", "L2b"], "volumen_subir": ["panel", "R2b"]}
VOLUME_SHORTCUTS = {"volumen_bajar": -1, "volumen_subir": 1}    # no se alternan: suben o bajan un paso
VOLUME_STEP = 4                  # de 0-79 (~5 %)

# Cuidado del oído (como los celulares, norma EN 50332): pasar de este volumen en los audífonos pide
# confirmación, que vale HIGH_VOLUME_HOURS. Sin confirmar, el envío no pasa de aquí.
SAFE_HP_VOLUME = 60              # de 79 (~75 %)
HIGH_VOLUME_HOURS = 20
IDLE_MINUTES = (1, 5, 10, 15, 20, 30, 45, 60)

# Prueba de micrófono: la ventana escribe aquí el puerto UDP donde quiere recibir las tramas SBC y lo
# renueva cada segundo; el envío de audio arma el micrófono mientras el archivo esté fresco.
MIC_REQUEST_PATH = os.path.join(CONFIG_DIR, "mic_prueba.json")
MIC_REQUEST_TTL = 3.0
STREAM_MUTEX = "Local\\DS4WirelessAudioStream"     # existe mientras ds4_audio.py está enviando


# Batería del control: la anota la bandeja (que lee el control todo el tiempo) y la leen la ventana y el envío.
BATTERY_PATH = os.path.join(CONFIG_DIR, "bateria.json")
LOW_BATTERY_PCT = 5          # aviso y luz roja
LOW_BATTERY_RESET_PCT = 25   # volver a avisar solo después de cargar o de subir de aquí (5↔15 % titila)
BATTERY_STALE_S = 15         # sin datos recientes = control desconectado
LOW_BATTERY_COLOR = "ff0000"


def battery_from_state(s):
    """(porcentaje, cargando) desde el byte de estado del reporte del DS4."""
    level, charging = s & 0x0F, bool(s & 0x10)
    return (min(100, level * 10) if charging else min(100, level * 10 + 5)), charging


def battery_path(slot=1):
    """bateria.json = control del audio; bateria2.json = segundo control (opción experimental)."""
    return BATTERY_PATH if slot == 1 else os.path.join(CONFIG_DIR, f"bateria{slot}.json")


def write_battery(pct, charging, slot=1):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        path = battery_path(slot)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"pct": pct, "cargando": charging, "t": time.time()}, f)
        os.replace(tmp, path)
    except OSError:
        pass


def battery(slot=1):
    """{pct, cargando} del control conectado, o None si no hay datos recientes."""
    try:
        with open(battery_path(slot), encoding="utf-8") as f:
            b = json.load(f)
        return b if time.time() - float(b.get("t", 0)) < BATTERY_STALE_S else None
    except (OSError, ValueError, TypeError):
        return None


def battery_low(b):
    return bool(b) and not b.get("cargando") and int(b.get("pct", 100)) <= LOW_BATTERY_PCT


# Órdenes al envío en curso (vibración): el envío escucha en un puerto UDP y lo anota aquí.
STREAM_INFO_PATH = os.path.join(CONFIG_DIR, "envio.json")


def write_stream_info(port, output=None, mirror=None):
    """`mirror`: ruta del segundo control si el envío también le manda audio (para pedirle la vibración)."""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    tmp = STREAM_INFO_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"puerto_comandos": port, "pid": os.getpid(), "salida": output, "espejo": mirror}, f)
    os.replace(tmp, STREAM_INFO_PATH)


def stream_info():
    """Lo que publicó el envío en curso ({puerto_comandos, pid, salida}), o None."""
    try:
        with open(STREAM_INFO_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def clear_stream_info():
    try:
        os.remove(STREAM_INFO_PATH)
    except OSError:
        pass


def stream_command_port():
    """Puerto de órdenes del envío, o None si el envío no está corriendo."""
    if not stream_running():
        return None
    try:
        with open(STREAM_INFO_PATH, encoding="utf-8") as f:
            return int(json.load(f)["puerto_comandos"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def rumble_packet(strong, weak, ms, slot=1):
    """Orden de vibración: motor fuerte (izq.) y suave (der.) 0-255, durante `ms` milisegundos.
    `slot` 2 = el segundo control (solo si el envío también le manda audio)."""
    return b"R" + bytes([max(0, min(255, int(strong))), max(0, min(255, int(weak)))]) + \
        max(0, min(65535, int(ms))).to_bytes(2, "little") + (bytes([2]) if slot == 2 else b"")


def speaker_volume(cfg):
    return 0 if cfg.get("silenciar_audio") else max(0, min(79, int(cfg["volumen_parlante"])))


def high_volume_ok(cfg):
    """¿Está vigente la confirmación de volumen alto en los audífonos?"""
    return time.time() < float(cfg.get("volumen_alto_hasta") or 0)


def headphone_volume(cfg):
    if cfg.get("silenciar_audio"):
        return 0
    vol = max(0, min(79, int(cfg["volumen_audifonos"])))
    return vol if high_volume_ok(cfg) else min(vol, SAFE_HP_VOLUME)


def step_volume(direction):
    """Subir (1) o bajar (-1) un paso el volumen de la salida en uso (audífonos o parlante). Devuelve la config.
    Sin confirmación, los audífonos no pasan del nivel recomendado (y se anota para avisar en pantalla)."""
    cfg = load()
    info = stream_info() or {}
    key = "volumen_audifonos" if info.get("salida") == "audifonos" else "volumen_parlante"
    cur = max(0, min(79, int(cfg[key])))
    limit = 79
    if key == "volumen_audifonos" and not high_volume_ok(cfg):
        limit = SAFE_HP_VOLUME
        cur = min(cur, limit)
    new = max(0, min(limit, cur + direction * VOLUME_STEP))
    if direction > 0 and cur + VOLUME_STEP > limit:
        cfg["volumen_tope"] = time.time()
    cfg[key] = new
    cfg["volumen_cambio"] = time.time()
    save(cfg)
    return cfg


def active_volume_percent(cfg):
    """Volumen efectivo (%) de la salida en uso, para mostrarlo en pantalla."""
    info = stream_info() or {}
    vol = headphone_volume(cfg) if info.get("salida") == "audifonos" else speaker_volume(cfg)
    return round(vol * 100 / 79)


def mic_gain(cfg):
    """Byte de ganancia del micrófono para el control (0 si está silenciado)."""
    return 0 if cfg.get("silenciar_mic") else mic_gain_byte(cfg["ganancia_mic"])


def mic_gain_byte(percent):
    return round(max(0, min(100, percent)) * 0x40 / 100)


def write_mic_request(port):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    tmp = MIC_REQUEST_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"puerto": port}, f)
    os.replace(tmp, MIC_REQUEST_PATH)


def clear_mic_request():
    try:
        os.remove(MIC_REQUEST_PATH)
    except OSError:
        pass


def mic_request_port():
    """Puerto pedido por la ventana, o None si no hay pedido o quedó viejo (ventana cerrada)."""
    import time
    try:
        if time.time() - os.path.getmtime(MIC_REQUEST_PATH) > MIC_REQUEST_TTL:
            return None
        with open(MIC_REQUEST_PATH, encoding="utf-8") as f:
            return int(json.load(f)["puerto"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def stream_running():
    import ctypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenMutexW.restype = ctypes.c_void_p
    h = k32.OpenMutexW(0x00100000, False, STREAM_MUTEX)    # SYNCHRONIZE
    if h:
        k32.CloseHandle(ctypes.c_void_p(h))
        return True
    return False


def load():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            cfg.update({k: v for k, v in json.load(f).items() if k in DEFAULTS})
    except (OSError, ValueError):
        pass
    if not isinstance(cfg.get("mouse_botones"), dict):
        from ds4_input import DEFAULT_MAP
        cfg["mouse_botones"] = dict(DEFAULT_MAP)
    shortcuts = cfg.get("atajos") if isinstance(cfg.get("atajos"), dict) else {}
    cfg["atajos"] = {k: list(shortcuts.get(k, v)) for k, v in DEFAULT_SHORTCUTS.items()}
    return cfg


def save(cfg):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    tmp = CONFIG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({k: cfg[k] for k in DEFAULTS}, f, indent=2, ensure_ascii=False)
    os.replace(tmp, CONFIG_PATH)


def mtime():
    try:
        return os.path.getmtime(CONFIG_PATH)
    except OSError:
        return 0.0


# Efectos de la luz. Los parpadeos los hace el mismo control (bytes 11 y 12 del reporte 0x11, en ~10 ms);
# respiración y arcoíris los anima el envío de audio (un reporte de control cada 0,1 s).
LIGHT_PATTERNS = {"fijo": "Fija (recomendado)", "respirar": "Respiración (sube y baja suave)",
                  "lento": "Parpadeo lento", "rapido": "Parpadeo rápido", "arcoiris": "Arcoíris"}
LIGHT_FLASH = {"lento": (60, 60), "rapido": (12, 12)}     # (encendida, apagada) en unidades de ~10 ms
LIGHT_ANIMATED = ("respirar", "arcoiris")


def light_frame(cfg, base_rgb, t):
    """Color de la luz en el instante t (segundos) para los efectos animados."""
    import colorsys
    import math
    if cfg.get("luz_patron") == "arcoiris":
        r, g, b = colorsys.hsv_to_rgb((t / 6.0) % 1.0, 1.0, max(0, min(100, cfg["brillo"])) / 100)
        return bytes(round(c * 255) for c in (r, g, b))
    k = 0.12 + 0.88 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 3.0))     # respiración: un ciclo cada 3 s
    return bytes(round(c * k) for c in base_rgb)


def light_rgb(hex_color, brightness):
    """Color con el brillo aplicado, como tupla (r, g, b)."""
    r, g, b = bytes.fromhex(hex_color)
    k = max(0, min(100, brightness)) / 100
    return tuple(round(c * k) for c in (r, g, b))
