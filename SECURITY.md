# Seguridad

*English below.*

## Versiones con soporte

Solo la **última versión** publicada en [Releases](../../releases) recibe arreglos de seguridad. Si usas una anterior, actualiza antes de reportar.

## Cómo reportar un problema de seguridad

**No lo publiques en un issue**: mientras no esté arreglado, cualquiera podría aprovecharlo.

Repórtalo en privado, de una de estas formas:

1. **En GitHub**: pestaña **Security** → **Report a vulnerability**. Es la forma preferida.
2. **Por correo**: marcosjoestardev@gmail.com, con el asunto «Seguridad: DS4 Wireless Audio».

Incluye, si puedes:

- La versión de DS4 Wireless Audio y de Windows.
- Qué pasa y cómo repetirlo, paso a paso.
- Qué podría hacer alguien con el problema (por ejemplo, ejecutar código o leer archivos).

Es un proyecto personal y gratuito, hecho por una sola persona en su tiempo libre: intentaré responder en unos días, pero no hay un plazo garantizado. Te avisaré cuando esté arreglado y, si quieres, te nombraré en las notas de la versión.

## Qué cuenta como problema de seguridad

Por ejemplo:

- El instalador ejecuta un archivo que no es el original (VB-Cable o ViGEmBus sin la firma de su autor).
- Un archivo `.sds4` hace que el programa ejecute algo o escriba fuera de su configuración.
- Otro programa o equipo de la red puede controlar la app o el DS4 a través de ella.
- Datos personales que la app guarda o muestra sin necesidad.

Los errores de audio, cortes de sonido o controles no originales que no funcionan **no** son de seguridad: repórtalos como un issue normal.

## Qué hace la app (para revisar)

- No se conecta a internet por su cuenta (solo abre en tu navegador los enlaces que tú pulsas: donar con PayPal o escribir un correo). El instalador descarga VB-Cable de vb-audio.com si falta, y lo ejecuta únicamente si tiene la firma digital de VB-Audio.
- Sus partes se comunican solo dentro del mismo PC (`127.0.0.1`).
- Funciona sin permisos de administrador; solo los pide para instalar VB-Cable o ViGEmBus.
- No tiene telemetría ni cuentas. La configuración queda en `%LOCALAPPDATA%\DS4Audio`.

---

# Security (English)

## Supported versions

Only the **latest release** in [Releases](../../releases) gets security fixes. If you use an older one, please update before reporting.

## How to report a security issue

**Please do not open a public issue**: until it is fixed, anyone could exploit it.

Report it privately, in one of these ways:

1. **On GitHub**: **Security** tab → **Report a vulnerability**. This is the preferred way.
2. **By email**: marcosjoestardev@gmail.com, with the subject "Security: DS4 Wireless Audio".

If you can, include:

- The DS4 Wireless Audio and Windows versions.
- What happens and how to reproduce it, step by step.
- What someone could do with it (for example, run code or read files).

This is a free personal project made by one person in their spare time: I will try to answer within a few days, but there is no guaranteed deadline. I will let you know when it is fixed and, if you want, credit you in the release notes.

## What counts as a security issue

For example:

- The installer runs a file that is not the original one (VB-Cable or ViGEmBus without their author's signature).
- A `.sds4` file makes the program run something or write outside its settings.
- Another program or device on the network can control the app, or the DS4 through it.
- Personal data that the app stores or shows without need.

Audio bugs, sound cuts or non-original controllers that do not work are **not** security issues: report them as a regular issue.

## What the app does (for reviewers)

- It does not connect to the internet on its own (it only opens in your browser the links you click: PayPal donation or email). The installer downloads VB-Cable from vb-audio.com when missing, and runs it only if it carries VB-Audio's digital signature.
- Its parts talk to each other only inside the same PC (`127.0.0.1`).
- It runs without administrator rights; it asks for them only to install VB-Cable or ViGEmBus.
- No telemetry and no accounts. Settings stay in `%LOCALAPPDATA%\DS4Audio`.
