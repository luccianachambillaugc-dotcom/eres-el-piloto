#!/usr/bin/env python3
"""Transcribe links de YouTube, archivos o carpetas a .txt con minutos.

Uso: python3 transcribir.py "<link|archivo|carpeta>" [...] [--salida CARPETA] [--idioma es] [--modelo small]
Prueba: python3 transcribir.py --autotest
"""
import argparse, html, re, shutil, subprocess, sys, tempfile
from pathlib import Path

EXT = {".mp4", ".mov", ".m4a", ".mp3", ".wav", ".mkv", ".webm"}
YTDLP = [shutil.which("yt-dlp") or "yt-dlp", "--no-playlist", "--quiet", "--no-warnings"]


def reloj(t):
    m, s = divmod(int(t), 60)
    return f"{m:02d}:{s:02d}"


def leer_vtt(texto):
    """VTT -> [(segundo, frase)]. Los subtítulos automáticos repiten la línea anterior: se quita."""
    salida, t, ultima = [], None, ""
    for linea in texto.splitlines():
        m = re.match(r"(?:(\d+):)?(\d+):(\d+)[.,]\d+ -->", linea)
        if m:
            t = int(m[1] or 0) * 3600 + int(m[2]) * 60 + int(m[3])
            continue
        frase = html.unescape(re.sub(r"<[^>]+>", "", linea)).strip()
        if t is None or not frase or frase == ultima:
            continue
        salida.append((t, frase))
        ultima = frase
    return salida


def nombre_limpio(n):
    return re.sub(r'[\\/:*?"<>|]+', "", n).strip()[:80] or "video"


def guardar(destino, titulo, fuente, frases):
    cuerpo = "\n".join(f"[{reloj(t)}] {f}" for t, f in frases)
    destino.write_text(f"{titulo}\nFuente: {fuente}\n{'=' * 50}\n\n{cuerpo}\n", encoding="utf-8")
    print(f"✅ {destino}", flush=True)


def whisper(ruta, a):
    from faster_whisper import WhisperModel
    print("Transcribiendo en tu computadora, puede tardar unos minutos…", flush=True)
    segs, _ = WhisperModel(a.modelo, device="cpu", compute_type="int8").transcribe(str(ruta), language=a.idioma, vad_filter=True)
    return [(s.start, s.text.strip()) for s in segs]


def de_link(url, a, salida):
    r = subprocess.run(YTDLP + ["--skip-download", "--ignore-no-formats-error", "--print", "%(id)s\t%(language)s\t%(title)s", "--", url],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise RuntimeError("no pude abrir el link. Usa «Mostrar transcripción» en YouTube y pega el texto.\n" + r.stderr[-300:])
    vid, idioma, titulo = r.stdout.strip().splitlines()[-1].split("\t", 2)
    destino = salida / f"{nombre_limpio(titulo)} [{nombre_limpio(vid)}].txt"
    if destino.exists():
        return print(f"Ya estaba: {destino}")
    idioma = a.idioma or (idioma if idioma != "NA" else None)
    # sin idioma conocido se piden los originales, para no traer una traducción automática
    pedir = f"{idioma},{idioma}-orig,{idioma.split('-')[0]},{idioma.split('-')[0]}-orig" if idioma else ".*-orig,es,en"
    with tempfile.TemporaryDirectory() as tmp:
        base = str(Path(tmp) / "v.%(ext)s")
        subprocess.run(YTDLP + ["--skip-download", "--ignore-no-formats-error", "--write-subs",
                                "--write-auto-subs", "--sub-langs", pedir, "--sub-format", "vtt", "-o", base, "--", url],
                       capture_output=True)
        for f in sorted(Path(tmp).glob("*.vtt"), key=lambda f: "-orig" not in f.name):
            frases = leer_vtt(f.read_text(encoding="utf-8"))
            if frases:
                return guardar(destino, titulo, f"{url} · subtítulos de la plataforma", frases)
        r = subprocess.run(YTDLP + ["-f", "ba/b", "-o", base, "--", url], capture_output=True, text=True, encoding="utf-8")
        audios = [f for f in Path(tmp).glob("v.*") if f.suffix != ".vtt"]
        if r.returncode or not audios:
            raise RuntimeError("no hay subtítulos y no pude bajar el audio.\n" + r.stderr[-300:])
        guardar(destino, titulo, f"{url} · transcrito en la computadora", whisper(audios[0], a))


def de_archivo(ruta, a, salida):
    destino = salida / f"{ruta.stem}.txt"
    if destino.exists():
        return print(f"Ya estaba: {destino}")
    guardar(destino, ruta.stem, ruta.name, whisper(ruta, a))


def autotest():
    v = ("WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nHola &amp; <c>chau</c>\n\n"
         "00:00:03.000 --> 00:00:05.000\nHola & chau\notra línea\n\n01:01:05.000 --> 01:01:06.000\nfin\n")
    assert leer_vtt(v) == [(1, "Hola & chau"), (3, "otra línea"), (3665, "fin")]
    assert leer_vtt("WEBVTT\nKind: captions\n") == []
    assert nombre_limpio('a/b:c?"') == "abc" and reloj(3665) == "61:05"
    print("✅ autotest")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")  # la consola de Windows no siempre usa UTF-8
    p = argparse.ArgumentParser()
    p.add_argument("entradas", nargs="*")
    p.add_argument("--salida", default="transcripciones")
    p.add_argument("--idioma")
    p.add_argument("--modelo", default="small")
    p.add_argument("--autotest", action="store_true")
    a = p.parse_args()
    if a.autotest:
        return autotest()
    if not a.entradas:
        p.error("falta el link, el archivo o la carpeta")
    salida = Path(a.salida).expanduser()
    salida.mkdir(parents=True, exist_ok=True)
    fallas = 0
    for e in a.entradas:
        try:
            if re.match(r"https?://", e):
                de_link(e, a, salida)
                continue
            ruta = Path(e).expanduser()
            lista = sorted(f for f in ruta.iterdir() if f.suffix.lower() in EXT and not f.name.startswith(".")) if ruta.is_dir() else [ruta]
            if not lista or not lista[0].exists():
                raise RuntimeError("no encontré videos ni audios ahí")
            for f in lista:
                de_archivo(f, a, salida)
        except FileNotFoundError as err:
            fallas += 1
            print(f"❌ {e}: falta un programa ({err.filename}). Vuelve a correr el instalador del paquete.", flush=True)
        except Exception as err:  # un video que falla no detiene a los demás
            fallas += 1
            print(f"❌ {e}: {err}", flush=True)
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
