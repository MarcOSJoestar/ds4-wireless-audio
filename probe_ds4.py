"""Sonda de solo lectura del DS4 por Bluetooth: capacidades HID y un reporte de entrada."""
import ctypes
import subprocess
import sys
from ctypes import wintypes

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
hid = ctypes.WinDLL("hid")

GENERIC_READ, GENERIC_WRITE = 0x80000000, 0x40000000
FILE_SHARE_RW = 0x3
OPEN_EXISTING = 3
INVALID = wintypes.HANDLE(-1).value
HID_GUID = "{4d1e55b2-f16f-11cf-88cb-001111000030}"

k32.CreateFileW.restype = wintypes.HANDLE
k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                            wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]


class HIDP_CAPS(ctypes.Structure):
    _fields_ = [("Usage", ctypes.c_ushort), ("UsagePage", ctypes.c_ushort),
                ("InputReportByteLength", ctypes.c_ushort), ("OutputReportByteLength", ctypes.c_ushort),
                ("FeatureReportByteLength", ctypes.c_ushort), ("Reserved", ctypes.c_ushort * 17),
                ("NumberLinkCollectionNodes", ctypes.c_ushort), ("NumberInputButtonCaps", ctypes.c_ushort),
                ("NumberInputValueCaps", ctypes.c_ushort), ("NumberInputDataIndices", ctypes.c_ushort),
                ("NumberOutputButtonCaps", ctypes.c_ushort), ("NumberOutputValueCaps", ctypes.c_ushort),
                ("NumberOutputDataIndices", ctypes.c_ushort), ("NumberFeatureButtonCaps", ctypes.c_ushort),
                ("NumberFeatureValueCaps", ctypes.c_ushort), ("NumberFeatureDataIndices", ctypes.c_ushort)]


class HIDP_VALUE_CAPS(ctypes.Structure):
    _fields_ = [("UsagePage", ctypes.c_ushort), ("ReportID", ctypes.c_ubyte), ("IsAlias", ctypes.c_ubyte),
                ("BitField", ctypes.c_ushort), ("LinkCollection", ctypes.c_ushort),
                ("LinkUsage", ctypes.c_ushort), ("LinkUsagePage", ctypes.c_ushort),
                ("IsRange", ctypes.c_ubyte), ("IsStringRange", ctypes.c_ubyte),
                ("IsDesignatorRange", ctypes.c_ubyte), ("IsAbsolute", ctypes.c_ubyte),
                ("HasNull", ctypes.c_ubyte), ("Reserved", ctypes.c_ubyte),
                ("BitSize", ctypes.c_ushort), ("ReportCount", ctypes.c_ushort),
                ("Reserved2", ctypes.c_ushort * 5), ("UnitsExp", ctypes.c_ulong), ("Units", ctypes.c_ulong),
                ("LogicalMin", ctypes.c_long), ("LogicalMax", ctypes.c_long),
                ("PhysicalMin", ctypes.c_long), ("PhysicalMax", ctypes.c_long),
                ("UsageMin", ctypes.c_ushort), ("UsageMax", ctypes.c_ushort),
                ("Reserved3", ctypes.c_ushort * 6)]  # resto de la unión Range/NotRange (16 bytes en total)


class _GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort), ("Data3", ctypes.c_ushort),
                ("Data4", ctypes.c_ubyte * 8)]


_HID_IFACE = _GUID(0x4D1E55B2, 0xF16F, 0x11CF, (ctypes.c_ubyte * 8)(0x88, 0xCB, 0x00, 0x11, 0x11, 0x00, 0x00, 0x30))
_BT_HID = "{00001124-0000-1000-8000-00805f9b34fb}"   # perfil HID por Bluetooth
_SONY_BT = "vid&0002054c"
_DS4_PIDS = ("pid&05c4", "pid&09cc")   # DS4 v1 (CUH-ZCT1) y v2 (CUH-ZCT2); no DualSense ni otros


def find_ds4_path(bluetooth_only=True):
    """Rutas HID de los DS4 conectados (por defecto solo por Bluetooth; por USB ya hay audio nativo)."""
    cfg = ctypes.WinDLL("cfgmgr32")
    size = ctypes.c_ulong()
    if cfg.CM_Get_Device_Interface_List_SizeW(ctypes.byref(size), ctypes.byref(_HID_IFACE), None, 0) != 0:
        return []
    buf = ctypes.create_unicode_buffer(size.value)
    if cfg.CM_Get_Device_Interface_ListW(ctypes.byref(_HID_IFACE), None, buf, size.value, 0) != 0:
        return []
    paths = [p for p in buf[:size.value].split("\0") if p]
    found = []
    for p in paths:
        low = p.lower()
        if _BT_HID in low and _SONY_BT in low and any(pid in low for pid in _DS4_PIDS):
            found.append(p)
        elif not bluetooth_only and "vid_054c" in low:
            found.append(p)
    return found


def report_ids(pp, report_type, count):
    if not count:
        return []
    arr = (HIDP_VALUE_CAPS * count)()
    n = ctypes.c_ushort(count)
    hid.HidP_GetValueCaps(report_type, arr, ctypes.byref(n), pp)
    return sorted({(c.ReportID, c.ReportCount * c.BitSize // 8) for c in arr[: n.value]})


def main():
    paths = find_ds4_path()
    if not paths:
        sys.exit("No encontré el DS4 (HID VID 054C).")
    for path in paths:
        print("Dispositivo:", path)
        h = k32.CreateFileW(path, GENERIC_READ | GENERIC_WRITE, FILE_SHARE_RW, None, OPEN_EXISTING, 0, None)
        if h == INVALID:
            h = k32.CreateFileW(path, GENERIC_READ, FILE_SHARE_RW, None, OPEN_EXISTING, 0, None)
            print("  (solo lectura; error RW =", ctypes.get_last_error(), ")")
        if h == INVALID:
            print("  No se pudo abrir, error", ctypes.get_last_error())
            continue
        pp = ctypes.c_void_p()
        hid.HidD_GetPreparsedData(h, ctypes.byref(pp))
        caps = HIDP_CAPS()
        hid.HidP_GetCaps(pp, ctypes.byref(caps))
        print(f"  Largo reporte entrada={caps.InputReportByteLength} salida={caps.OutputReportByteLength} "
              f"feature={caps.FeatureReportByteLength}")
        for name, t, cnt in (("Entrada", 0, caps.NumberInputValueCaps), ("Salida", 1, caps.NumberOutputValueCaps),
                             ("Feature", 2, caps.NumberFeatureValueCaps)):
            ids = report_ids(pp, t, cnt)
            print(f"  {name}: " + ", ".join(f"0x{i:02X}({sz}B)" for i, sz in ids))
        buf = ctypes.create_string_buffer(caps.InputReportByteLength)
        read = wintypes.DWORD()
        if k32.ReadFile(h, buf, len(buf), ctypes.byref(read), None):
            data = buf.raw[: read.value]
            print(f"  Reporte leído: id=0x{data[0]:02X}, {read.value} bytes, primeros: {data[:16].hex(' ')}")
        hid.HidD_FreePreparsedData(pp)
        k32.CloseHandle(h)


if __name__ == "__main__":
    main()
