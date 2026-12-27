"""Punto de entrada de la versión instalable (DS4WirelessAudio.exe).

  DS4WirelessAudio.exe                 -> ícono en la bandeja (lo normal)
  DS4WirelessAudio.exe settings        -> ventana de configuración
  DS4WirelessAudio.exe audio [opciones]-> envío de audio (lo lanza la bandeja)
  DS4WirelessAudio.exe apagar          -> apaga el DS4
  DS4WirelessAudio.exe restaurar       -> vuelve a la salida de sonido anterior (lo usa el desinstalador)
"""
import os
import sys


def _log_to_file(name):
    """El .exe no tiene consola: lo que se imprimiría va a un archivo en %LOCALAPPDATA%\\DS4Audio."""
    if sys.stdout is None or sys.stderr is None:
        folder = os.path.join(os.environ.get("LOCALAPPDATA", "."), "DS4Audio")
        os.makedirs(folder, exist_ok=True)
        f = open(os.path.join(folder, name), "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stdout or f
        sys.stderr = sys.stderr or f
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(line_buffering=True)   # que cada línea llegue al registro al momento
        except (AttributeError, ValueError):
            pass


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "audio":
        _log_to_file("ds4_audio_envio.log")
        sys.argv = [sys.argv[0]] + sys.argv[2:]
        import ds4_audio
        ds4_audio.main()
    elif mode == "settings":
        _log_to_file("ds4_settings.log")
        import ds4_settings
        ds4_settings.main()
    elif mode == "apagar":
        import ds4_power
        sys.exit(0 if ds4_power.power_off() else 1)
    elif mode == "restaurar":
        # Para el desinstalador: salida de Windows anterior (si sigue el cable) y luz normal del control.
        _log_to_file("ds4_restaurar.log")
        import ds4_tray
        ds4_tray.restore_controller()
        ds4_tray.restore_output()
        ds4_tray.restore_mic_route()
        import ds4_devname
        print("Salida de 16 canales:", "visible otra vez" if ds4_devname.show_extra() else "no se pudo mostrar")
        print("Nombre original de la salida:", "restaurado" if ds4_devname.restore() else "no se pudo restaurar")
        print("Nombre original del micrófono:",
              "restaurado" if ds4_devname.restore(capture=True) else "no se pudo restaurar")
        print("Nombres originales de Hi-Fi Cable:", "restaurados" if ds4_devname.restore_hifi() else "no se pudo restaurar")
    else:
        _log_to_file("ds4_tray_salida.log")
        import ds4_tray
        ds4_tray.main()


if __name__ == "__main__":
    main()
