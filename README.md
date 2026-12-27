# DS4 Wireless Audio

Audio por **Bluetooth** para el control **DualShock 4 (PS4)** en Windows. Hace sonar el **parlante del control** y los **audífonos conectados a su jack** sin cable USB, como en la consola.

- Control probado: DS4 v2 (CUH-ZCT2, `VID 054C / PID 09CC`), conectado por Bluetooth.
- PC: notebook con Windows 11 y Bluetooth integrado MediaTek MT7921 (Wi-Fi 6 y Bluetooth en un chip).
- Estado: **funciona**. Sin cortes medidos en el parlante ni en los audífonos, con cambio automático entre ambos, ícono en la bandeja y ventana de configuración.

## Requisitos

- **Windows 10 u 11 de 64 bits.**
- **Bluetooth en el PC** (integrado o un adaptador USB).
- **Un DualShock 4 original de Sony** (v1 CUH-ZCT1 o v2 CUH-ZCT2), conectado por Bluetooth.
  - Los controles **no originales** (copias) pueden servir para jugar, pero **el audio y el micrófono pueden no funcionar**: suelen no detectar los audífonos o sonar por el parlante. La app avisa cuando un control parece no original.
- **VB-Cable** (dispositivo de audio virtual, gratis): si falta, el instalador lo descarga de vb-audio.com. Hace falta internet durante la instalación y reiniciar el PC después.
- **Para el micrófono:** audífonos con micrófono y conector de 3,5 mm de 4 polos (como los de PS4 o de celular), enchufados al control.
- **Opcional, para la pestaña Xbox:** ViGEmBus. Viene incluido y el instalador pregunta si instalarlo.

## Licencia

Código libre bajo la [licencia MIT](LICENSE): se puede usar, cambiar y compartir, manteniendo el aviso de copyright. Los componentes de terceros que usa o incluye el instalador (VB-Cable, FFmpeg, ViGEmBus, Python y sus paquetes) siguen con sus propias licencias.

## Descargar

El instalador está en [Releases](../../releases): descarga `DS4WirelessAudio_Setup.exe` y ábrelo: un asistente te deja elegir la carpeta, aceptar los términos y las opciones. Las instrucciones están en `LEEME.txt`, que queda en la carpeta del programa. Para usarlo desde el código, ver la sección 2.

---

## 1. Uso diario

1. Empareja el DS4 por Bluetooth (botón **PS + Share** hasta que la luz parpadee y agrégalo en Configuración → Bluetooth).
2. Abre **DS4 Wireless Audio** desde el **escritorio** o el **menú Inicio**.
3. Aparece un ícono junto al reloj:
   - **Gris:** esperando el control.
   - **Verde:** enviando audio.
4. Windows pasa solo la salida de sonido a **CABLE Input**, y todo el audio de la PC suena en el control.
5. La luz del control indica la salida:
   - **Verde tenue:** parlante del control.
   - **Violeta tenue:** audífonos enchufados al control.
6. Para terminar: clic derecho en el ícono → **Salir**. Se detiene el envío, la luz vuelve a azul tenue y Windows vuelve a la salida que tenías antes (por ejemplo, Altavoces Realtek).

El programa **solo funciona mientras está abierto**. No arranca con Windows, salvo que actives esa opción en la configuración.

### Menú del ícono (clic derecho)

| Opción | Qué hace |
|---|---|
| Configuración… (también con doble clic) | Abre la ventana de ajustes |
| Reiniciar audio | Reinicia el envío si algo se trabó |
| Apagar el control | Corta el Bluetooth y el control se apaga (se enciende con el botón PS) |
| Ver registro | Abre el registro (`%LOCALAPPDATA%\DS4Audio\ds4_audio.log`) |
| Salir | Detiene todo y restaura la salida de Windows |

### Ventana de configuración

Los cambios se aplican **al instante**, sin botón de guardar. Está en tres pestañas: **Audio**, **Micrófono** y **General**. El estado y los botones quedan siempre visibles abajo.

