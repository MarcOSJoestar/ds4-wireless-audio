"""Cambiar la salida de audio predeterminada de Windows (la del ícono de volumen).

Usa IPolicyConfig, la interfaz interna (no documentada pero estable desde Windows 7) que usa el panel
de Sonido de Windows. Los identificadores de dispositivo salen de soundcard.
"""
import ctypes
import uuid
from ctypes import wintypes

CLSID_POLICY_CONFIG = "{870AF99C-171D-4F9E-AF0D-E63DF40C2BC9}"
IID_POLICY_CONFIG = "{F8679F50-850A-41CF-9C72-430F290290C8}"
CLSCTX_ALL = 0x17
ROLES = (0, 1, 2)            # consola, multimedia, comunicaciones (Discord, llamadas)
SET_PROPERTY_VALUE = 12
SET_DEFAULT_ENDPOINT = 13    # 3 métodos de IUnknown + 10 de IPolicyConfig antes de SetDefaultEndpoint
SET_ENDPOINT_VISIBILITY = 14
RENDER_ID_PREFIX = "{0.0.0.00000000}."   # id de una salida = prefijo + guid del registro MMDevices
CAPTURE_ID_PREFIX = "{0.0.1.00000000}."  # id de una entrada


class _GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort), ("Data3", ctypes.c_ushort),
                ("Data4", ctypes.c_ubyte * 8)]

    @classmethod
    def parse(cls, text):
        return cls.from_buffer_copy(uuid.UUID(text).bytes_le)


def current_output():
    """(id, nombre) de la salida predeterminada actual."""
    import soundcard as sc
    spk = sc.default_speaker()
    return spk.id, spk.name


def find_output(name_part):
    """(id, nombre) de la primera salida cuyo nombre contenga `name_part`, o None."""
    import soundcard as sc
    for spk in sc.all_speakers():
        if name_part.lower() in spk.name.lower():
            return spk.id, spk.name
    return None


def _policy_call(method, device_id, args):
    """Llamar IPolicyConfig.method(device_id, arg) para cada arg. True si todas funcionaron."""
    ole32 = ctypes.OleDLL("ole32")
    try:
        ole32.CoInitializeEx(None, 0x0)   # COINIT_MULTITHREADED, como soundcard
    except OSError:
        pass                              # COM ya iniciado en este hilo (en otro modo): sirve igual
    ptr = ctypes.c_void_p()
    try:
        ole32.CoCreateInstance(ctypes.byref(_GUID.parse(CLSID_POLICY_CONFIG)), None, CLSCTX_ALL,
                               ctypes.byref(_GUID.parse(IID_POLICY_CONFIG)), ctypes.byref(ptr))
    except OSError:
        return False
    vtbl = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    call = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_int)(vtbl[method])
    release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtbl[2])
    ok = True
    try:
        for arg in args:
            try:
                call(ptr, device_id, arg)
            except OSError:
                ok = False
    finally:
        release(ptr)
    return ok


class _PROPERTYKEY(ctypes.Structure):
    _fields_ = [("fmtid", _GUID), ("pid", wintypes.DWORD)]


class _PROPVARIANT(ctypes.Structure):
    _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort), ("r3", ctypes.c_ushort),
                ("text", ctypes.c_wchar_p), ("pad", ctypes.c_void_p)]


def set_endpoint_text(device_id, key, text):
    """Cambiar una propiedad de texto del dispositivo (key = "{fmtid},pid", como en el registro) a través del
    servicio de audio. A diferencia de escribir el registro, avisa a los programas abiertos (el mezclador y la
    configuración de sonido de Windows, Discord): ven el nombre nuevo sin reabrirlos. True si funcionó."""
    fmtid, pid = key.rsplit(",", 1)
    ole32 = ctypes.OleDLL("ole32")
    try:
        ole32.CoInitializeEx(None, 0x0)
    except OSError:
        pass
    ptr = ctypes.c_void_p()
    try:
        ole32.CoCreateInstance(ctypes.byref(_GUID.parse(CLSID_POLICY_CONFIG)), None, CLSCTX_ALL,
                               ctypes.byref(_GUID.parse(IID_POLICY_CONFIG)), ctypes.byref(ptr))
    except OSError:
        return False
    vtbl = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    call = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_int,
                              ctypes.POINTER(_PROPERTYKEY), ctypes.POINTER(_PROPVARIANT))(vtbl[SET_PROPERTY_VALUE])
    release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtbl[2])
    try:
        pk = _PROPERTYKEY(_GUID.parse(fmtid), int(pid))
        pv = _PROPVARIANT(vt=31, text=text)          # VT_LPWSTR
        return call(ptr, device_id, 0, ctypes.byref(pk), ctypes.byref(pv)) == 0
    finally:
        release(ptr)


