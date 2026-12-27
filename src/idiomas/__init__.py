"""Traducciones de DS4 Wireless Audio.

Cada fila: "texto en español": (en, pt, fr, de, it, ja, zh, ko, ru, th, sv, pl, tr).
Para revisar que no falte nada: python src/idiomas/extraer.py revisar
"""
from idiomas.ui1 import T as _T1
from idiomas.ui2 import T as _T2
from idiomas.ui3 import T as _T3
from idiomas.ui4 import T as _T4
from idiomas.ui5 import T as _T5
from idiomas.ui6 import T as _T6
from idiomas.ui7 import T as _T7
from idiomas.ui8 import T as _T8
from idiomas.ui9 import T as _T9
from idiomas.ui10 import T as _T10
from idiomas.ui11 import T as _T11
from idiomas.ui12 import T as _T12
from idiomas.ui13 import T as _T13
from idiomas.ui14 import T as _T14
from idiomas.ui15 import T as _T15
from idiomas.ui16 import T as _T16
from idiomas.ui17 import T as _T17
from idiomas.ui18 import T as _T18
from idiomas.ui19 import T as _T19
from idiomas.ui20 import T as _T20
from idiomas.ui21 import T as _T21

ORDER = ("en", "pt", "fr", "de", "it", "ja", "zh", "ko", "ru", "th", "sv", "pl", "tr")
ROWS = {**_T1, **_T2, **_T3, **_T4, **_T5, **_T6, **_T7, **_T8, **_T9, **_T10, **_T11, **_T12, **_T13, **_T14, **_T15, **_T16, **_T17, **_T18, **_T19, **_T20, **_T21}
try:
    from idiomas.ayuda import T as _TH
    ROWS.update(_TH)
except ImportError:
    pass


def table(code):
    """{texto en español: traducción} para un idioma."""
    if code not in ORDER:
        return {}
    i = ORDER.index(code)
    return {k: v[i] for k, v in ROWS.items() if len(v) > i and v[i]}
