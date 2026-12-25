"""Versión de DS4 Wireless Audio y fecha de la última modificación (para la pestaña «Acerca de»).

Versión: MAYOR.MENOR.ARREGLO. Subir MENOR con cada función nueva (1.1.0) y ARREGLO con cada corrección (1.0.1).
La fecha sale del último commit de git; en el exe compilado, de _build_info.py, que escribe crear_instalador.ps1.
"""
import datetime
import os
import subprocess

VERSION = "2.0.1"
AUTHOR = "MarcOSJoestar"
DONATE_URL = "https://www.paypal.com/donate/?hosted_button_id=AGNQJDGMN2FMQ"   # vacío = no se muestra
CONTACT_EMAIL = "marcosjoestardev@gmail.com"   # errores y sugerencias (correo público del proyecto)
DONATE_QR = "donar_qr.png"     # el mismo link en código QR, para pagar desde el celular
HERE = os.path.dirname(os.path.abspath(__file__))


def last_modified():
    """Fecha (datetime.date) de la última modificación."""
    try:
        from _build_info import DATE                 # exe compilado
        return datetime.date.fromisoformat(DATE)
    except (ImportError, ValueError):
        pass
    try:                                             # desde el código: último commit
        out = subprocess.run(["git", "log", "-1", "--format=%cs"], cwd=HERE, capture_output=True, text=True,
                             timeout=5, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
        return datetime.date.fromisoformat(out)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    newest = max(os.path.getmtime(os.path.join(HERE, f)) for f in os.listdir(HERE) if f.endswith(".py"))
    return datetime.date.fromtimestamp(newest)


if __name__ == "__main__":
    print(VERSION, last_modified())
