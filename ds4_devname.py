"""Nombre con que Windows muestra la salida del cable virtual («Audífonos Wireless DS4 (DualShock 4)»).

Windows guarda el nombre de cada salida de audio en el registro (MMDevices). Los usuarios normales pueden
cambiarlo (es lo mismo que hace Sonido > Propiedades > nombre), así que no hace falta ser administrador.
El cable se reconoce por su driver (VBAudioVACWDM), que no cambia aunque se renombre. Los nombres
originales se guardan para devolverlos al desactivar la opción o al desinstalar.

VB-Cable instala además «CABLE In 16ch», que la app no usa: se oculta (como «Deshabilitar» en el panel de
Sonido) para que no confunda, y se vuelve a mostrar en los mismos casos.
"""
import json
import os
import winreg

import ds4_config

ROOT = r"SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render"
P_NAME = "{a45c254e-df1c-4efd-8020-67d146a850e0},2"      # PKEY_Device_DeviceDesc   («CABLE Input»)
P_IFACE = "{b3f8fa53-0004-438e-9003-51a46e139bfc},6"     # PKEY_DeviceInterface_FriendlyName («VB-Audio Virtual Cable»)
P_SERVICE = "{a8b865dd-2e3d-4094-ad97-e593a70c75d6},8"   # servicio del driver
VB_SERVICE = "VBAudioVACWDM"
IFACE_NAME = "DualShock 4"
BACKUP = os.path.join(ds4_config.CONFIG_DIR, "nombre_original.json")
HIDDEN = os.path.join(ds4_config.CONFIG_DIR, "salidas_ocultas.json")   # las que ocultó la app (para mostrarlas)
HIDDEN_BIT = 0x10000000                                                 # DeviceState de una salida oculta
_READ = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
_WRITE = winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY


def _value(key, name):
    try:
        return winreg.QueryValueEx(key, name)[0]
    except OSError:
        return None


def cable_endpoints():
    """[(guid, nombre, interfaz)] de las salidas del cable virtual (también las renombradas)."""
    found = []
    try:
        root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, ROOT, 0, _READ)
    except OSError:
        return found
    with root:
        i = 0
        while True:
            try:
                guid = winreg.EnumKey(root, i)
            except OSError:
                break
            i += 1
            try:
                with winreg.OpenKey(root, guid + r"\Properties", 0, _READ) as p:
                    if (_value(p, P_SERVICE) or "").lower() == VB_SERVICE.lower():
                        found.append((guid.lower(), _value(p, P_NAME) or "", _value(p, P_IFACE) or ""))
            except OSError:
                continue
    return found


def main_cable():
    """(guid, nombre, interfaz) de la salida principal del cable (no la de 16 canales), o None."""
    for ep in cable_endpoints():
        if "16" not in ep[1]:
            return ep
    return None


def _write(guid, name, iface):
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, ROOT + "\\" + guid + r"\Properties", 0, _WRITE) as p:
        winreg.SetValueEx(p, P_NAME, 0, winreg.REG_SZ, name)
        winreg.SetValueEx(p, P_IFACE, 0, winreg.REG_SZ, iface)


def rename(name):
    """Mostrar el cable como «name (DualShock 4)». Devuelve True si quedó así."""
    ep = main_cable()
    if not ep:
        return False
    guid, cur_name, cur_iface = ep
    if (cur_name, cur_iface) == (name, IFACE_NAME):
        return True
    if not os.path.exists(BACKUP):          # guardar el nombre original solo la primera vez
        os.makedirs(ds4_config.CONFIG_DIR, exist_ok=True)
        with open(BACKUP, "w", encoding="utf-8") as f:
            json.dump({"guid": guid, "nombre": cur_name, "interfaz": cur_iface}, f, ensure_ascii=False)
    try:
        _write(guid, name, IFACE_NAME)
        return True
    except OSError:
        return False


def restore():
    """Devolver el nombre original («CABLE Input (VB-Audio Virtual Cable)»). True si no queda nada por hacer."""
    if not os.path.exists(BACKUP):
        return True
    try:
        with open(BACKUP, encoding="utf-8") as f:
            orig = json.load(f)
        if any(ep[0] == orig["guid"] for ep in cable_endpoints()):
            _write(orig["guid"], orig["nombre"], orig["interfaz"])
        os.remove(BACKUP)
        return True
    except (OSError, ValueError, KeyError):
        return False


def _state(guid):
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, ROOT + "\\" + guid, 0, _READ) as k:
            return _value(k, "DeviceState") or 0
    except OSError:
        return 0


def _hidden_list():
    try:
        with open(HIDDEN, encoding="utf-8") as f:
            return list(json.load(f))
    except (OSError, ValueError):
        return []


def hide_extra():
    """Ocultar las otras salidas del cable (la de 16 canales). Solo anota las que ocultó la app."""
    import audio_default
    main = main_cable()
    hidden = _hidden_list()
    for guid, _name, _iface in cable_endpoints():
        if main and guid == main[0] or _state(guid) & HIDDEN_BIT:
            continue                         # la principal, o ya oculta (quizá por el usuario: no se anota)
        if audio_default.set_output_visible(guid, False) and guid not in hidden:
            hidden.append(guid)
    if hidden:
        os.makedirs(ds4_config.CONFIG_DIR, exist_ok=True)
        with open(HIDDEN, "w", encoding="utf-8") as f:
            json.dump(hidden, f)
    return True


def show_extra():
    """Volver a mostrar las salidas que ocultó la app. True si no queda nada por hacer."""
    import audio_default
    if not os.path.exists(HIDDEN):
        return True
    ok = all(audio_default.set_output_visible(g, True) for g in _hidden_list()
             if any(ep[0] == g for ep in cable_endpoints()))
    if ok:
        os.remove(HIDDEN)
    return ok


def apply(cfg):
    """Según la configuración: renombrar y ocultar la de 16 canales, o dejar todo como estaba."""
    if cfg.get("renombrar_salida", True):
        from ds4_i18n import t
        hide_extra()
        return rename(t(cfg.get("nombre_salida") or ds4_config.DEFAULTS["nombre_salida"]))
    return show_extra() and restore()


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["restaurar"]:
        print("restaurado" if show_extra() and restore() else "no se pudo restaurar")
    for ep in cable_endpoints():
        print(ep)
