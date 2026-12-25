"""Guardar y cargar la configuración en un archivo .sds4 («save DualShock 4»).

Es un JSON en UTF-8, para poder leerlo y compartirlo:

    {"formato": "sds4", "version": 1, "app": "DS4 Wireless Audio", "app_version": "1.0.0",
     "guardado": "2026-12-21T18:00:00", "config": {...}}

No se guarda lo que es propio de esta PC o de este momento: el control elegido para el audio (su número de serie
es la dirección Bluetooth), el dispositivo de captura, si está silenciado y las marcas de tiempo internas.

Al cargar no se confía en el archivo: solo se aceptan opciones conocidas, con el tipo y los valores permitidos.
Lo que no sirve se ignora (y se avisa). El volumen de los audífonos nunca pasa del nivel recomendado: subirlo
más hay que confirmarlo en la app.
"""
import datetime
import json
import re

import ds4_config as conf

FORMAT = "sds4"
VERSION = 1
EXTENSION = ".sds4"
MAX_BYTES = 1_000_000

# Propio de esta PC o de este momento: no va en el archivo ni se carga.
NOT_SAVED = {"control_audio", "entrada", "silenciar_audio", "silenciar_mic", "volumen_alto_hasta",
             "volumen_cambio", "volumen_tope", "atajos_pausa"}

COLOR_KEYS = {"color_parlante", "color_audifonos", "color_control2"}
RANGES = {"volumen_parlante": (0, 79), "volumen_audifonos": (0, conf.SAFE_HP_VOLUME), "ganancia": (0.3, 1.0),
          "brillo": (0, 100), "ganancia_mic": (0, 100), "mouse_velocidad": (0, 100)}
STICK_CHOICES = ("derecho", "izquierdo", "ninguno")


class SDS4Error(Exception):
    """El archivo no es una configuración .sds4 que se pueda cargar."""


def _choices():
    import ds4_i18n
    import ds4_multi
    import ds4_theme
    return {"modo": set(conf.MODES), "perfil_parlante": set(conf.SPEAKER_PRESETS),
            "perfil_audifonos": set(conf.HEADPHONE_PRESETS), "tema": set(ds4_theme.THEMES),
            "tamano_texto": set(ds4_theme.TEXT_SIZES), "idioma": set(ds4_i18n.LANGS),
            "multi_modo": set(ds4_multi.MODES), "apagado_min": set(conf.IDLE_MINUTES),
            "calidad_multi": set(conf.MULTI_QUALITY), "luz_patron": set(conf.LIGHT_PATTERNS),
            "mouse_stick": set(STICK_CHOICES), "mouse_rueda": set(STICK_CHOICES),
            "overlay_posicion": {"arriba_derecha", "arriba_izquierda", "abajo_derecha", "abajo_izquierda"}}


def to_file(cfg):
    """Contenido del archivo .sds4 (texto) para la configuración dada."""
    import ds4_version
    data = {"formato": FORMAT, "version": VERSION, "app": "DS4 Wireless Audio", "app_version": ds4_version.VERSION,
            "guardado": datetime.datetime.now().replace(microsecond=0).isoformat(),
            "config": {k: cfg[k] for k in conf.DEFAULTS if k not in NOT_SAVED and k in cfg}}
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def save(path, cfg):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(to_file(cfg))
    import os
    os.replace(tmp, path)


def _is_str_list(v):
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _check(key, value, choices):
    """El valor si es válido para esa opción (corregido si hace falta), o None si no sirve."""
    default = conf.DEFAULTS[key]
    if key in COLOR_KEYS:
        return value if isinstance(value, str) and re.fullmatch(r"[0-9a-fA-F]{6}", value) else None
    if key in choices:
        return value if value in choices[key] and not isinstance(value, bool) else None
    if key in RANGES:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        lo, hi = RANGES[key]
        value = min(hi, max(lo, value))
        return round(value, 2) if isinstance(default, float) else int(value)
    if key == "mouse_botones":
        ok = isinstance(value, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in value.items())
        return value if ok else None
    if key == "atajos":
        ok = isinstance(value, dict) and all(isinstance(k, str) and _is_str_list(v) for k, v in value.items())
        return {k: v for k, v in value.items() if k in conf.DEFAULT_SHORTCUTS} if ok else None
    if key == "juegos":
        if value is None:
            return None
        ok = isinstance(value, list) and all(
            isinstance(g, dict) and isinstance(g.get("exe"), str) and g["exe"] and
            all(isinstance(k, str) and isinstance(v, str) for k, v in g.items()) for g in value)
        return value if ok else None
    if isinstance(default, bool):
        return value if isinstance(value, bool) else None
    if isinstance(default, (int, float)):
        return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None
    if isinstance(default, str):
        return value if isinstance(value, str) and len(value) <= 200 else None
    return None


def load(path):
    """(opciones válidas del archivo, [claves ignoradas]). Lanza SDS4Error si el archivo no sirve."""
    try:
        with open(path, "rb") as f:
            raw = f.read(MAX_BYTES + 1)
    except OSError as exc:
        raise SDS4Error(str(exc)) from exc
    if len(raw) > MAX_BYTES:
        raise SDS4Error("archivo demasiado grande")
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise SDS4Error("no es un archivo .sds4") from exc
    if not isinstance(data, dict) or data.get("formato") != FORMAT or not isinstance(data.get("config"), dict):
        raise SDS4Error("no es un archivo .sds4")
    version = data.get("version")
    if not isinstance(version, int) or version > VERSION:
        raise SDS4Error("versión más nueva que esta app")
    choices = _choices()
    good, skipped = {}, []
    for key, value in data["config"].items():
        if key not in conf.DEFAULTS or key in NOT_SAVED:
            skipped.append(key)
            continue
        ok = _check(key, value, choices)
        if ok is None and not (key == "juegos" and value is None):
            skipped.append(key)
        else:
            good[key] = ok
    return good, skipped
