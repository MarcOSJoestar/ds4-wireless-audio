"""Modo «micrófono del control en Windows»: el lado de Windows.

Con este modo, VB-Cable deja de llevar el sonido del PC y lleva la voz del control:
  * El sonido de Windows sigue en la salida real (p. ej. los parlantes de la notebook). La app la silencia
    mientras el control está conectado y toma su sonido con loopback (la captura de lo que suena no se ve
    afectada por el silencio ni el volumen de esa salida: medido).
  * La voz del control se reproduce en «CABLE Input» y sale por «CABLE Output», que Windows muestra como
    «Micrófono DS4 Wireless» y que queda como micrófono predeterminado.

Con la opción «Audio y micrófono con Hi-Fi Cable» (modo "hifi") no se silencia nada: VB-Cable sigue llevando
el sonido del PC como en el modo normal y la voz va por Hi-Fi Cable, cuyo «Hi-Fi Cable Output» queda como
micrófono predeterminado (con el mismo nombre «Micrófono DS4 Wireless»).

Todo lo que se cambia se anota en archivos de %LOCALAPPDATA%\\DS4Audio para devolverlo aunque la app se
cierre de golpe (lo usan también la bandeja al arrancar y el desinstalador).
"""
import ctypes
import json
import os
import uuid
from ctypes import wintypes

import ds4_config

MUTED = os.path.join(ds4_config.CONFIG_DIR, "parlantes_silenciados.json")   # salida que silenció la app
PREV_INPUT = os.path.join(ds4_config.CONFIG_DIR, "microfono_anterior.json")  # micrófono predeterminado de antes
CAPTURE_ID_PREFIX = "{0.0.1.00000000}."
CLSCTX_ALL = 0x17


class _GUID(ctypes.Structure):
    _fields_ = [("a", ctypes.c_ulong), ("b", ctypes.c_ushort), ("c", ctypes.c_ushort), ("d", ctypes.c_ubyte * 8)]

    @classmethod
    def of(cls, text):
        return cls.from_buffer_copy(uuid.UUID(text).bytes_le)


def _method(ptr, index, restype, *argtypes):
    vtbl = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
    fn = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(vtbl[index])
    return lambda *args: fn(ptr, *args)


