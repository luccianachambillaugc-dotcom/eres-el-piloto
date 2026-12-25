#!/usr/bin/env python3
"""Instala el paquete «Eres el piloto» en Claude Code.

Mac: python3 instalar.py   ·   Windows: python instalar.py
Copia las skills a ~/.claude/skills (guarda aparte las versiones anteriores), instala lo que usan
los scripts y revisa ffmpeg, yt-dlp y Chrome. No pide ni guarda contraseñas.
"""
import argparse, importlib.util, os, shutil, subprocess, sys, time
from pathlib import Path

if sys.version_info < (3, 9):
    sys.exit("Necesitas Python 3.9 o más nuevo.")
for s in (sys.stdout, sys.stderr):
    s.reconfigure(encoding="utf-8", line_buffering=True)  # la consola de Windows no siempre usa UTF-8
AQUI = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument("--skills", type=Path, default=Path.home() / ".claude" / "skills", help="otra carpeta, para pruebas")
p.add_argument("--solo-copiar", action="store_true", help="no instala programas")
a = p.parse_args()
falta = []

print("1) Skills")
a.skills.mkdir(parents=True, exist_ok=True)
for origen in sorted((AQUI / "skills").iterdir()):
    if not (origen / "SKILL.md").exists():
        continue
    destino = a.skills / origen.name
    if destino.exists():
        viejo = a.skills.parent / "zz_skills_anteriores" / f"{origen.name}_{time.strftime('%Y%m%d_%H%M%S')}"
        viejo.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(destino), str(viejo))
        print(f"   ↪ la anterior quedó en {viejo}")
    shutil.copytree(origen, destino, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    print(f"   ✅ {origen.name}")

print("2) Herramientas de Python")
MODULOS = {"numpy": "numpy", "PIL": "pillow", "faster_whisper": "faster-whisper"}


def faltan():
    importlib.invalidate_caches()
    return [paq for mod, paq in MODULOS.items() if importlib.util.find_spec(mod) is None]


pendientes = faltan()
if pendientes and not a.solo_copiar:
    print("   Instalando, puede tardar unos minutos…")
    base = [sys.executable, "-m", "pip", "install", "--quiet"]
    # el último intento es para el Python de Homebrew, que bloquea --user por defecto
    for extra in (["--user"], [], ["--user", "--break-system-packages"]):
        r = subprocess.run(base + extra + pendientes, capture_output=True, text=True)
        if r.returncode == 0:
            break
    else:
        print("   " + r.stderr[-400:])
    # si el paquete entró en una carpeta nueva, este proceso todavía no la ve: se pregunta a otro
    r = subprocess.run([sys.executable, "-c", "import " + ",".join(MODULOS)], capture_output=True, text=True)
    pendientes = [] if r.returncode == 0 else pendientes
if pendientes:
    falta.append("Python: " + ", ".join(pendientes))
print("   ✅ listas" if not pendientes else "   ❌ faltan: " + ", ".join(pendientes))

print("3) Programas")
win = os.name == "nt"
# yt-dlp va como programa: el Python 3.9 de la Mac instala una versión vieja que YouTube rechaza
for prog, id_win in (("ffmpeg", "Gyan.FFmpeg"), ("yt-dlp", "yt-dlp.yt-dlp")):
    if shutil.which(prog):
        print(f"   ✅ {prog}")
    else:
        falta.append(f"{prog}: " + (f"winget install {id_win}" if win else f"brew install {prog}"))
        print("   ❌ " + falta[-1])
if win:
    raices = [os.environ.get(v) for v in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    chrome = any(r and (Path(r) / "Google/Chrome/Application/chrome.exe").exists() for r in raices)
else:
    chrome = any((r / "Google Chrome.app").exists() for r in (Path("/Applications"), Path.home() / "Applications"))
print("   ✅ Chrome" if chrome else "   ⚠️  no encontré Chrome: https://www.google.com/chrome/")

print("\n🛫 Listo. Abre una sesión nueva en tu proyecto y escribe: Soy el piloto" if not falta
      else "\n🔧 Falta esto (después vuelve a correr el instalador):\n   - " + "\n   - ".join(falta))
sys.exit(1 if falta else 0)
