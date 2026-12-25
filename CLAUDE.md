# Paquete «Eres el piloto» — instrucciones para Claude

La persona puede ser principiante. Español simple, pasos cortos, un paso a la vez.

## Si dice «instala este paquete»

1. Mira en qué carpeta estás. Tiene que ser la computadora de la persona: si la sesión corre en la nube, pídele abrir una sesión **Local**. Si el paquete no está descargado, clónalo dentro del proyecto abierto, en `eres-el-piloto`. Sin `git`, baja y descomprime el zip del repositorio en ese lugar; no hace falta instalar Git.
2. Corre `python3 instalar.py` (Windows: `python instalar.py`). Si no hay Python, pide permiso e instálalo (Windows: `winget install Python.Python.3.12` · Mac: `xcode-select --install`).
3. Si falta `ffmpeg` o `yt-dlp`, pide permiso, corre el comando que muestra el instalador y vuelve a correrlo. En Mac hace falta Homebrew (https://brew.sh). En Windows, si recién se instaló y no lo encuentra, hay que cerrar y abrir la app de Claude. Si un programa pide la contraseña de la computadora, la escribe la persona.
4. Termina con lo que quedó ✅ y lo que falta, y di «Listo». Pídele que abra una sesión nueva en este mismo proyecto y escriba «Soy el piloto». Si no aparecen las skills, que cierre y abra la app.

La extensión de Chrome no hace falta para instalar: no la pidas aquí.

## Conectar Chrome (paso Investiga, solo la primera vez)

Sirve para buscar en YouTube y, más adelante, para trabajar en Google Flow. Extensión oficial Claude in Chrome: https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn. La instala ella y entra con su misma cuenta de Claude. Si usa Claude Code en la terminal, se conecta con `claude --chrome`. Si no se conecta, no la detengas: se investiga con la búsqueda web y en Flow se copia y pega.

## Si dice «actualiza el paquete»

`git pull` en esta carpeta (o bajar el zip otra vez) y correr de nuevo el instalador. Las versiones anteriores quedan en `~/.claude/zz_skills_anteriores/`.

## Al trabajar

Los videos de la persona van en su proyecto, nunca dentro de la carpeta `eres-el-piloto`.

## Reglas

- No pidas ni escribas contraseñas.
- No instales nada que no esté en esta lista.
- No abras Flow ni gastes créditos durante la instalación.
