"""Prueba del acorde con el Wi-Fi apagado (Claude no puede lanzarla porque necesita internet).

1. Ejecuta este script (doble clic en prueba_sin_wifi.bat).
2. Apaga el Wi-Fi (Win + A, botón Wi-Fi en gris). El script espera hasta 3 minutos.
3. Cuando detecta el Wi-Fi apagado, reproduce el acorde 30 s en el DS4 (luz violeta).
4. Vuelve a encender el Wi-Fi y cuéntale a Claude cómo sonó; el resultado queda en resultado_sin_wifi.txt.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "resultado_sin_wifi.txt")


def wifi_status():
    ps = "(Get-NetAdapter -Physical | Where-Object { $_.InterfaceDescription -match 'Wi-?Fi|Wireless|WLAN' }).Status"
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout
    return out.strip() or "desconocido"


def main():
    print("Apaga el Wi-Fi ahora (Win + A -> botón Wi-Fi en gris). Esperando...")
    deadline = time.time() + 180
    status = wifi_status()
    while status == "Up":
        if time.time() > deadline:
            sys.exit("El Wi-Fi siguió encendido 3 minutos; prueba cancelada.")
        time.sleep(1)
        status = wifi_status()
    print(f"Wi-Fi: {status}. Esperando 3 s y reproduciendo el acorde (30 s, luz violeta)...")
    time.sleep(3)
    result = subprocess.run([sys.executable, os.path.join(HERE, "ds4_audio.py"), "--file",
                             os.path.join(HERE, "prueba_continua.wav"), "--rgb", "8000FF"],
                            capture_output=True, text=True, cwd=HERE)
    with open(LOG, "w", encoding="utf-8") as f:
        f.write(f"Estado Wi-Fi durante la prueba: {status}\n{time.ctime()}\n\n{result.stdout}{result.stderr}")
    print(result.stdout, result.stderr)
    print("Listo. Ya puedes volver a encender el Wi-Fi y contarle a Claude cómo sonó.")


if __name__ == "__main__":
    main()
