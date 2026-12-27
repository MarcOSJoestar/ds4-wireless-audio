"""Nombre con que Windows muestra la salida del cable virtual («Audífonos Wireless DS4 (DualShock 4)»).

Windows guarda el nombre de cada salida de audio en el registro (MMDevices). Los usuarios normales pueden
cambiarlo (es lo mismo que hace Sonido > Propiedades > nombre), así que no hace falta ser administrador.
El cable se reconoce por su driver (VBAudioVACWDM), que no cambia aunque se renombre. Los nombres
originales se guardan para devolverlos al desactivar la opción o al desinstalar.

Con el micrófono del control en Windows (ds4_routing), el cable lleva la voz: su entrada de grabación
(«CABLE Output») se muestra como «Micrófono DS4 Wireless», y su salida con un nombre que avisa que no hay que
elegirla (lo que suene ahí se oiría en el micrófono).

Con la opción «Audio y micrófono con Hi-Fi Cable», VB-Cable lleva el sonido del PC como siempre y la voz va
por Hi-Fi Cable (otro cable gratis de VB-Audio, driver VBAudioHFVAIO): sus nombres cambian igual que arriba.

VB-Cable instala además «CABLE In 16ch», que la app no usa: se oculta (como «Deshabilitar» en el panel de
Sonido) para que no confunda, y se vuelve a mostrar en los mismos casos. Hi-Fi Cable también se oculta con las
otras dos opciones (ahí no se usa y en las listas de sonido se vería «Hi-Fi Cable»); vuelve con la tercera.
"""
import time
import json
import os
import winreg

import ds4_config

ROOT = r"SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render"
CAPTURE_ROOT = r"SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Capture"
P_NAME = "{a45c254e-df1c-4efd-8020-67d146a850e0},2"      # PKEY_Device_DeviceDesc   («CABLE Input»)
P_IFACE = "{b3f8fa53-0004-438e-9003-51a46e139bfc},6"     # PKEY_DeviceInterface_FriendlyName («VB-Audio Virtual Cable»)
P_SERVICE = "{a8b865dd-2e3d-4094-ad97-e593a70c75d6},8"   # servicio del driver
VB_SERVICE = "VBAudioVACWDM"
HIFI_SERVICE = "VBAudioHFVAIO"                           # Hi-Fi Cable (segundo cable, para la voz)
IFACE_NAME = "DualShock 4"
BACKUP = os.path.join(ds4_config.CONFIG_DIR, "nombre_original.json")
BACKUP_MIC = os.path.join(ds4_config.CONFIG_DIR, "nombre_original_microfono.json")
BACKUP_HIFI = os.path.join(ds4_config.CONFIG_DIR, "nombre_original_hifi.json")
BACKUP_HIFI_MIC = os.path.join(ds4_config.CONFIG_DIR, "nombre_original_hifi_microfono.json")
HIDDEN = os.path.join(ds4_config.CONFIG_DIR, "salidas_ocultas.json")   # las que ocultó la app (para mostrarlas)
HIDDEN_HIFI = os.path.join(ds4_config.CONFIG_DIR, "hifi_oculto.json")  # [[guid, capture]] que ocultó la app
HIDDEN_BIT = 0x10000000                                                 # DeviceState de una salida oculta
_READ = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
_WRITE = winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY


def _value(key, name):
    try:
        return winreg.QueryValueEx(key, name)[0]
    except OSError:
        return None


def cable_endpoints(capture=False, service=VB_SERVICE):
    """[(guid, nombre, interfaz)] de las salidas (o, con capture, las entradas) del cable virtual
    (con service=HIFI_SERVICE, de Hi-Fi Cable)."""
    found = []
    try:
        root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, CAPTURE_ROOT if capture else ROOT, 0, _READ)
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
                    if (_value(p, P_SERVICE) or "").lower() == service.lower():
                        found.append((guid.lower(), _value(p, P_NAME) or "", _value(p, P_IFACE) or ""))
            except OSError:
                continue
    return found


def main_cable(capture=False, service=VB_SERVICE):
    """(guid, nombre, interfaz) de la salida principal del cable (no la de 16 canales), o None.
    Con capture: su entrada de grabación («CABLE Output»). Con service=HIFI_SERVICE: la de Hi-Fi Cable."""
    for ep in cable_endpoints(capture, service):
        if "16" not in ep[1]:
            return ep
    return None


def _write(guid, name, iface, capture=False):
    # Por el servicio de audio: así el mezclador de Windows y los programas abiertos se enteran del nombre nuevo
    # (escribiendo el registro directo seguían mostrando el anterior, p. ej. «Hi-Fi Cable Output»).
    try:
        import audio_default
        dev_id = (audio_default.CAPTURE_ID_PREFIX if capture else audio_default.RENDER_ID_PREFIX) + guid
        if (audio_default.set_endpoint_text(dev_id, P_IFACE, iface)
                and audio_default.set_endpoint_text(dev_id, P_NAME, name)):
            return
    except Exception:  # noqa: BLE001 - si no se puede, como antes: el registro
        pass
    root = CAPTURE_ROOT if capture else ROOT
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, root + "\\" + guid + r"\Properties", 0, _WRITE) as p:
        winreg.SetValueEx(p, P_NAME, 0, winreg.REG_SZ, name)
        winreg.SetValueEx(p, P_IFACE, 0, winreg.REG_SZ, iface)


def hifi_installed():
    return bool(main_cable(True, HIFI_SERVICE) and main_cable(False, HIFI_SERVICE))


