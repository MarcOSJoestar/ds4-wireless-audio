"""Imágenes de los controles (ds4.png, xbox.png) para la ventana de configuración.

Se recortan al contenido (sin el borde transparente) y se achican con buena calidad. Si falta la imagen o Pillow,
devuelve None y la ventana sigue con sus dibujos.
"""
import os
import sys

HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(HERE, "imagenes")   # src/imagenes (en el exe, la misma carpeta dentro del paquete)
_cache = {}


def _source(name):
    from PIL import Image
    im = Image.open(os.path.join(IMG, name)).convert("RGBA")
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


# Ícono de la app (pixel art de 32×32): se agranda sin suavizar, para que los píxeles sigan nítidos.
APP_ICON = "iconoDS4wireless.png"
APP_ICON_PATH = os.path.join(IMG, APP_ICON)


def app_icon(size=64, waiting=False):
    """Imagen PIL del ícono; con waiting=True, en grises (esperando el control). None si falta."""
    try:
        from PIL import Image, ImageOps
        im = Image.open(APP_ICON_PATH).convert("RGBA")
    except (ImportError, OSError):
        return None
    if waiting:
        gray = ImageOps.grayscale(im).point(lambda v: round(v * 0.6))   # apagado: gris y más oscuro
        im = Image.merge("RGBA", (gray, gray, gray, im.getchannel("A")))
    return im.resize((size, size), Image.NEAREST)
