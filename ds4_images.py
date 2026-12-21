"""Imágenes de los controles (ds4.png, xbox.png) para la ventana de configuración.

Se recortan al contenido (sin el borde transparente) y se achican con buena calidad. Si falta la imagen o Pillow,
devuelve None y la ventana sigue con sus dibujos.
"""
import os
import sys

HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
_cache = {}


def _source(name):
    from PIL import Image
    im = Image.open(os.path.join(HERE, name)).convert("RGBA")
    box = im.getchannel("A").getbbox()
    return im.crop(box) if box else im, box


def size_for(name, width):
    """(ancho, alto) que tendrá la imagen a ese ancho, o None."""
    try:
        im, _ = _source(name)
    except (ImportError, OSError):
        return None
    return width, round(im.height * width / im.width)


def crop_box(name):
    """Recorte usado (x0, y0, x1, y1) en píxeles de la imagen original, para ubicar cosas sobre ella."""
    try:
        return _source(name)[1]
    except (ImportError, OSError):
        return None


def photo(name, width):
    """PhotoImage de la imagen a ese ancho (guardada: Tk la borra si nadie la referencia), o None."""
    key = (name, width)
    if key in _cache:
        return _cache[key]
    try:
        from PIL import Image, ImageTk
        im, _ = _source(name)
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        _cache[key] = ImageTk.PhotoImage(im)
    except (ImportError, OSError):
        _cache[key] = None
    return _cache[key]
