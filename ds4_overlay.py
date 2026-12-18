"""Overlay semitransparente: «Micrófono silenciado» / «Audio silenciado» en una esquina de la pantalla.

Una ventanita sin bordes, siempre encima, que deja pasar los clics (no estorba al jugar) y no roba el foco.
Mientras algo está silenciado queda visible; al reactivarlo muestra «activado» un momento y se oculta.
Se ve sobre juegos en ventana o "pantalla completa sin bordes"; en pantalla completa exclusiva Windows
no deja dibujar nada encima.

Corre en su propio hilo con su propio Tk (la bandeja usa pystray en el hilo principal).
"""
import ctypes
import threading
import time

import ds4_config as conf
import ds4_theme
from ds4_i18n import t

POSITIONS = ("arriba_derecha", "arriba_izquierda", "abajo_derecha", "abajo_izquierda")
GWL_EXSTYLE = -20
WS_EX_LAYERED, WS_EX_TRANSPARENT, WS_EX_TOOLWINDOW, WS_EX_NOACTIVATE = 0x80000, 0x20, 0x80, 0x08000000
SHOW_UNMUTED_S = 1.8
SHOW_VOLUME_S = 1.5         # volumen cambiado con el control
SHOW_LIMIT_S = 3.5          # aviso de nivel recomendado
_user32 = ctypes.windll.user32


class Overlay:
    def __init__(self):
        self.thread = None
        self.stop = threading.Event()

    def start(self):
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        win = tk.Toplevel(root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-alpha", 0.82)
        bg = "#1e1e1e"
        win.configure(bg=bg)
        label = tk.Label(win, bg=bg, fg="#ffffff", font=("Segoe UI", 11, "bold"), justify="left",
                         padx=14, pady=8)
        label.pack()
        win.withdraw()
        win.update_idletasks()
        hwnd = _user32.GetParent(win.winfo_id()) or win.winfo_id()
        style = _user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        _user32.SetWindowLongW(hwnd, GWL_EXSTYLE,
                               style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)
        state = {"mtime": None, "cfg": conf.load(), "prev": None, "until": 0.0, "shown": None}

        def lines(cfg, prev):
            out, unmuted = [], []
            for key, on_text, off_text in (
                    ("silenciar_mic", "🎤  " + t("Micrófono silenciado"), "🎤  " + t("Micrófono activado")),
                    ("silenciar_audio", "🔇  " + t("Audio silenciado"), "🔊  " + t("Audio activado"))):
                if cfg.get(key):
                    out.append(on_text)
                elif prev is not None and prev.get(key):
                    unmuted.append(off_text)
            return out, unmuted

        def place():
            win.update_idletasks()
            w, h = win.winfo_reqwidth(), win.winfo_reqheight()
            sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
            pos = state["cfg"].get("overlay_posicion", "arriba_derecha")
            x = 24 if pos.endswith("izquierda") else sw - w - 24
            y = 24 if pos.startswith("arriba") else sh - h - 72
            win.geometry(f"+{x}+{y}")

        def tick():
            if self.stop.is_set():
                root.destroy()
                return
            m = conf.mtime()
            if m != state["mtime"]:
                state["mtime"] = m
                prev, state["cfg"] = state["cfg"], conf.load()
                muted, unmuted = lines(state["cfg"], prev if state["prev"] is not None else None)
                state["prev"] = state["cfg"]
                if unmuted:
                    state["until"] = time.monotonic() + SHOW_UNMUTED_S
                state["unmuted"] = unmuted
                cfg_now, wall = state["cfg"], time.time()
                if prev and cfg_now.get("volumen_cambio") != prev.get("volumen_cambio") \
                        and wall - float(cfg_now.get("volumen_cambio") or 0) < 2:
                    state["vol_until"] = time.monotonic() + SHOW_VOLUME_S
                if prev and cfg_now.get("volumen_tope") != prev.get("volumen_tope") \
                        and wall - float(cfg_now.get("volumen_tope") or 0) < 2:
                    state["limit_until"] = time.monotonic() + SHOW_LIMIT_S
            cfg = state["cfg"]
            muted, _ = lines(cfg, None)
            text_lines = list(muted)
            mono = time.monotonic()
            if mono < state["until"]:
                text_lines += state.get("unmuted", [])
            warn = mono < state.get("limit_until", 0)
            if mono < state.get("vol_until", 0) or warn:
                pct = conf.active_volume_percent(cfg)
                bar = "▮" * round(pct / 10) + "▯" * (10 - round(pct / 10))
                text_lines.append("🔊  " + t("Volumen {n} %", n=pct) + "  " + bar)
            if warn:
                text_lines.append("⚠  " + t("Nivel recomendado. Para subir más, confírmalo en Configuración."))
            text = "\n".join(text_lines) if cfg.get("overlay", True) else ""
            look = (cfg.get("tamano_texto"), cfg.get("alto_contraste"), cfg.get("daltonismo"), cfg.get("tema"))
            if look != state.get("look"):            # accesibilidad: tamaño, contraste y colores
                state["look"], state["shown"] = look, None
                pal = ds4_theme.palette(cfg)
                state["pal"] = pal
                label.config(font=("Segoe UI", round(11 * ds4_theme.scale_factor(cfg)), "bold"))
                win.attributes("-alpha", pal["overlay_alpha"])
                hc = "#ffd400" if cfg.get("alto_contraste") else bg
                win.configure(bg=hc)
                label.pack_configure(padx=2 if cfg.get("alto_contraste") else 0,
                                     pady=2 if cfg.get("alto_contraste") else 0)
            if text != state["shown"]:
                state["shown"] = text
                if text:
                    pal = state["pal"]
                    label.config(text=text, fg=pal["overlay_muted"] if muted or warn else pal["overlay_on"])
                    place()
                    win.deiconify()
                    win.attributes("-topmost", True)
                else:
                    win.withdraw()
            elif text:
                win.attributes("-topmost", True)      # otros programas "siempre encima" pueden taparlo
            root.after(250, tick)

        tick()
        root.mainloop()
        # Liberar Tk en este mismo hilo (si lo libera otro hilo, Tcl aborta al salir).
        del label, win, root, tick, place
        import gc
        gc.collect()


if __name__ == "__main__":
    # Prueba: silencia el micrófono 4 s y lo reactiva (el overlay debe mostrarlo y luego ocultarse).
    ov = Overlay()
    ov.start()
    time.sleep(1)
    cfg = conf.load()
    orig = cfg["silenciar_mic"]
    conf.save(dict(cfg, silenciar_mic=True))
    time.sleep(4)
    conf.save(dict(conf.load(), silenciar_mic=orig))
    time.sleep(3)
    ov.stop.set()
    time.sleep(0.5)
