# Paquete «Eres el piloto» — instrucciones para Claude

La persona puede ser principiante. Español simple, pasos cortos, un paso a la vez.

## Si dice «instala este paquete»

1. Mira en qué carpeta estás. Si el paquete no está descargado, clónalo en `Documentos/eres-el-piloto`. Sin `git`, baja y descomprime el zip del repositorio en ese lugar.
2. Corre `python3 instalar.py` (Windows: `python instalar.py`). Si no hay Python, pide permiso e instálalo (Windows: `winget install Python.Python.3.12` · Mac: `xcode-select --install`).
3. Si falta `ffmpeg` o `yt-dlp`, pide permiso, corre el comando que muestra el instalador y vuelve a correrlo. En Mac hace falta Homebrew (https://brew.sh). En Windows, si recién se instaló y no lo encuentra, hay que cerrar y abrir Claude Code. Si un programa pide la contraseña de la computadora, la escribe la persona.
4. Guíala para instalar la extensión oficial Claude in Chrome: https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn. La instala ella y entra con su misma cuenta de Claude. En la terminal se conecta con `claude --chrome`.
5. Termina con lo que quedó ✅ y lo que falta. Pídele que cierre y abra Claude Code y escriba «Soy el piloto».

## Si dice «actualiza el paquete»

`git pull` en esta carpeta (o bajar el zip otra vez) y correr de nuevo el instalador. Las versiones anteriores quedan en `~/.claude/zz_skills_anteriores/`.

## Reglas

- No pidas ni escribas contraseñas.
- No instales nada que no esté en esta lista.
- No abras Flow ni gastes créditos durante la instalación.
