"""Idiomas de DS4 Wireless Audio.

Los textos se escriben en español en el código y se traducen con t("texto"). Las traducciones están en
el paquete idiomas/ (una fila por texto con los 13 idiomas). Si falta una, se usa la inglesa (o la española
si ese es el idioma). El idioma sale de la configuración ("idioma": "auto" = el de Windows).
"""
import ctypes
import locale

LANGS = {
    "auto": None,
    "es": "Español", "en": "English", "pt": "Português (Brasil)", "fr": "Français", "de": "Deutsch",
    "it": "Italiano", "ja": "日本語", "zh": "简体中文", "ko": "한국어", "ru": "Русский", "th": "ไทย",
    "sv": "Svenska", "pl": "Polski", "tr": "Türkçe",
}
_cache = {}
_state = {"lang": None, "mtime": None, "checked": 0.0}


def windows_language():
    """Código de dos letras del idioma de la interfaz de Windows (p. ej. 'es'), o 'en' si no lo tenemos."""
    try:
        lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        name = locale.windows_locale.get(lcid, "")
    except (AttributeError, OSError):
        name = ""
    code = name.split("_")[0].lower()
    return code if code in LANGS and code != "auto" else "en"


def _table(code):
    if code not in _cache:
        try:
            import idiomas
            _cache[code] = idiomas.table(code)
        except ImportError:
            _cache[code] = {}
    return _cache[code]


def language():
    """Idioma en uso (vuelve a mirar la configuración como mucho dos veces por segundo)."""
    import time

    import ds4_config
    now = time.monotonic()
    if _state["lang"] is None or now - _state["checked"] > 0.5:
        _state["checked"] = now
        m = ds4_config.mtime()
        if m != _state["mtime"] or _state["lang"] is None:
            _state["mtime"] = m
            chosen = ds4_config.load().get("idioma", "auto")
            _state["lang"] = windows_language() if chosen not in LANGS or chosen == "auto" else chosen
    return _state["lang"]


def t(text, **kw):
    """Traducir un texto escrito en español; los {nombres} se rellenan con kw."""
    code = language()
    out = text
    if code != "es":
        out = _table(code).get(text) or _table("en").get(text) or text
    return out.format(**kw) if kw else out