| Ajuste | Opciones | ¿Corta el audio? |
|---|---|---|
| Salida | Automático (según los audífonos) / Siempre parlante / Siempre audífonos | Sí, ~1 s |
| Calidad del parlante | Sin cortes (recomendado) / Equilibrado / Máxima calidad | Sí, ~1 s |
| Calidad de los audífonos | Máxima calidad como la PS4 (recomendado) / Equilibrado / Menos datos | Sí, ~1 s |
| Volumen del parlante y de los audífonos | 0–79 | No |
| Ganancia | 30–100 % (bájala si suena saturado) | No |
| Color de la luz por salida y brillo | Cualquier color, brillo 0–100 % (0 = apagada) | No |
| Capturar audio de | Por defecto "CABLE Output" | Sí, ~1 s |
| Iniciar con Windows | Sí / No (por defecto No) | — |
| Ganancia del micrófono | 0–100 % (por defecto 50 %; al 100 % la voz satura) | No |
| Apagar el control si no se usa | Sí / No (por defecto No), 1–60 minutos | — |

**Pestaña Micrófono (prueba del micrófono de los audífonos):**
- **Barra de nivel** que se mueve en vivo al hablar: verde, amarilla cerca del máximo y roja si satura, con una marca de pico.
- **Probar micrófono:** enciende el micrófono sin grabar.
- **● Grabar:** hasta 1 minuto, con contador.
- **▶ Reproducir:** suena por la salida de Windows; con la app abierta, eso es el control.
- Si el envío de audio está corriendo, la ventana le pide el micrófono a él y la música no se interrumpe. Si no, enciende el micrófono por su cuenta.

