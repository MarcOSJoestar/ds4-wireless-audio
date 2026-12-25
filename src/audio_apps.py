"""Mover el audio de programas que ya están abiertos a otra salida (como hace EarTrumpet).

Muchos juegos eligen la salida una sola vez, al abrirse: si se abrieron antes que DS4 Wireless Audio siguen
sonando por los parlantes aunque Windows ya use el cable. Aquí se buscan los programas que suenan por una
salida (sesiones de audio de WASAPI) y se les cambia la salida "por aplicación" de Windows (la de
Configuración > Sonido > Mezclador de volumen), con la interfaz interna AudioPolicyConfig.

Esa preferencia Windows la guarda por programa (.exe) y sobrevive al cierre: por eso se quita enseguida
(ver move_apps). Los juegos que eligen la salida solo al abrirse no se pueden mover: para esos se avisa.
"""
import ctypes
import os
import sys
import uuid
from ctypes import wintypes

CLSID_ENUMERATOR = "{BCDE0395-E52F-467C-8E3D-C4579291692E}"
IID_ENUMERATOR = "{A95664D2-9614-4F35-A746-DE8DB63617E6}"
IID_SESSION_MANAGER2 = "{77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F}"
IID_SESSION_CONTROL2 = "{bfb7ff88-7239-4fc9-8fa2-07c950be9c6d}"
POLICY_CLASS = "Windows.Media.Internal.AudioPolicyConfig"
IID_POLICY_NEW = "{ab3d4648-e242-459f-b02f-541c70306324}"     # Windows 10 21H2 / 11 en adelante
IID_POLICY_OLD = "{2a59116d-6c4f-45e0-a74f-707e3fef9258}"     # Windows 10 hasta 21H1
SET_PERSISTED, GET_PERSISTED = 25, 26       # 6 de IUnknown/IInspectable + 19 métodos antes
RENDER_IFACE = "#{e6327cad-dcec-4949-ae8a-991e976a79d2}"       # interfaz de dispositivo de una salida
CLSCTX_ALL = 0x17
E_RENDER = 0
ROLES = (0, 1)                               # consola y multimedia (las comunicaciones no se tocan)
ACTIVE = 1


class _GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort), ("Data3", ctypes.c_ushort),
                ("Data4", ctypes.c_ubyte * 8)]

    @classmethod
    def parse(cls, text):
        return cls.from_buffer_copy(uuid.UUID(text).bytes_le)


def _vt(ptr, index, restype, *argtypes):
    vtbl = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    return ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(vtbl[index])


def _release(ptr):
    if ptr:
        _vt(ptr, 2, ctypes.c_ulong)(ptr)


def _com_init():
    try:
        ctypes.OleDLL("ole32").CoInitializeEx(None, 0x0)
    except OSError:
        pass


def full_id(device_id):
    """'{0.0.0.00000000}.{guid}' -> '\\\\?\\SWD#MMDEVAPI#{0.0.0.00000000}.{guid}#{...}' (lo que pide la política)."""
    if device_id.startswith("\\\\?\\"):
        return device_id
    return "\\\\?\\SWD#MMDEVAPI#" + device_id + RENDER_IFACE


def short_id(text):
    """Lo contrario de full_id (para comparar)."""
    if not text:
        return ""
    t = text.split("MMDEVAPI#", 1)[-1]
    return t.split("#", 1)[0].lower()


# ---------- sesiones de audio de una salida ----------
def sessions(device_id):
    """[(pid, activa)] de los programas con audio abierto en esa salida (sin los sonidos del sistema)."""
    _com_init()
    ole32 = ctypes.OleDLL("ole32")
    enum = ctypes.c_void_p()
    ole32.CoCreateInstance(ctypes.byref(_GUID.parse(CLSID_ENUMERATOR)), None, CLSCTX_ALL,
                           ctypes.byref(_GUID.parse(IID_ENUMERATOR)), ctypes.byref(enum))
    dev = mgr = senum = None
    out = []
    try:
        dev = ctypes.c_void_p()
        _vt(enum, 5, ctypes.HRESULT, wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p))(
            enum, device_id, ctypes.byref(dev))
        mgr = ctypes.c_void_p()
        _vt(dev, 3, ctypes.HRESULT, ctypes.POINTER(_GUID), wintypes.DWORD, ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p))(dev, ctypes.byref(_GUID.parse(IID_SESSION_MANAGER2)), CLSCTX_ALL,
                                             None, ctypes.byref(mgr))
        senum = ctypes.c_void_p()
        _vt(mgr, 5, ctypes.HRESULT, ctypes.POINTER(ctypes.c_void_p))(mgr, ctypes.byref(senum))
        count = ctypes.c_int()
        _vt(senum, 3, ctypes.HRESULT, ctypes.POINTER(ctypes.c_int))(senum, ctypes.byref(count))
        for i in range(count.value):
            ctl, ctl2 = ctypes.c_void_p(), ctypes.c_void_p()
            try:
                _vt(senum, 4, ctypes.HRESULT, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(
                    senum, i, ctypes.byref(ctl))
                _vt(ctl, 0, ctypes.HRESULT, ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p))(
                    ctl, ctypes.byref(_GUID.parse(IID_SESSION_CONTROL2)), ctypes.byref(ctl2))
                state, pid = ctypes.c_int(), wintypes.DWORD()
                _vt(ctl2, 3, ctypes.HRESULT, ctypes.POINTER(ctypes.c_int))(ctl2, ctypes.byref(state))
                _vt(ctl2, 14, ctypes.HRESULT, ctypes.POINTER(wintypes.DWORD))(ctl2, ctypes.byref(pid))
                system = _vt(ctl2, 15, ctypes.HRESULT)(ctl2) == 0          # S_OK = sonidos del sistema
                if pid.value and not system and state.value != 2:          # 2 = la sesión ya terminó
                    out.append((pid.value, state.value == ACTIVE))
            except OSError:
                pass
            finally:
                _release(ctl2.value and ctl2)
                _release(ctl.value and ctl)
    finally:
        for p in (senum, mgr, dev, enum):
            if p is not None and p.value:
                _release(p)
    return out


