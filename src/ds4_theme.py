"""Accesibilidad: tamaño del texto, alto contraste y colores para daltonismo.

C es la paleta en uso (la ventana y el overlay leen sus colores de aquí). setup() la llena según la
configuración y ajusta Tk (escala de las letras y estilos ttk).
- Tema: claro, oscuro (modo nocturno) o cálido (oscuro con menos luz azul); "auto" sigue a Windows.
  Los oscuros no usan negro ni blanco puros (cansan menos la vista) y los colores van suavizados.
- Alto contraste: fondo negro, texto blanco, bordes y selección amarillos (tiene prioridad sobre el tema).
- Daltonismo: azul/naranja/bermellón de la paleta Okabe-Ito en vez de verde/rojo; los botones del
  control se marcan con relleno y borde grueso, no solo con el color.
"""
TEXT_SIZES = (100, 125, 150, 175)
THEMES = {"auto": "Automático (como Windows)", "claro": "Claro", "oscuro": "Oscuro (modo nocturno)",
          "calido": "Cálido (menos luz azul, para la noche)"}

NORMAL = {
    "bg": None, "fg": "#000000", "field_bg": "#ffffff", "muted": "#555555", "hint": "#777777", "error": "#bb0000",
    "ok": "#22aa77", "warn": "#b06000", "accent": "#2b6cb0", "edge": "#bbbbbb",
    "meter_bg": "#e8e8e8", "meter_tick": "#999999", "meter_ok": "#33aa33", "meter_mid": "#e0a800",
    "meter_clip": "#dd3333", "meter_peak": "#333333",
    "pad_bg": "#f4f4f4", "pad_body": "#e8e8e8", "pad_off": "#d6d6d6", "pad_edge": "#9a9a9a", "pad_on": "#f59e0b",
    "pad_dot": "#555555", "pad_text": "#000000", "pad_edge_on": "#9a9a9a", "pad_edge_w": 1,
    "face": {"triangulo": "#2bb673", "circulo": "#e5484d", "equis": "#3b82f6", "cuadrado": "#d36ac2"},
    "overlay_muted": "#ffb020", "overlay_on": "#7ee07e", "overlay_alpha": 0.82,
}
# Modo nocturno: grises oscuros suaves y texto gris claro (contraste ~12:1, sin el brillo del blanco puro).
DARK = {
    "bg": "#202124", "fg": "#e3e3e3", "field_bg": "#2a2b2f", "muted": "#b8bcc2", "hint": "#9aa0a6",
    "error": "#f28b82", "ok": "#81c995", "warn": "#fdd663", "accent": "#8ab4f8", "edge": "#5f6368",
    "meter_bg": "#2a2b2f", "meter_tick": "#80868b", "meter_ok": "#81c995", "meter_mid": "#fdd663",
    "meter_clip": "#f28b82", "meter_peak": "#e3e3e3",
    "pad_bg": "#202124", "pad_body": "#2d2e32", "pad_off": "#3c4043", "pad_edge": "#6f747a", "pad_on": "#f6b44b",
    "pad_dot": "#bdc1c6", "pad_text": "#e3e3e3", "pad_edge_on": "#6f747a", "pad_edge_w": 1,
    "face": {"triangulo": "#5cc497", "circulo": "#ee7b7f", "equis": "#7aa7f7", "cuadrado": "#d991cf"},
    # Tk/ttk
    "border": "#5f6368", "border_w": 1, "tab_bg": "#2a2b2f", "tab_sel_bg": "#3c4043", "tab_sel_fg": "#e3e3e3",
    "button_bg": "#303134", "button_active": "#3c4043", "trough": "#3c4043", "frame_label": "#b8bcc2",
    "select_fg": "#202124", "disabled_fg": "#7d8288",
}
# Cálido: como el oscuro pero en tonos ámbar/sepia (casi sin azul), para usar de noche.
WARM = {
    "bg": "#1f1b16", "fg": "#ecdcc6", "field_bg": "#29231c", "muted": "#cdb89c", "hint": "#a8957c",
    "error": "#f0907a", "ok": "#b5cf86", "warn": "#f2c46d", "accent": "#e3a868", "edge": "#5c4f40",
    "meter_bg": "#29231c", "meter_tick": "#7d6c58", "meter_ok": "#b5cf86", "meter_mid": "#f2c46d",
    "meter_clip": "#f0907a", "meter_peak": "#ecdcc6",
    "pad_bg": "#1f1b16", "pad_body": "#2c251d", "pad_off": "#3d3328", "pad_edge": "#76664f", "pad_on": "#f2a65a",
    "pad_dot": "#cdb89c", "pad_text": "#ecdcc6", "pad_edge_on": "#76664f",
    "face": {"triangulo": "#a9c97a", "circulo": "#ee8c74", "equis": "#d8b98c", "cuadrado": "#d9a0a6"},
    "border": "#5c4f40", "tab_bg": "#29231c", "tab_sel_bg": "#3d3328", "tab_sel_fg": "#ecdcc6",
    "button_bg": "#2e271f", "button_active": "#3d3328", "trough": "#3d3328", "frame_label": "#cdb89c",
    "select_fg": "#1f1b16", "disabled_fg": "#857661", "overlay_on": "#b5cf86", "overlay_muted": "#f2b45a",
}
# Okabe-Ito: se distinguen con protanopia, deuteranopia y tritanopia.
COLORBLIND = {
    "ok": "#0072b2", "error": "#d55e00", "warn": "#e69f00",
    "meter_ok": "#0072b2", "meter_mid": "#e69f00", "meter_clip": "#d55e00",
    "pad_on": "#e69f00", "pad_edge_on": "#000000", "pad_edge_w": 3,
    "face": {"triangulo": "#e69f00", "circulo": "#e69f00", "equis": "#e69f00", "cuadrado": "#e69f00"},
    "overlay_on": "#56b4e9",
}
# Okabe-Ito en versión clara, para que se lea sobre fondo oscuro.
DARK_COLORBLIND = {
    "ok": "#56b4e9", "error": "#f08a4b", "warn": "#e69f00", "meter_ok": "#56b4e9", "meter_mid": "#e69f00",
    "meter_clip": "#f08a4b", "pad_on": "#e69f00", "pad_edge_on": "#ffffff", "pad_edge_w": 3,
    "face": {"triangulo": "#e69f00", "circulo": "#e69f00", "equis": "#e69f00", "cuadrado": "#e69f00"},
}
HIGH_CONTRAST = {
    "bg": "#000000", "fg": "#ffffff", "field_bg": "#000000", "muted": "#ffffff", "hint": "#e0e0e0",
    "error": "#ff6b6b", "ok": "#7CFC00", "warn": "#ffd400", "accent": "#ffd400", "edge": "#ffd400",
    "meter_bg": "#000000", "meter_tick": "#ffffff", "meter_peak": "#ffffff",
    "pad_bg": "#000000", "pad_body": "#1a1a1a", "pad_off": "#000000", "pad_edge": "#ffffff", "pad_dot": "#ffffff",
    "pad_text": "#ffffff", "pad_edge_on": "#ffffff", "pad_edge_w": 2,
    "overlay_alpha": 0.95,
    "border": "#ffd400", "border_w": 2, "tab_bg": "#1a1a1a", "tab_sel_bg": "#ffd400", "tab_sel_fg": "#000000",
    "button_bg": "#000000", "button_active": "#333333", "trough": "#444444", "frame_label": "#ffd400",
    "select_fg": "#000000", "disabled_fg": "#9a9a9a",
}
HIGH_CONTRAST_COLORBLIND = {"error": "#ff9e4a", "ok": "#56b4e9", "warn": "#ffd400", "pad_edge_on": "#ffffff"}

