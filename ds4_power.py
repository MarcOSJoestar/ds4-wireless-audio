"""Apagar el DS4 desde el PC: se corta su enlace Bluetooth y el control se apaga solo (como DS4Windows).

Uso: python ds4_power.py      -> apaga el DS4 conectado por Bluetooth
"""
import ctypes
import sys
from ctypes import wintypes

IOCTL_BTH_DISCONNECT_DEVICE = 0x41000C
bt = ctypes.WinDLL("bthprops.cpl", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)


class BLUETOOTH_FIND_RADIO_PARAMS(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD)]


bt.BluetoothFindFirstRadio.restype = ctypes.c_void_p
bt.BluetoothFindFirstRadio.argtypes = [ctypes.POINTER(BLUETOOTH_FIND_RADIO_PARAMS), ctypes.POINTER(ctypes.c_void_p)]
bt.BluetoothFindNextRadio.restype = wintypes.BOOL
bt.BluetoothFindNextRadio.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
bt.BluetoothFindRadioClose.argtypes = [ctypes.c_void_p]
k32.DeviceIoControl.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p,
                                wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
k32.CloseHandle.argtypes = [ctypes.c_void_p]


def ds4_address(path):
    """Dirección Bluetooth del DS4 (el número de serie HID por Bluetooth es su MAC, 12 dígitos hexadecimales)."""
    from ds4_audio import open_ds4
    from probe_ds4 import hid
    from probe_ds4 import k32 as pk32
    h = open_ds4(path)
    try:
        buf = ctypes.create_unicode_buffer(128)
        if not hid.HidD_GetSerialNumberString(h, buf, ctypes.sizeof(buf)):
            return None
        text = buf.value.replace(":", "").replace("-", "")
        return int(text, 16) if len(text) == 12 else None
    except ValueError:
        return None
    finally:
        pk32.CloseHandle(h)


def disconnect(address):
    """Pide a cada radio Bluetooth que corte el enlace con `address`. True si alguna lo hizo."""
    params = BLUETOOTH_FIND_RADIO_PARAMS(ctypes.sizeof(BLUETOOTH_FIND_RADIO_PARAMS))
    radio = ctypes.c_void_p()
    find = bt.BluetoothFindFirstRadio(ctypes.byref(params), ctypes.byref(radio))
    if not find:
        return False
    done = False
    try:
        while True:
            addr = ctypes.c_ulonglong(address)
            ret = wintypes.DWORD()
            if k32.DeviceIoControl(radio, IOCTL_BTH_DISCONNECT_DEVICE, ctypes.byref(addr), 8, None, 0,
                                   ctypes.byref(ret), None):
                done = True
            k32.CloseHandle(radio)
            if done or not bt.BluetoothFindNextRadio(find, ctypes.byref(radio)):
                break
    finally:
        bt.BluetoothFindRadioClose(find)
    return done


def power_off(path=None):
    if path is None:
        import ds4_multi
        path = ds4_multi.audio_path()          # el control del audio (con 2 controles, el elegido)
        if not path:
            return False
    addr = ds4_address(path)
    return bool(addr) and disconnect(addr)


if __name__ == "__main__":
    ok = power_off()
    print("DS4 apagado" if ok else "No se pudo apagar el DS4")
    sys.exit(0 if ok else 1)