**Micrófono en Discord y en juegos** (pestaña Micrófono, activado por defecto, sin instalar nada más):
- Tres modos, en la pestaña Micrófono o en el menú del ícono: **Audio y micrófono** (por defecto), **Solo audio** (como antes de la 2.2.0: el sonido va al control y su micrófono no se usa en Windows) y **Audio y micrófono con Hi-Fi Cable** (ver abajo). Con **Audio y micrófono**, en Windows aparece un micrófono llamado **«Micrófono DS4 Wireless (DualShock 4)»** y queda como predeterminado; en Discord elígelo en *Ajustes → Voz y vídeo → Dispositivo de entrada*.
- **Silenciar micrófono** (o touchpad + L1) también te silencia ahí.
- Cómo funciona: VB-Cable pasa a llevar tu voz (CABLE Input → CABLE Output, renombrado). El sonido del PC se toma de tu salida real (parlantes de la notebook) con captura *loopback*, y esa salida queda **silenciada** mientras el control está conectado, así que todo suena solo en el control. Al desconectar el control, salir de la app o desmarcar la opción, todo vuelve a como estaba.
- En Windows, la salida de VB-Cable aparece como «No usar: lleva el micrófono del control»: no la elijas como salida.
- **Audio y micrófono con Hi-Fi Cable:** usa un segundo cable gratis de VB-Audio, [Hi-Fi Cable](https://vb-audio.com/Cable/) (se instala aparte o con la casilla opcional del instalador; hay que reiniciar). VB-Cable sigue llevando el sonido del PC como en «Solo audio» y la voz va por Hi-Fi Cable, que se muestra como «Micrófono DS4 Wireless». Así **los parlantes del PC no se silencian**, las teclas de volumen funcionan normal y sirve en PCs sin parlantes. Probado en Windows 11 con «Integridad de memoria» activada. Su instalador se pone como salida y micrófono predeterminados: la app lo corrige al abrirse.

**Apagado automático:** el control se apaga si durante el tiempo elegido no suena nada, no se habla por el micrófono (solo cuenta mientras está encendido) y no se tocan botones, gatillos ni sticks. No cuenta el giroscopio. También está el botón **Apagar el control ahora**.

Botones: **Valores recomendados**, **Deshacer cambios** (vuelve a como estaba al abrir la ventana) y **Cerrar**.

La configuración se guarda en `%LOCALAPPDATA%\DS4Audio\config.json`.

---

## 2. Instalación (desde cero en otra PC)

1. **Python 3.12** (o superior) para Windows.
2. Paquetes de Python (versiones probadas en `requirements.txt`):
   ```
   python -m pip install -r requirements.txt
   ```
   Para armar el instalador, en cambio: `python -m pip install -r requirements-build.txt`.
3. **ffmpeg** (trae el codificador SBC):
   ```
   winget install Gyan.FFmpeg
   ```
4. **VB-Cable** (dispositivo de audio virtual, gratis y firmado): descargar el *Driver Pack* desde vb-audio.com, descomprimir y ejecutar `VBCABLE_Setup_x64.exe` como administrador. En esta PC se instaló `VBCABLE_Driver_Pack46.zip`.
5. Abrir la app con doble clic en `iniciar.bat`, o crear un acceso directo a:
   ```
   pythonw.exe "<carpeta del proyecto>\src\ds4_tray.py"
   ```
6. Opcional: renombrar "CABLE Input" a **"Altavoz DS4 Wireless"** en Configuración → Sistema → Sonido. El programa lo sigue encontrando porque busca "(VB-Audio Virtual Cable)".

---

## 3. Cómo funciona

```
Juegos / YouTube / Discord
        │  (salida de Windows = CABLE Input)
        ▼
VB-Cable  ──►  "CABLE Output" (entrada)
        │  captura WASAPI (soundcard), mono 32 kHz, ganancia en Python
        ▼
ffmpeg  ──►  SBC mono (bitpool según el perfil)
        │  parlante: tramas mono tal cual
        │  audífonos: reempaquetadas a canal dual (sbc_repack.py, sin pérdida)
        ▼
Reportes HID de salida 0x12 / 0x14 + contador + CRC32
        │  WriteFile al DS4 por Bluetooth, cada 8–16 ms
        ▼
DS4: parlante (mono) o jack de audífonos (dual)
```

### Archivos

| Carpeta | Qué tiene |
|---|---|
| `src/` | El código de la app (tabla de abajo). |
| `src/imagenes/` | Fotos de los controles, ícono y código QR de donación. |
| `src/idiomas/` | Traducciones a 13 idiomas. Para ver si falta alguna: `python src/idiomas/extraer.py`. |
| `instalador/` | Asistente de instalación (Inno Setup) y el script que lo arma. |
| `docs/` | Documento con el paso a paso de cómo se hizo, con gráficos. |

Dentro de `src/`:

| Archivo | Para qué sirve |
|---|---|
| `ds4_tray.py` | **Programa principal.** Ícono en la bandeja; detecta el DS4, lanza el envío, cambia y restaura la salida de Windows, sale limpio. |
| `ds4_audio.py` | **Motor de envío.** Captura → ffmpeg → SBC → reportes HID. Modo `--auto` (lee la configuración, detecta audífonos, aplica cambios en vivo). También sirve por línea de comandos. |
| `ds4_settings.py` | Ventana de configuración (tkinter). |
| `ds4_config.py` | Valores por defecto, perfiles de calidad, lectura y escritura de `config.json`. |
| `audio_default.py` | Cambia la salida predeterminada de Windows (IPolicyConfig vía ctypes). |
| `probe_ds4.py` | Detección del DS4 por Bluetooth (cfgmgr32, < 1 ms) y sonda de reportes HID. |
| `sbc_repack.py` | Convierte tramas SBC mono a canal dual, bit a bit, sin recodificar. |
| `sbc_tone.py` | Generador de tramas SBC (silencio y tono) y asignación de bits SBC. |
| `tone_test.py` | Primera prueba de sonido (pitido) y helpers del reporte de control y CRC. |

### Uso por línea de comandos (pruebas)

```
python src\ds4_audio.py --cable --auto            # como lo usa la bandeja
python src\ds4_audio.py --cable                   # parlante, configuración por defecto
python src\ds4_audio.py --file cancion.mp3        # un archivo
python src\ds4_audio.py --demo                    # escala de prueba
python src\ds4_audio.py --cable --dual --bitpool 25 --report 14 --headset   # audífonos, como la PS4
```

Opciones útiles: `--vol`, `--hp-vol`, `--gain`, `--rgb`, `--poll`, `--lead-ms`, `--bitpool`, `--report`, `--dual`, `--seconds`.

---

## 4. Protocolo de audio del DS4 por Bluetooth (lo que se descubrió)

Fuentes base: [SensePost – Dual-Pod-Shock](https://sensepost.com/blog/2020/dual-pod-shock-emotional-abuse-of-a-dualshock/), [Habr – audio del DS4](https://habr.com/ru/post/302356/) y [PS Dev Wiki – DS4-BT](https://psdevwiki.com/ps4/DS4-BT). El resto se verificó en este control.

### Reportes HID
- Reportes de salida **0x11 a 0x19**, cada uno 64 bytes más grande que el anterior: 78, 142, 206, 270, 334, 398, 462, 526 y 547 bytes.
- Todos terminan en un **CRC32** (little-endian) calculado sobre `0xA2` + el cuerpo del reporte.
- Windows acepta `WriteFile` con el tamaño exacto del reporte, sin rellenar a 547.

### Reporte de control 0x11 (78 bytes)
| Byte | Valor | Significado |
|---|---|---|
| 1 | `0xC0 \| ms` | Los bits bajos fijan cada cuántos ms el control manda sus reportes de entrada: 0 → ~665/s, 4 → 255/s, 8 → 145/s, 15 → ~70/s |
| 2 | `0xA0` | |
| 3 | `0xF3` | Habilita cambios (luz, vibración, volumen) |
| 4 | `0x04` | |
| 6 / 7 | | Vibración |
| 8–10 | R, G, B | Barra de luz |
| 21 / 22 | 0–79 | Volumen de los audífonos (izquierdo/derecho) |
| 23 | | Volumen del micrófono |
| 24 | 0–79 | Volumen del parlante |
| 25 | `0x85` | Copiado de las capturas de la PS4 |

### Reportes de audio (0x12, 0x13, 0x14, 0x17…)
```
[id] [0x40 | ms] [0xA0] [contador LE, 2 bytes] [ruta] [tramas SBC…] [relleno] [CRC32]
```
- **Contador:** sube según la cantidad de tramas que lleva cada reporte. Si avanza de más, el control cree que se perdieron paquetes y mete silencios; si avanza 1 por reporte, no suena nada.
- **Ruta:** `0x02` = parlante, `0x24` = audífonos. **En la práctica la salida la decide el formato SBC**: el audio **mono va al parlante** y el **dual (dos canales) va a los audífonos**. El byte de ruta por sí solo no cambió nada.

### SBC
- 32 kHz, 16 bloques, 8 subbandas.
- La PS4 usa canal dual, *loudness*, bitpool 25 (tramas de 112 bytes).
- El DS4 **acepta también mono** y otros bitpool; cada trama SBC lleva su propia cabecera.
- Tamaño de trama: mono = `8 + 2 × bitpool` bytes; dual = `12 + 4 × bitpool` bytes.
- El codificador SBC de ffmpeg no hace canal dual, así que se codifica en mono y `sbc_repack.py` duplica el canal (verificado: el resultado decodificado es idéntico muestra a muestra).

### Estado del control (reporte de entrada 0x11, byte 32)
- Bits 0–3: batería.
- Bit 4: cable USB.
- **Bit 5: audífonos enchufados.**
- **Bit 6: micrófono presente.**
- Para que el control mande reportes 0x11 completos hay que leer antes el *feature report* **0x02**. Al conectarse arranca en modo básico (0x01).
- Los reportes de entrada traen una marca de tiempo del reloj del control. Medida contra la PC, la diferencia es de +23 ppm, insignificante.

### Micrófono de los audífonos (descubierto con un script de prueba, `mic_probe.py`, que quedó en el historial de git; implementado en `ds4_mic.py`)
- **Encenderlo:** reporte de control 0x11 con el **byte 2 = 0xA1** (en vez de 0xA0) y la ganancia del micrófono en el **byte 23** (0x00–0x40). Hay que **repetirlo cada ~0,5 s**. Los reportes de audio que enviamos también deben llevar 0xA1 en el byte 2; con 0xA0 el control deja de mandar el micrófono.
- **Lo que manda el control:** reportes de entrada **0x13–0x15** (~113/s), que reemplazan casi por completo a los 0x11.
  - **Byte 1, bit 7:** el reporte trae el estado del control (bytes 3–73, como en el 0x11). El byte de estado sigue siendo el 32.
  - **Byte 2, bit 7:** el reporte trae audio.
- **Bloque de audio:** `[contador 2 B LE][0x01][tramas SBC]`. Empieza en el byte 78 si hay estado, o en el 3 si no. El contador avanza 1 por trama.
- **Formato:** SBC **mono, 16 kHz**, 16 bloques, 8 subbandas, *loudness*, **bitpool 29**, tramas de **66 bytes** (8 ms). Son 125 tramas por segundo; en las pruebas no se perdió ninguna.
- **CRC:** CRC32 de `0xA1` + reporte, en los últimos 4 bytes del largo propio de cada ID.
- Funciona a la vez que el audio de los audífonos (probado: 483 tramas en 4 s con dual bitpool 25 en 0x14).
- Ganancia: con 0x40 la voz satura y 0x20 (50 %) suena bien.

### Apagar el control (`ds4_power.py`)
- Por Bluetooth, el número de serie HID es la dirección del control (12 dígitos hexadecimales, por ejemplo `a1b2c3d4e5f6`).
- Se le pide a la radio que corte el enlace (`IOCTL_BTH_DISCONNECT_DEVICE`, como DS4Windows) y el DS4 se apaga solo.

---

## 5. Cómo se eliminaron los cortes (resumen de las pruebas)

El problema de fondo era el **tiempo de radio Bluetooth**: el chip integrado (Wi-Fi y Bluetooth con antena compartida) no daba abasto. Cuanto menos datos se mandan, menos cortes.

| Paso | Cambio | Efecto |
|---|---|---|
| 1 | Reportes 0x17 (462 B / 16 ms) → 0x14 (270 B / 8 ms) | Menos cortes |
| 2 | Reportes de entrada del control de 665/s → ~70/s (`--poll 15`) | Mejora clara |
| 3 | Reserva inicial de **48 ms**. Con 96 o 192 ms fue peor: el búfer del DS4 es chico | Mejora |
| 4 | Se descartó la diferencia de relojes (barrido de ritmo sin efecto, medido) | — |
| 5 | Modo PS4 (intercalar 0x15) y variantes del contador: sin mejora | — |
| 6 | Dual bitpool 21 en 0x13 | −42 % de cortes |
| 7 | **SBC mono** en 0x13 | −83 % de cortes; la cola Bluetooth dejó de llenarse |
| 8 | **Mono bitpool 12 en 0x12** (142 B / 16 ms, ~71 kbps) | **0 cortes en 5 min medidos** |

Pruebas finales con YouTube y música:
- **Parlante** (mono, bitpool 12, 0x12): sin cortes.
- **Audífonos** (dual, bitpool 25, 0x14, igual que la PS4): **0 cortes en 3 minutos**, "se escucha súper bien".

### Lecciones de medición
- El oído engaña cuando hay pocos cortes, y el enlace varía mucho de una pasada a otra: la misma configuración dio 14 y 44 cortes en dos mediciones. Hay que **comparar alternando varias rondas**.
- `medir_cortes.py` (ya no está en el repositorio; queda en el historial de git) medía de forma objetiva con el micrófono de la notebook. El indicador "contraste" compara la melodía contra 1 s de silencio previo; si baja de 15 dB, la medición no sirve. Una primera versión del indicador estaba mal hecha y descartaba mediciones buenas; ya está corregida.
- Una tabla con todo en 0 cortes y 0,0 dB de contraste significa que **no se grabó nada**, no que no haya cortes.

---

## 6. Problemas conocidos y soluciones

| Síntoma | Causa y solución |
|---|---|
| Vuelven los cortes con Steam abierto | Steam Input también le manda órdenes al DS4. Cerrar Steam o desactivar el soporte de PlayStation en Steam → Configuración → Control. |
| Suena algo saturado por el parlante | El parlante es diminuto. Bajar la **ganancia** o el **volumen del parlante** en la configuración. Con audífonos suena limpio. |
| La PC no suena después de un cierre abrupto | La salida quedó en CABLE Input. Abrir y cerrar el programa (con **Salir**), o elegir otra salida en el ícono de volumen. |
| El ícono queda gris con el control encendido | El DS4 debe estar conectado por **Bluetooth**. Por USB Windows ya tiene su propio audio y el programa lo ignora. |
| Más batería gastada | Mientras está abierto se envía audio todo el tiempo, aunque sea silencio. |

---

## 7. Pendientes e ideas

- **Jugar con audio y micrófono:** probar Steam Input (también escribe en el control) y los juegos con los reportes 0x13–0x15.
- **Estéreo real en los audífonos:** ahora el mismo audio va a los dos oídos. El formato dual permite izquierdo y derecho por separado; habría que codificar cada canal y armar la trama dual.
- **Ahorro de batería:** dejar de enviar durante los silencios.
- **Driver de audio propio** (SysVAD) para tener un dispositivo "DS4 Wireless" sin VB-Cable. Requiere Visual Studio + WDK y el modo de prueba de Windows o una firma de driver.
- **Adaptador Bluetooth USB:** para comparar con el chip MediaTek integrado.