C = dict(NORMAL)


def windows_dark():
    """¿Windows está en modo oscuro para las apps?"""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
    except OSError:
        return False


def theme_of(cfg):
    """claro / oscuro / calido (resuelve "auto")."""
    mode = cfg.get("tema", "auto")
    if mode not in THEMES:
        mode = "auto"
    if mode == "auto":
        return "oscuro" if windows_dark() else "claro"
    return mode


def is_dark(cfg):
    return bool(cfg.get("alto_contraste")) or theme_of(cfg) != "claro"


def palette(cfg):
    """Paleta para esta configuración (sin tocar Tk; la usa también el overlay)."""
    p = dict(NORMAL)
    theme = theme_of(cfg)
    if theme != "claro":
        p.update(DARK)
        if theme == "calido":
            p.update(WARM)
    if cfg.get("daltonismo"):
        p.update(COLORBLIND if theme == "claro" else DARK_COLORBLIND)
    if cfg.get("alto_contraste"):
        p.update(HIGH_CONTRAST)
        if cfg.get("daltonismo"):
            p.update(HIGH_CONTRAST_COLORBLIND)
    return p


def scale_factor(cfg):
    size = int(cfg.get("tamano_texto", 100) or 100)
    return max(100, min(200, size)) / 100


def setup(root, cfg):
    """Aplicar tamaño del texto y colores a esta ventana de Tk (antes de crear los controles)."""
    from tkinter import ttk
    C.clear()
    C.update(palette(cfg))
    f = scale_factor(cfg)
    if f != 1:
        root.tk.call("tk", "scaling", float(root.tk.call("tk", "scaling")) * f)   # letras en puntos: crecen
    style = ttk.Style(root)
    if not is_dark(cfg):
        if "vista" in style.theme_names():
            style.theme_use("vista")
        return
    dark_title_bar(root)
    bg, fg, acc, field = C["bg"], C["fg"], C["accent"], C["field_bg"]
    border, bw, off = C["border"], C["border_w"], C["disabled_fg"]
    style.theme_use("clam")
    root.configure(bg=bg)
    style.configure(".", background=bg, foreground=fg, fieldbackground=field, bordercolor=border, lightcolor=bg,
                    darkcolor=bg, focuscolor=acc, selectbackground=acc, selectforeground=C["select_fg"],
                    insertcolor=fg, troughcolor=C["trough"], arrowcolor=fg)
    style.configure("TButton", background=C["button_bg"], foreground=fg, bordercolor=border, borderwidth=bw,
                    focusthickness=bw, padding=(8, 2))
    style.configure("TCombobox", padding=(4, 1))
    style.map("TButton", background=[("pressed", acc), ("active", C["button_active"]), ("disabled", bg)],
              foreground=[("pressed", C["select_fg"]), ("disabled", off)])
    style.configure("TNotebook", background=bg, bordercolor=border)
    style.configure("TNotebook.Tab", background=C["tab_bg"], foreground=fg, bordercolor=border, padding=(8, 3))
    style.map("TNotebook.Tab", background=[("selected", C["tab_sel_bg"])], foreground=[("selected", C["tab_sel_fg"])])
    style.configure("TLabelframe", background=bg, bordercolor=border)
    style.configure("TLabelframe.Label", background=bg, foreground=C["frame_label"])
    style.configure("TCheckbutton", background=bg, foreground=fg, indicatorbackground=field,
                    indicatorforeground=acc, indicatormargin=2)
    style.map("TCheckbutton", background=[("active", C["button_active"])],
              indicatorbackground=[("selected", field)], indicatorforeground=[("selected", acc)],
              foreground=[("disabled", off)])
    style.configure("TRadiobutton", background=bg, foreground=fg, indicatorbackground=field,
                    indicatorforeground=acc, indicatormargin=2)
    style.map("TRadiobutton", background=[("active", C["button_active"])],
              indicatorbackground=[("selected", field)], indicatorforeground=[("selected", acc)],
              foreground=[("disabled", off)])
    style.configure("TCombobox", fieldbackground=field, foreground=fg, background=C["button_bg"], arrowcolor=fg)
    style.map("TCombobox", fieldbackground=[("readonly", field), ("disabled", bg)],
              foreground=[("readonly", fg), ("disabled", off)],
              selectbackground=[("readonly", field)], selectforeground=[("readonly", fg)])
    style.configure("Horizontal.TScale", background=acc, troughcolor=C["trough"])
    style.configure("TScrollbar", background=C["button_bg"], troughcolor=bg, arrowcolor=fg)
    root.option_add("*TCombobox*Listbox.background", field)
    root.option_add("*TCombobox*Listbox.foreground", fg)
    root.option_add("*TCombobox*Listbox.selectBackground", acc)
    root.option_add("*TCombobox*Listbox.selectForeground", C["select_fg"])


def dark_title_bar(root):
    """Barra de título oscura (Windows 10 20H1+ / 11); si no se puede, queda la normal."""
    try:
        import ctypes
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id()) or root.winfo_id()
        on = ctypes.c_int(1)
        for attr in (20, 19):            # DWMWA_USE_IMMERSIVE_DARK_MODE (19 en versiones viejas)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(on), 4) == 0:
                break
    except Exception:  # noqa: BLE001 - solo estética
        pass
