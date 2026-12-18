"""Configuración de DS4 Wireless Audio, compartida por la bandeja, la ventana y el envío de audio.

Se guarda en %LOCALAPPDATA%\\DS4Audio\\config.json.
"""
import json
import os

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
MODES = {"auto": "Automático (según los audífonos)", "parlante": "Siempre el parlante",
         "audifonos": "Siempre los audífonos"}

DEFAULTS = {
    "modo": "auto",
    "perfil_parlante": "sin_cortes",
    "perfil_audifonos": "calidad",
    "volumen_parlante": 64,      # 0-79
    "volumen_audifonos": 67,     # 0-79
    "ganancia": 0.7,             # antes de codificar; menos = menos saturación
    "color_parlante": "00C000",
    "color_audifonos": "C000FF",
    "brillo": 25,                # % (0 = luz apagada)
    "entrada": "CABLE Output",
    "ganancia_mic": 50,          # % de la ganancia máxima del micrófono del DS4 (100 % satura la voz)
    "apagado_auto": False,       # apagar el control si no se usa
    "apagado_min": 10,           # minutos sin sonido, sin voz en el micrófono y sin tocar botones/sticks
}
IDLE_MINUTES = (1, 5, 10, 15, 20, 30, 45, 60)

# Prueba de micrófono: la ventana escribe aquí el puerto UDP donde quiere recibir las tramas SBC y lo
# renueva cada segundo; el envío de audio arma el micrófono mientras el archivo esté fresco.
MIC_REQUEST_PATH = os.path.join(CONFIG_DIR, "mic_prueba.json")
MIC_REQUEST_TTL = 3.0
STREAM_MUTEX = "Local\\DS4WirelessAudioStream"     # existe mientras ds4_audio.py está enviando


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


def light_rgb(hex_color, brightness):
    """Color con el brillo aplicado, como tupla (r, g, b)."""
    r, g, b = bytes.fromhex(hex_color)
    k = max(0, min(100, brightness)) / 100
    return tuple(round(c * k) for c in (r, g, b))
