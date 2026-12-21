"""Dos controles a la vez (experimental).

Sin la opción experimental se usa el primer DS4 que aparezca, como siempre. Con ella:
  - "elegir": el audio y el micrófono van al control elegido; el otro queda como un control normal de Windows.
  - "jugar": los dos sirven para jugar (dos controles de Xbox virtuales, batería, luz y vibración propias);
    el audio va solo al elegido.
  - "audio_dos": como "jugar", y además el mismo sonido sale por los audífonos de los dos (siempre en formato
    de audífonos: el formato lo elige el envío y es uno solo para los dos). Solo audio: sin micrófono.
    Puede cortarse: el Bluetooth del PC tiene que llevar el doble de audio.

Cada control se reconoce por su número de serie (la dirección Bluetooth), que solo se guarda en la
configuración local del usuario.
"""
import ctypes

from probe_ds4 import FILE_SHARE_RW, INVALID, OPEN_EXISTING, find_ds4_path, k32

MODES = {"elegir": "Solo elegir cuál control usa el audio",
         "jugar": "Jugar con los 2 (el audio va a uno)",
         "audio_dos": "Jugar con los 2 y audio en los audífonos de los 2 (sin micrófono)"}
PLAYER2_DEFAULT_COLOR = "ff2020"

_hid = ctypes.WinDLL("hid")
_serials = {}


def serial(path):
    """Número de serie del control (su dirección Bluetooth, 12 cifras hex), o '' si no se pudo leer."""
    if path in _serials:
        return _serials[path]
    h = k32.CreateFileW(path, 0, FILE_SHARE_RW, None, OPEN_EXISTING, 0, None)
    s = ""
    if h != INVALID:
        buf = ctypes.create_unicode_buffer(128)
        if _hid.HidD_GetSerialNumberString(h, buf, ctypes.sizeof(buf)):
            s = buf.value.strip().lower()
        k32.CloseHandle(h)
    if s:
        _serials[path] = s
    return s


def short_name(ser):
    """Nombre corto para mostrar: las últimas 4 cifras de la serie, p. ej. '…A1B2'."""
    return "…" + ser[-4:].upper() if ser else "?"


def maybe_clone(ser):
    """¿Parece un DS4 no original? Su dirección Bluetooth tiene marcado el bit de "grupo" (el más bajo del
    primer byte), que ningún aparato real usa: las copias suelen inventarse la dirección. Estas copias
    imitan mal el audio (detección de audífonos, parlante)."""
    try:
        return len(ser) == 12 and bool(int(ser[:2], 16) & 0x01)
    except ValueError:
        return False


def controllers():
    """[(ruta, serie)] de los DS4 conectados por Bluetooth."""
    return [(p, serial(p)) for p in find_ds4_path()]


def active(cfg):
    return bool(cfg.get("multi_activo"))


def ordered(cfg=None, found=None):
    """[(ruta, serie)] con el control del audio primero. Sin la opción experimental, solo el primero."""
    if cfg is None:
        import ds4_config
        cfg = ds4_config.load()
    found = controllers() if found is None else found
    if not found:
        return []
    found = sorted(found, key=lambda c: maybe_clone(c[1]))    # sin elección, el audio va a uno original
    if not active(cfg):
        return found[:1]
    want = (cfg.get("control_audio") or "").lower()
    first = next((c for c in found if want and c[1] == want), found[0])
    rest = [c for c in found if c[0] != first[0]]
    return [first] + rest[:1]


def audio_path(cfg=None):
    """Ruta del control que lleva el audio y el micrófono (o None)."""
    o = ordered(cfg)
    return o[0][0] if o else None


def players(cfg=None, found=None):
    """Controles para jugar (mapeo, Xbox virtual, batería): el del audio, y el segundo si el modo lo pide."""
    if cfg is None:
        import ds4_config
        cfg = ds4_config.load()
    o = ordered(cfg, found)
    if active(cfg) and cfg.get("multi_modo") in ("jugar", "audio_dos"):
        return o
    return o[:1]


def mirror_mode(cfg):
    """¿Está pedido el audio en los audífonos de los 2? (aunque el segundo todavía no esté conectado)"""
    return active(cfg) and cfg.get("multi_modo") == "audio_dos"


def mirror_path(cfg=None, found=None):
    """Ruta del segundo control si el audio también va a él (modo "audio_dos"), o None."""
    if cfg is None:
        import ds4_config
        cfg = ds4_config.load()
    if not (active(cfg) and cfg.get("multi_modo") == "audio_dos"):
        return None
    o = ordered(cfg, found)
    return o[1][0] if len(o) > 1 else None
