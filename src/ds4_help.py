"""Ayuda: preguntas frecuentes con sus pasos (en español; se traducen con idiomas/ayuda.py)."""

FAQ = [
    ("El control no suena", [
        "Enciende el control con el botón PS y espera a que arriba diga «DS4 conectado por Bluetooth».",
        "Revisa que DS4 Wireless Audio esté abierto: su ícono aparece junto al reloj.",
        "En el ícono de volumen de Windows, elige «Audífonos Wireless DS4» como salida.",
        "Si el botón de arriba dice «Activar audio», púlsalo: el audio estaba silenciado.",
        "Sube el volumen en la pestaña Audio.",
        "Si sigue sin sonar, haz clic derecho en el ícono junto al reloj y elige «Reiniciar audio».",
    ]),
    ("Cómo conectar el DS4 por Bluetooth", [
        "Mantén apretados Share y PS hasta que la luz parpadee rápido.",
        "En Windows abre Configuración > Bluetooth y dispositivos > Agregar dispositivo > Bluetooth.",
        "Elige «Wireless Controller» y espera a que diga «Conectado».",
        "Abre DS4 Wireless Audio: el sonido pasa al control solo.",
    ]),
    ("El audio se corta o suena entrecortado", [
        "Acerca el control al PC y no tapes la antena del Bluetooth.",
        "En la pestaña Audio, en Calidad, elige «Sin cortes (recomendado)».",
        "Aleja o apaga otros aparatos Bluetooth o Wi-Fi de 2,4 GHz que estén cerca.",
        "Si usas un adaptador Bluetooth USB, conéctalo en un puerto de adelante o con un alargador.",
    ]),
    ("Cómo usar audífonos en el control", [
        "Enchufa los audífonos en el jack de abajo del control.",
        "Con «Automático (según los audífonos)» el sonido pasa a los audífonos solo.",
        "La luz del control cambia de color para mostrar la salida (se elige en la pestaña Audio).",
        "Si no cambia, en la pestaña Audio elige «Siempre los audífonos».",
    ]),
    ("Cómo probar el micrófono", [
        "Enchufa al control unos audífonos con micrófono.",
        "Ve a la pestaña Micrófono y pulsa «Probar micrófono».",
        "Habla: la barra de nivel debe moverse.",
        "Pulsa «Grabar», habla y luego «Reproducir» para escucharte.",
        "Si suena saturado, baja la ganancia del micrófono.",
    ]),
    ("Discord o los juegos no ven el micrófono", [
        "Ve a la pestaña Micrófono y elige «Audio y micrófono».",
        "En Discord (Ajustes → Voz y vídeo) o en el juego, elige «Micrófono DS4 Wireless» como dispositivo de entrada.",
        "Mientras el control esté conectado, los parlantes del PC quedan en silencio: su sonido va al control.",
        "Si no quieres que se silencien los parlantes del PC, elige «Audio y micrófono con Hi-Fi Cable» (necesita "
        "Hi-Fi Cable, gratis de vb-audio.com).",
        "Para silenciarte, usa «Silenciar micrófono» o el atajo del control (panel táctil + L1).",
    ]),
    ("Cómo silenciar rápido el audio o el micrófono", [
        "Usa los botones de arriba de esta ventana.",
        "O haz clic derecho en el ícono junto al reloj: «Silenciar audio» y «Silenciar micrófono».",
        "En el control: panel táctil + L1 silencia el micrófono y panel táctil + R1 el audio (de fábrica; puedes grabar otras combinaciones en la pestaña Control, en «Atajos del control»).",
        "Mientras algo está silenciado aparece un cartel en una esquina de la pantalla.",
    ]),
    ("Cómo subir o bajar el volumen", [
        "En el control: panel táctil + R2 sube y panel táctil + L2 baja (mantenlos apretados para seguir subiendo o bajando).",
        "O en la pestaña Audio, con la barra de Volumen del parlante o de los audífonos.",
        "Para cuidar tu audición, los audífonos no pasan del nivel recomendado sin confirmarlo en esta ventana; la confirmación dura 20 horas.",
        "Con «Mouse y teclas» activado los atajos de volumen no funcionan, porque L2, R2 y el panel táctil hacen clic.",
    ]),
    ("El cartel de silenciado no se ve en un juego", [
        "Windows no deja dibujar encima de los juegos en pantalla completa exclusiva.",
        "En las opciones de video del juego elige «Ventana sin bordes» o «Pantalla completa (ventana)».",
        "Puedes cambiar la esquina del cartel o desactivarlo en la pestaña General.",
    ]),
    ("Cómo usar el control como mouse", [
        "Ve a la pestaña Mouse y teclas y marca «Activado», o pulsa panel táctil + Options en el control.",
        "Elige un perfil: «Estándar» sirve para la mayoría; «Solo mouse» deja solo el puntero y los clics; «Videos y música» agrega reproducir/pausa y cambiar de pista.",
        "En «Estándar», el stick derecho mueve el puntero, el izquierdo hace de rueda, R2 es clic izquierdo y L2 clic derecho.",
        "Con el perfil «Personalizado» puedes elegir qué hace cada botón.",
        "Desactívalo antes de jugar, porque los juegos también reciben los botones.",
    ]),
    ("El control se apaga solo", [
        "Ve a la pestaña General, en «Apagado del control».",
        "Desmarca «Apagar el control si no se usa durante» o elige más minutos.",
        "Revisa la batería en la pestaña Control: con poca batería el control se apaga.",
    ]),
    ("Cómo activar el modo nocturno", [
        "Ve a la pestaña Accesibilidad y elige un Tema.",
        "«Oscuro» es el modo nocturno; «Cálido» es oscuro y con menos luz azul, para usar de noche.",
        "«Automático» usa el mismo modo que Windows (claro u oscuro).",
    ]),
    ("Cómo volver al sonido normal de Windows", [
        "Haz clic derecho en el ícono junto al reloj y elige «Salir».",
        "La app devuelve la salida de sonido que tenías antes y la luz del control a la normal.",
        "También puedes elegir otra salida en el ícono de volumen de Windows en cualquier momento.",
    ]),
    ("Cómo desinstalar", [
        "Abre Configuración de Windows > Aplicaciones > Aplicaciones instaladas.",
        "Busca «DS4 Wireless Audio» y elige «Desinstalar».",
        "Se borra todo lo que instaló, incluido VB-Cable si lo instaló esta app, y vuelve el nombre original del cable.",
    ]),
]


def texts():
    """Todos los textos de la ayuda (para la revisión de traducciones)."""
    out = ["Ayuda", "Preguntas frecuentes", "Elige una pregunta para ver los pasos."]
    for q, steps in FAQ:
        out.append(q)
        out += steps
    return out
