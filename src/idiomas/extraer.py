"""Revisa las traducciones: que estén todos los textos del código, en los 13 idiomas y con los mismos {marcadores}.

    python src/idiomas/extraer.py       -> lista de textos a traducir y qué falta
"""
import ast
import os
import string
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
FILES = ("ds4_settings.py", "ds4_tray.py", "ds4_overlay.py", "ds4_devname.py", "ds4_help.py")
# Nombres de teclas y botones que no se traducen.
NO_WORDS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") | {"Enter", "Esc", "Tab", "Ctrl", "Alt", "Shift", "Windows",
                                                         "R2", "L2", "R1", "L1", "Options", "Share", "PS"}


def keys():
    """Textos en t("...") del código y en las listas que se muestran traducidas."""
    found = []
    for name in FILES:
        path = os.path.join(ROOT, name)
        if not os.path.exists(path):
            continue
        tree = ast.parse(open(path, encoding="utf-8-sig").read())
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "t"
                    and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                found.append(node.args[0].value)
    import ds4_config as c
    import ds4_input as i
    from ds4_settings import OVERLAY_POS
    found += list(c.MODES.values()) + list(c.MULTI_QUALITY.values()) + list(c.LIGHT_PATTERNS.values())
    found += [p["nombre"] for p in c.SPEAKER_PRESETS.values()] + [p["nombre"] for p in c.HEADPHONE_PRESETS.values()]
    found += list(i.STICKS.values()) + list(OVERLAY_POS.values()) + list(i.BUTTON_NAMES.values())
    found += list(i.PRESET_NAMES.values()) + list(i.PRESET_INFO.values())
    import ds4_theme
    found += list(ds4_theme.THEMES.values())
    import ds4_games
    found += list(ds4_games.CHOICES.values()) + list(ds4_games.SETTING_NAMES.values())
    import ds4_multi
    found += list(ds4_multi.MODES.values())
    found += [a for a in i.ACTIONS if not (a.startswith("F") and a[1:].isdigit())]
    found += [c.DEFAULTS["nombre_salida"], c.MIC_NAME, "desde el menú", "sin uso"]
    found += ["panel táctil"] + [i.combo_problem(b, o) for b, o in
                                 ((["L1"], ()), (["PS", "share"], ()), (["L1", "R1"], (["R1", "L1"],)))]
    try:
        import ds4_help
        found += ds4_help.texts()
    except ImportError:
        pass
    out = []
    for k in found:
        if k not in out and k not in NO_WORDS:
            out.append(k)
    return out


def fields(s):
    return sorted(f[1] for f in string.Formatter().parse(s) if f[1])


def main():
    import idiomas
    ks = keys()
    rows = idiomas.ROWS
    missing = [k for k in ks if k not in rows]
    extra = [k for k in rows if k not in ks]
    short = [k for k in ks if k in rows and len(rows[k]) != len(idiomas.ORDER)]
    bad = [(k, idiomas.ORDER[i]) for k in ks if k in rows for i, v in enumerate(rows[k]) if fields(v) != fields(k)]
    print(f"{len(ks)} textos; faltan {len(missing)}, sobran {len(extra)}, filas incompletas {len(short)}, "
          f"marcadores distintos {len(bad)}")
    for k in missing:
        print("  falta:", repr(k[:80]))
    for k in extra:
        print("  sobra:", repr(k[:80]))
    for k in short:
        print("  incompleta:", repr(k[:80]), len(rows[k]))
    for k, lang in bad:
        print("  marcadores:", lang, repr(k[:80]))
    return not (missing or short or bad)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