def set_default_output(device_id):
    """Poner `device_id` como salida predeterminada para todos los usos. Devuelve True si funcionó."""
    return _policy_call(SET_DEFAULT_ENDPOINT, device_id, ROLES)


def set_output_visible(guid, visible, capture=False):
    """Mostrar u ocultar (deshabilitar, como en el panel de Sonido) la salida (o, con capture, la entrada) con ese
    guid del registro."""
    prefix = CAPTURE_ID_PREFIX if capture else RENDER_ID_PREFIX
    return _policy_call(SET_ENDPOINT_VISIBILITY, prefix + guid, (1 if visible else 0,))


def _cable_guids():
    try:
        from ds4_devname import HIFI_SERVICE, cable_endpoints
        return [ep[0] for ep in cable_endpoints() + cable_endpoints(service=HIFI_SERVICE)]
    except Exception:  # noqa: BLE001 - sin registro legible: solo por nombre
        return []


def find_cable_output():
    """La entrada del cable de VB-Audio, la reconoce por su driver aunque esté renombrada."""
    import soundcard as sc
    from ds4_devname import main_cable
    ep = main_cable()
    for spk in sc.all_speakers():
        if ep and ep[0] in spk.id.lower():
            return spk.id, spk.name
    for spk in sc.all_speakers():
        name = spk.name.lower()
        if "vb-audio virtual cable" in name and "16" not in name:
            return spk.id, spk.name
    return None


def find_cable_capture():
    """(id, nombre) de «CABLE Output», la grabación de VB-Cable, aunque esté renombrada (p. ej. a «Micrófono DS4
    Wireless» con el micrófono del control en Windows), o None."""
    import soundcard as sc
    from ds4_devname import main_cable
    ep = main_cable(capture=True)
    for mic in sc.all_microphones():
        if ep and ep[0] in mic.id.lower():
            return mic.id, mic.name
    for mic in sc.all_microphones():
        if "cable output" in mic.name.lower() and "hi-fi" not in mic.name.lower():
            return mic.id, mic.name
    return None


def find_hifi_output():
    """(id, nombre) de «Hi-Fi Cable Input», la salida de Hi-Fi Cable (aunque esté renombrada), o None."""
    import soundcard as sc
    from ds4_devname import HIFI_SERVICE, main_cable
    ep = main_cable(service=HIFI_SERVICE)
    for spk in sc.all_speakers():
        if ep and ep[0] in spk.id.lower() or "hi-fi cable" in spk.name.lower():
            return spk.id, spk.name
    return None


def is_hifi(name, dev_id=None):
    """¿Es la salida de Hi-Fi Cable? (por id, aunque esté renombrada, o por nombre)"""
    if "hi-fi cable" in name.lower():
        return True
    try:
        from ds4_devname import HIFI_SERVICE, cable_endpoints
        return bool(dev_id) and any(ep[0] in dev_id.lower() for ep in cable_endpoints(service=HIFI_SERVICE))
    except Exception:  # noqa: BLE001
        return False


def is_cable(name, dev_id=None):
    """¿Es una salida de un cable virtual (VB-Cable o Hi-Fi Cable)? Por id (sirve aunque esté renombrada) o por
    nombre. Ninguno es una salida «real»: lo que suena ahí no se oye."""
    if "vb-audio" in name.lower():
        return True
    return bool(dev_id) and any(g in dev_id.lower() for g in _cable_guids())


if __name__ == "__main__":
    print("Salida actual:", current_output()[1])
