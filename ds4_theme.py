"""Accesibilidad: tamaño del texto, alto contraste y colores para daltonismo.

C es la paleta en uso (la ventana y el overlay leen sus colores de aquí). setup() la llena según la
configuración y ajusta Tk (escala de las letras y estilos ttk).
- Alto contraste: fondo negro, texto blanco, bordes y selección amarillos.
- Daltonismo: azul/naranja/bermellón de la paleta Okabe-Ito en vez de verde/rojo; los botones del
  control se marcan con relleno y borde grueso, no solo con el color.
"""
TEXT_SIZES = (100, 125, 150, 175)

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
# Okabe-Ito: se distinguen con protanopia, deuteranopia y tritanopia.
COLORBLIND = {
    "ok": "#0072b2", "error": "#d55e00", "warn": "#e69f00",
    "meter_ok": "#0072b2", "meter_mid": "#e69f00", "meter_clip": "#d55e00",
    "pad_on": "#e69f00", "pad_edge_on": "#000000", "pad_edge_w": 3,
    "face": {"triangulo": "#e69f00", "circulo": "#e69f00", "equis": "#e69f00", "cuadrado": "#e69f00"},
    "overlay_on": "#56b4e9",
}
HIGH_CONTRAST = {
    "bg": "#000000", "fg": "#ffffff", "field_bg": "#000000", "muted": "#ffffff", "hint": "#e0e0e0",
    "error": "#ff6b6b", "ok": "#7CFC00", "warn": "#ffd400", "accent": "#ffd400", "edge": "#ffd400",
    "meter_bg": "#000000", "meter_tick": "#ffffff", "meter_peak": "#ffffff",
    "pad_bg": "#000000", "pad_body": "#1a1a1a", "pad_off": "#000000", "pad_edge": "#ffffff", "pad_dot": "#ffffff",
    "pad_text": "#ffffff", "pad_edge_on": "#ffffff", "pad_edge_w": 2,
    "overlay_alpha": 0.95,
}
HIGH_CONTRAST_COLORBLIND = {"error": "#ff9e4a", "ok": "#56b4e9", "warn": "#ffd400", "pad_edge_on": "#ffffff"}

C = dict(NORMAL)


def palette(cfg):
    """Paleta para esta configuración (sin tocar Tk; la usa también el overlay)."""
    p = dict(NORMAL)
    if cfg.get("daltonismo"):
        p.update(COLORBLIND)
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
    if not cfg.get("alto_contraste"):
        if "vista" in style.theme_names():
            style.theme_use("vista")
        return
    bg, fg, acc = C["bg"], C["fg"], C["accent"]
    style.theme_use("clam")
    root.configure(bg=bg)
    style.configure(".", background=bg, foreground=fg, fieldbackground=bg, bordercolor=acc, lightcolor=bg,
                    darkcolor=bg, focuscolor=acc, selectbackground=acc, selectforeground="#000000",
                    insertcolor=fg, troughcolor="#333333", arrowcolor=fg)
    style.configure("TButton", background="#000000", foreground=fg, bordercolor=acc, borderwidth=2, focusthickness=2)
    style.map("TButton", background=[("pressed", acc), ("active", "#333333"), ("disabled", "#000000")],
              foreground=[("pressed", "#000000"), ("disabled", "#9a9a9a")])
    style.configure("TNotebook", background=bg, bordercolor=acc)
    style.configure("TNotebook.Tab", background="#1a1a1a", foreground=fg, bordercolor=acc, padding=(8, 3))
    style.map("TNotebook.Tab", background=[("selected", acc)], foreground=[("selected", "#000000")])
    style.configure("TLabelframe", background=bg, bordercolor=acc)
    style.configure("TLabelframe.Label", background=bg, foreground=acc)
    style.configure("TCheckbutton", background=bg, foreground=fg, indicatorbackground="#000000",
                    indicatorforeground=acc, indicatormargin=2)
    style.map("TCheckbutton", background=[("active", "#333333")],
              indicatorbackground=[("selected", "#000000")], indicatorforeground=[("selected", acc)])
    style.configure("TCombobox", fieldbackground="#000000", foreground=fg, background="#1a1a1a", arrowcolor=fg)
    style.map("TCombobox", fieldbackground=[("readonly", "#000000"), ("disabled", "#1a1a1a")],
              foreground=[("readonly", fg), ("disabled", "#9a9a9a")],
              selectbackground=[("readonly", "#000000")], selectforeground=[("readonly", fg)])
    style.configure("Horizontal.TScale", background=acc, troughcolor="#444444")
    root.option_add("*TCombobox*Listbox.background", "#000000")
    root.option_add("*TCombobox*Listbox.foreground", fg)
    root.option_add("*TCombobox*Listbox.selectBackground", acc)
    root.option_add("*TCombobox*Listbox.selectForeground", "#000000")