class _EndpointVolume:
    """IAudioEndpointVolume de una salida: leer y cambiar su silencio (como el ícono de volumen)."""

    def __init__(self, device_id):
        ole32 = ctypes.OleDLL("ole32")
        try:
            ole32.CoInitializeEx(None, 0x0)
        except OSError:
            pass                               # COM ya iniciado en este hilo: sirve igual
        self._ptrs = []
        enum = ctypes.c_void_p()
        ole32.CoCreateInstance(ctypes.byref(_GUID.of("BCDE0395-E52F-467C-8E3D-C4579291692E")), None, CLSCTX_ALL,
                               ctypes.byref(_GUID.of("A95664D2-9614-4F35-A746-DE8DB63617E6")), ctypes.byref(enum))
        self._ptrs.append(enum)
        dev = ctypes.c_void_p()
        _method(enum, 5, ctypes.HRESULT, wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p))(device_id, ctypes.byref(dev))
        self._ptrs.append(dev)
        vol = ctypes.c_void_p()
        _method(dev, 3, ctypes.HRESULT, ctypes.POINTER(_GUID), wintypes.DWORD, ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_void_p))(ctypes.byref(_GUID.of("5CDF2C82-841E-4546-9722-0CF74078229A")),
                                                 CLSCTX_ALL, None, ctypes.byref(vol))
        self._ptrs.append(vol)
        self._vol = vol

    def muted(self):
        value = wintypes.BOOL()
        _method(self._vol, 15, ctypes.HRESULT, ctypes.POINTER(wintypes.BOOL))(ctypes.byref(value))
        return bool(value.value)

    def set_muted(self, muted):
        _method(self._vol, 14, ctypes.HRESULT, wintypes.BOOL, ctypes.c_void_p)(bool(muted), None)

    def close(self):
        for p in reversed(self._ptrs):
            _method(p, 2, ctypes.c_ulong)()
        self._ptrs = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _write(path, data):
    os.makedirs(ds4_config.CONFIG_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def mode(cfg):
    """Qué pide la configuración: "mic" (audio y micrófono, salida real silenciada), "hifi" (audio y micrófono
    con Hi-Fi Cable) o "audio" (solo audio). Con el audio en los 2 controles, siempre "audio" (va sin micrófono)."""
    import ds4_multi
    if not cfg.get("mic_windows") or ds4_multi.mirror_mode(cfg):
        return "audio"
    return "hifi" if cfg.get("mic_hifi") else "mic"


def wanted(cfg):
    """¿Pide la configuración el micrófono del control en Windows con la salida real silenciada (modo "mic")?"""
    return mode(cfg) == "mic"


def hifi_wanted(cfg):
    return mode(cfg) == "hifi"


# --- Salida silenciada --------------------------------------------------------------------------------

def mute_output(device_id, name):
    """Silenciar la salida real mientras el control tiene el sonido. Anota cómo estaba (solo la primera vez,
    así un cierre abrupto no hace que «silenciada por la app» pase por «silenciada por el usuario»)."""
    saved = _read(MUTED)
    with _EndpointVolume(device_id) as ev:
        if not saved or saved.get("id") != device_id:
            if saved:
                unmute_output()                 # otra salida: devolver la anterior primero
            _write(MUTED, {"id": device_id, "nombre": name, "silenciada_antes": ev.muted()})
        if not ev.muted():
            ev.set_muted(True)
            return True                         # recién silenciada (o vuelta a silenciar)
    return False


def unmute_output():
    """Devolver la salida que silenció la app a como estaba. True si no queda nada por hacer."""
    saved = _read(MUTED)
    if not saved:
        return True
    try:
        if not saved.get("silenciada_antes"):
            import soundcard as sc
            if any(s.id == saved["id"] for s in sc.all_speakers()):
                with _EndpointVolume(saved["id"]) as ev:
                    ev.set_muted(False)
        os.remove(MUTED)
        return True
    except (OSError, KeyError):
        return False


def muted_output_id():
    saved = _read(MUTED)
    return saved.get("id") if saved else None


# --- Micrófono predeterminado ----------------------------------------------------------------------------

def cable_input_device():
    """(id, nombre) de «CABLE Output», el micrófono del cable (lo reconoce por su id aunque esté renombrado)."""
    import soundcard as sc
    import ds4_devname
    ep = ds4_devname.main_cable(capture=True)
    mics = sc.all_microphones()
    for m in mics:
        if ep and ep[0] in m.id.lower():
            return m.id, m.name
    for m in mics:
        if "cable output" in m.name.lower():
            return m.id, m.name
    return None


def hifi_input_device():
    """(id, nombre) de «Hi-Fi Cable Output», el micrófono de Hi-Fi Cable (aunque esté renombrado), o None."""
    import soundcard as sc
    import ds4_devname
    ep = ds4_devname.main_cable(capture=True, service=ds4_devname.HIFI_SERVICE)
    for m in sc.all_microphones():
        if ep and ep[0] in m.id.lower() or "hi-fi cable" in m.name.lower():
            return m.id, m.name
    return None


def use_cable_as_input(cable_id):
    """Poner el micrófono del control (VB-Cable o Hi-Fi Cable) como predeterminado (anota el de antes la primera
    vez, y cuál puso la app, para devolverlo solo si sigue puesto)."""
    import audio_default
    import soundcard as sc
    try:
        cur = sc.default_microphone()
    except Exception:  # noqa: BLE001 - sin micrófonos
        cur = None
    prev = _read(PREV_INPUT)
    if cur and cur.id != cable_id and not prev:
        _write(PREV_INPUT, {"id": cur.id, "nombre": cur.name, "puesto": cable_id})
    elif prev and prev.get("puesto") != cable_id:
        _write(PREV_INPUT, {**prev, "puesto": cable_id})
    if cur and cur.id == cable_id:
        return True
    return audio_default.set_default_output(cable_id)     # IPolicyConfig sirve igual para entradas


def restore_input():
    """Volver al micrófono predeterminado de antes, si sigue puesto el del control. True si no queda nada."""
    prev = _read(PREV_INPUT)
    if not prev:
        return True
    try:
        import audio_default
        import soundcard as sc
        ours = {prev.get("puesto")}
        for dev in (cable_input_device(), hifi_input_device()):
            if dev:
                ours.add(dev[0])
        cur = sc.default_microphone()
        ids = {m.id for m in sc.all_microphones()}
        if cur.id in ours and prev["id"] in ids:
            audio_default.set_default_output(prev["id"])
        os.remove(PREV_INPUT)
        return True
    except Exception:  # noqa: BLE001 - nunca tumbar la bandeja por esto
        return False


def restore_all():
    """Todo como antes del modo micrófono (al salir, al cambiar de modo o al desinstalar)."""
    ok = unmute_output()
    return restore_input() and ok


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["restaurar"]:
        print("restaurado" if restore_all() else "no se pudo restaurar todo")
    print("Micrófono del cable:", cable_input_device(), "| de Hi-Fi Cable:", hifi_input_device())
    print("Salida silenciada por la app:", _read(MUTED))
    print("Micrófono de antes:", _read(PREV_INPUT))