# ---------- salida "por aplicación" de Windows ----------
_combase = None
_rawbuf = None
_policy = None


def _hstring(text):
    h = ctypes.c_void_p()
    if text:
        _combase.WindowsCreateString(ctypes.c_wchar_p(text), len(text), ctypes.byref(h))
    return h


def _get_policy():
    global _combase, _policy
    if _policy is not None:
        return _policy
    _com_init()
    _combase = ctypes.OleDLL("combase")
    global _rawbuf
    _rawbuf = ctypes.WinDLL("combase").WindowsGetStringRawBuffer      # devuelve el texto, no un HRESULT
    _rawbuf.restype = ctypes.c_wchar_p
    _rawbuf.argtypes = (ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32))
    cls = _hstring(POLICY_CLASS)
    try:
        for iid in (IID_POLICY_NEW, IID_POLICY_OLD):
            ptr = ctypes.c_void_p()
            try:
                _combase.RoGetActivationFactory(cls, ctypes.byref(_GUID.parse(iid)), ctypes.byref(ptr))
                _policy = ptr
                return _policy
            except OSError:
                continue
    finally:
        _combase.WindowsDeleteString(cls)
    raise OSError("AudioPolicyConfig no disponible en este Windows")


def get_app_output(pid):
    """Salida elegida para ese programa en Windows ('' = la predeterminada)."""
    pol = _get_policy()
    out = ctypes.c_void_p()
    _vt(pol, GET_PERSISTED, ctypes.HRESULT, wintypes.DWORD, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(
        pol, pid, E_RENDER, 1, ctypes.byref(out))
    if not out.value:
        return ""
    try:
        return _rawbuf(out, None) or ""
    finally:
        _combase.WindowsDeleteString(out)


def set_app_output(pid, device_id):
    """Poner la salida de ese programa (device_id '' = volver a la predeterminada de Windows)."""
    pol = _get_policy()
    h = _hstring(full_id(device_id) if device_id else "")
    try:
        call = _vt(pol, SET_PERSISTED, ctypes.HRESULT, wintypes.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_void_p)
        for role in ROLES:
            call(pol, pid, E_RENDER, role, h)
    finally:
        if h.value:
            _combase.WindowsDeleteString(h)


# ---------- lo que usa la bandeja ----------
def process_path(pid):
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    h = k32.OpenProcess(0x1000, False, pid)                  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(len(buf))
        if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return buf.value
        return None
    finally:
        k32.CloseHandle(h)


def app_name(pid):
    exe = process_path(pid)
    return os.path.splitext(os.path.basename(exe))[0] if exe else f"pid {pid}"


def move_apps(from_id, to_id, wait_s=1.5, log=print):
    """Intentar pasar a `to_id` los programas que suenan por `from_id` (abiertos antes que nosotros).

    Se les pone la salida "por aplicación" de Windows y, después de `wait_s`, se les quita: si el programa
    siguió el cambio queda en la predeterminada (que ya es `to_id`) y Windows no guarda nada para su .exe;
    si no lo siguió (muchos juegos eligen la salida solo al abrirse) tampoco queda nada cambiado.
    Devuelve (movidos, sin_mover): listas de nombres; los "sin mover" hay que reiniciarlos."""
    import time
    skip = {os.getpid()}
    try:
        before = [(pid, active) for pid, active in sessions(from_id) if pid not in skip]
    except OSError as exc:
        log(f"No pude ver los programas de la salida anterior: {exc!r}")
        return [], []
    touched = []
    for pid, _active in before:
        try:
            chosen = get_app_output(pid)
            if chosen and short_id(chosen) != short_id(to_id):
                continue                             # salida elegida a mano en Windows: respetarla
            set_app_output(pid, to_id)
            touched.append(pid)
        except OSError as exc:
            log(f"No pude mover el audio de {app_name(pid)}: {exc!r}")
    if not touched:
        return [], [app_name(pid) for pid, active in before if active]
    time.sleep(wait_s)
    try:
        still = {pid for pid, active in sessions(from_id) if active}
    except OSError:
        still = set()
    for pid in touched:
        try:
            set_app_output(pid, "")                  # sin preferencia guardada: sigue a la predeterminada
        except OSError:
            pass
    moved = [app_name(pid) for pid in touched if pid not in still]
    stuck = [app_name(pid) for pid, active in before if active and pid in still]
    return moved, stuck


if __name__ == "__main__":
    import soundcard as sc
    for spk in sc.all_speakers():
        print(spk.name)
        for pid, active in sessions(spk.id):
            try:
                chosen = get_app_output(pid)
            except OSError as exc:
                chosen = repr(exc)
            print(f"   pid {pid} {'activa' if active else 'inactiva'} {process_path(pid)}  elegida={chosen!r}")
    sys.exit(0)