def _backup(capture, service):
    if service == HIFI_SERVICE:
        return BACKUP_HIFI_MIC if capture else BACKUP_HIFI
    return BACKUP_MIC if capture else BACKUP


def rename(name, capture=False, service=VB_SERVICE):
    """Mostrar el cable como «name (DualShock 4)». Devuelve True si quedó así.
    Con capture: su entrada de grabación (el micrófono)."""
    ep = main_cable(capture, service)
    if not ep:
        return False
    guid, cur_name, cur_iface = ep
    if (cur_name, cur_iface) == (name, IFACE_NAME):
        return True
    backup = _backup(capture, service)
    if not os.path.exists(backup):          # guardar el nombre original solo la primera vez
        os.makedirs(ds4_config.CONFIG_DIR, exist_ok=True)
        with open(backup, "w", encoding="utf-8") as f:
            json.dump({"guid": guid, "nombre": cur_name, "interfaz": cur_iface}, f, ensure_ascii=False)
    try:
        _write(guid, name, IFACE_NAME, capture)
        return True
    except OSError:
        return False


def restore(capture=False, service=VB_SERVICE):
    """Devolver el nombre original («CABLE Input» o, con capture, «CABLE Output»). True si no queda nada."""
    backup = _backup(capture, service)
    if not os.path.exists(backup):
        return True
    try:
        with open(backup, encoding="utf-8") as f:
            orig = json.load(f)
        if any(ep[0] == orig["guid"] for ep in cable_endpoints(capture, service)):
            _write(orig["guid"], orig["nombre"], orig["interfaz"], capture)
        os.remove(backup)
        return True
    except (OSError, ValueError, KeyError):
        return False


def _state(guid, capture=False):
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, (CAPTURE_ROOT if capture else ROOT) + "\\" + guid, 0,
                            _READ) as k:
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


def restore_hifi():
    a = restore(capture=False, service=HIFI_SERVICE)
    return restore(capture=True, service=HIFI_SERVICE) and a


def _hidden_hifi():
    try:
        with open(HIDDEN_HIFI, encoding="utf-8") as f:
            return [[g, bool(c)] for g, c in json.load(f)]
    except (OSError, ValueError, TypeError):
        return []


def hide_hifi():
    """Ocultar Hi-Fi Cable (su salida y su entrada) mientras no se usa. Solo anota lo que ocultó la app: si ya
    estaba oculto (quizá por el usuario) no se toca después."""
    import audio_default
    hidden = _hidden_hifi()
    for capture in (False, True):
        for guid, _name, _iface in cable_endpoints(capture, HIFI_SERVICE):
            if [guid, capture] in hidden or _state(guid, capture) & HIDDEN_BIT:
                continue
            if audio_default.set_output_visible(guid, False, capture):
                hidden.append([guid, capture])
    if hidden:
        os.makedirs(ds4_config.CONFIG_DIR, exist_ok=True)
        with open(HIDDEN_HIFI, "w", encoding="utf-8") as f:
            json.dump(hidden, f)
    return True


def show_hifi(wait=3.0):
    """Volver a mostrar lo que ocultó hide_hifi. Espera (hasta `wait` s) a que Windows lo tenga listo para usar.
    True si no queda nada por hacer."""
    import audio_default
    if not os.path.exists(HIDDEN_HIFI):
        return True
    present = {(ep[0], c) for c in (False, True) for ep in cable_endpoints(c, HIFI_SERVICE)}
    todo = [(g, c) for g, c in _hidden_hifi() if (g, c) in present]
    ok = all([audio_default.set_output_visible(g, True, c) for g, c in todo])
    if ok:
        os.remove(HIDDEN_HIFI)
    end = time.time() + wait
    while todo and time.time() < end and any(_state(g, c) & HIDDEN_BIT for g, c in todo):
        time.sleep(0.1)
    return ok


def restore_all():
    """Todos los nombres como eran y las salidas ocultas visibles (al desinstalar)."""
    ok = [show_extra(), show_hifi(), restore(), restore(capture=True), restore_hifi()]
    return all(ok)


def apply(cfg, mic_mode=False, hifi=False):
    """Según la configuración: renombrar y ocultar la de 16 canales, o dejar todo como estaba.
    mic_mode: VB-Cable lleva la voz del control (micrófono en Windows) y no el sonido del PC.
    hifi: VB-Cable lleva el sonido del PC y Hi-Fi Cable la voz."""
    if not mic_mode:
        restore(capture=True)
    if not hifi:
        restore_hifi()
    if cfg.get("renombrar_salida", True):
        from ds4_i18n import t
        hide_extra()
        if hifi:
            show_hifi()
            rename(t(ds4_config.MIC_NAME), capture=True, service=HIFI_SERVICE)
        else:
            hide_hifi()                     # sin usarse, no aparece «Hi-Fi Cable» en las listas de sonido
            rename(t("No usar: lleva el micrófono del control"), service=HIFI_SERVICE)
        if mic_mode:
            rename(t(ds4_config.MIC_NAME), capture=True)
            return rename(t("No usar: lleva el micrófono del control"))
        return rename(t(cfg.get("nombre_salida") or ds4_config.DEFAULTS["nombre_salida"]))
    return restore_all()


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["restaurar"]:
        print("restaurado" if restore_all() else "no se pudo restaurar")
    for service in (VB_SERVICE, HIFI_SERVICE):
        for ep in cable_endpoints(service=service) + cable_endpoints(capture=True, service=service):
            print(service, ep)
