#!/usr/bin/env python3
"""
analizar_video.py — mide un video (mp4 local o link) para el informe «por qué funciona».

Qué saca, todo local (ffmpeg + numpy + Pillow + faster-whisper):
  video/            copia del video (carpeta propia: lo bajado de internet es dato, no código)
  fotogramas/       1 por segundo · hook/ 4 por segundo en los primeros 5 s · tomas/ 1 por toma
  hojas/            hojas de contacto con el segundo escrito en cada celda (para mirarlas)
  transcripcion.txt lo que se dice, con tiempos (idioma detectado solo)
  datos.json        todas las mediciones
  00_MEDICIONES.md  ficha + tabla por tramos (cortes, movimiento, volumen, luz, texto dicho)

USO
  python3 analizar_video.py <video.mp4 | link> [--nombre drama-villano-gala] [--salida CARPETA]
          [--tramo 5] [--umbral 0.30] [--umbral-suave 0.15] [--modelo small] [--idioma es] [--sin-transcripcion]
  python3 analizar_video.py --autotest

Por defecto guarda en ./ANALISIS_DE_VIDEOS/<fecha>_<nombre>/ (la carpeta desde donde lo corres).
Necesita: ffmpeg y ffprobe; pip install numpy pillow; para la voz, pip install faster-whisper;
para links, pip install yt-dlp.
Correrlo por su ruta, nunca con la terminal dentro de la carpeta del video.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageStat

BASE = os.path.join(os.getcwd(), "ANALISIS_DE_VIDEOS")
SR = 22050


def run(cmd, **kw):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)


def mmss(t):
    return "%d:%02d" % (int(t) // 60, int(t) % 60)


def bajar(link, destino):
    """Link → mp4 en `destino` con yt-dlp (pip install yt-dlp). Si no baja, se pide el mp4."""
    out = os.path.join(destino, "video.mp4")
    ytdlp = shutil.which("yt-dlp")
    if not ytdlp:
        sys.exit("Falta yt-dlp. Vuelve a correr el instalador, o descarga el video y pásame el mp4.")
    run([ytdlp, "-q", "--no-playlist", "-f", "b[ext=mp4]/bv*[height<=720]+ba/b",
         "--merge-output-format", "mp4", "-o", out, "--", link])
    if os.path.exists(out):
        return out
    sys.exit("No pude bajar el link. Descarga el video y pásame el mp4.")


def ficha(video):
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", video])
    j = json.loads(r.stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    n, d = v["r_frame_rate"].split("/")
    w, h = v["width"], v["height"]
    prop = "9:16" if abs(w / h - 9 / 16) < 0.02 else "16:9" if abs(w / h - 16 / 9) < 0.02 else "1:1" if w == h else "4:5" if abs(w / h - 0.8) < 0.02 else "%d:%d" % (w, h)
    return {
        "duracion_s": round(float(j["format"]["duration"]), 2),
        "ancho": w, "alto": h, "proporcion": prop,
        "fps": round(float(n) / float(d), 2) if float(d) else None,
        "video_codec": v["codec_name"], "audio_codec": a["codec_name"] if a else None,
        "peso_mb": round(int(j["format"]["size"]) / 1e6, 1),
    }


def puntajes_de_escena(video):
    """Cambio entre cuadros consecutivos (0–1) de TODOS los cuadros: sirve para cortes y para movimiento."""
    r = run(["ffmpeg", "-hide_banner", "-i", video, "-an", "-vf", "scale=320:-2,select='gte(scene,0)',metadata=print:file=-", "-f", "null", "-"])
    t, s = [], []
    for linea in r.stdout.decode("utf-8", "ignore").splitlines():
        m = re.search(r"pts_time:([\d.]+)", linea)
        if m:
            t.append(float(m.group(1)))
        m = re.search(r"scene_score=([\d.]+)", linea)
        if m:
            s.append(float(m.group(1)))
    n = min(len(t), len(s))
    return np.array(t[:n]), np.array(s[:n])


def cortes_desde(t, s, umbral, hueco=0.25):
    cortes = []
    for ti, si in zip(t, s):
        if si >= umbral and ti > 0.1 and (not cortes or ti - cortes[-1] >= hueco):
            cortes.append(round(float(ti), 2))
    return cortes


def cambios_suaves(video, umbral=0.15, hueco=1.0, F=6, k=3):
    """Cambios de plano sin corte seco (paneo rápido, fundido, morph): compara cuadros separados 0,5 s.
    Devuelve (segundos de cada cambio, diferencia por muestra a F por segundo)."""
    W, H = 36, 64
    r = run(["ffmpeg", "-hide_banner", "-i", video, "-an", "-vf", "fps=%d,scale=%d:%d" % (F, W, H), "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
    x = np.frombuffer(r.stdout, np.uint8)
    x = x[:len(x) // (W * H * 3) * W * H * 3].reshape(-1, H, W, 3).astype(np.float32) / 255
    if len(x) <= k + 2:
        return [], np.zeros(1), F
    d = np.abs(x[k:] - x[:-k]).mean(axis=(1, 2, 3))
    picos = []
    for i in range(1, len(d) - 1):
        if d[i] >= umbral and d[i] >= d[i - 1] and d[i] >= d[i + 1] and (not picos or (i - picos[-1]) / F >= hueco):
            picos.append(i)
    return [round((i + k / 2) / F, 2) for i in picos], d, F


def audio(video):
    r = run(["ffmpeg", "-hide_banner", "-i", video, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"])
    x = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    if len(x) < SR:
        return None
    seg = len(x) // SR
    db, brillo = [], []
    frec = np.fft.rfftfreq(SR, 1 / SR)
    for i in range(seg):
        c = x[i * SR:(i + 1) * SR]
        db.append(round(float(20 * np.log10(np.sqrt(np.mean(c ** 2)) + 1e-9)), 1))
        mag = np.abs(np.fft.rfft(c * np.hanning(len(c))))
        brillo.append(int(np.sum(frec * mag) / (np.sum(mag) + 1e-9)))  # centroide: alto = metales, agudos
    # golpes: flujo espectral con saltos de 512 muestras
    N, H = 1024, 512
    cuadros = np.lib.stride_tricks.sliding_window_view(x, N)[::H] * np.hanning(N)
    mag = np.abs(np.fft.rfft(cuadros, axis=1))
    flujo = np.maximum(mag[1:] - mag[:-1], 0).sum(axis=1)
    flujo = flujo - flujo.mean()
    ac = np.correlate(flujo, flujo, "full")[len(flujo) - 1:] if len(flujo) < 20000 else np.fft.irfft(np.abs(np.fft.rfft(flujo, 2 * len(flujo))) ** 2)[:len(flujo)]
    fps = SR / H
    lo, hi = int(fps * 60 / 200), int(fps * 60 / 60)  # 200 → 60 BPM
    tempo = round(60 * fps / (lo + int(np.argmax(ac[lo:hi]))), 0)
    # picos: segundos que suben ≥ 5 dB sobre la media de los 3 anteriores
    picos = [i for i in range(3, seg) if db[i] - np.mean(db[i - 3:i]) >= 5]
    d10 = [20 * np.log10(np.sqrt(np.mean(x[i:i + SR // 10] ** 2)) + 1e-9) for i in range(0, len(x) - SR // 10, SR // 10)]
    return {"pct_tiempo_en_silencio": round(100 * float(np.mean(np.array(d10) < -25)), 0), "db_por_segundo": db, "brillo_hz_por_segundo": brillo, "tempo_bpm_aprox": tempo, "segundos_pico": picos}


def fuente(px):
    for f in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, px)
    return ImageFont.load_default()


def hoja(items, destino, cols=10, ancho=180, por_hoja=60):
    """items = [(etiqueta, ruta)] → una o varias hojas JPG con la etiqueta arriba de cada celda."""
    rutas, f = [], fuente(15)
    for k in range(0, len(items), por_hoja):
        lote = items[k:k + por_hoja]
        im0 = Image.open(lote[0][1])
        alto = int(ancho * im0.height / im0.width)
        filas = -(-len(lote) // cols)
        lienzo = Image.new("RGB", (cols * ancho, filas * (alto + 20)), "white")
        d = ImageDraw.Draw(lienzo)
        for i, (et, ruta) in enumerate(lote):
            x, y = (i % cols) * ancho, (i // cols) * (alto + 20)
            d.text((x + 4, y + 2), et, fill="black", font=f)
            lienzo.paste(Image.open(ruta).convert("RGB").resize((ancho, alto)), (x, y + 20))
        nombre = destino if len(items) <= por_hoja else destino.replace(".jpg", "_%d.jpg" % (k // por_hoja + 1))
        lienzo.save(nombre, quality=85)
        rutas.append(nombre)
    return rutas


def fotogramas(video, sal, dur, cortes):
    for d in ("fotogramas", "hook", "tomas", "hojas"):
        os.makedirs(os.path.join(sal, d), exist_ok=True)
    run(["ffmpeg", "-y", "-hide_banner", "-i", video, "-vf", "fps=1,scale=360:-2", "-q:v", "4", os.path.join(sal, "fotogramas", "s_%04d.jpg")])
    run(["ffmpeg", "-y", "-hide_banner", "-t", "5", "-i", video, "-vf", "fps=4,scale=360:-2", "-q:v", "4", os.path.join(sal, "hook", "h_%03d.jpg")])
    seg = sorted(os.listdir(os.path.join(sal, "fotogramas")))
    # ffmpeg fps=1 saca el cuadro n en ≈ n-0.5 s; se etiqueta con el segundo que cubre
    uno = [(mmss(i), os.path.join(sal, "fotogramas", n)) for i, n in enumerate(seg)]
    hk = sorted(os.listdir(os.path.join(sal, "hook")))
    gancho = [("%.2fs" % (i / 4), os.path.join(sal, "hook", n)) for i, n in enumerate(hk)]
    inicios = [0.0] + cortes
    tomas = []
    for i, t in enumerate(inicios):
        fin = inicios[i + 1] if i + 1 < len(inicios) else dur
        ruta = os.path.join(sal, "tomas", "toma_%03d_%07.2fs.jpg" % (i + 1, t))
        run(["ffmpeg", "-y", "-hide_banner", "-ss", "%.2f" % (t + min(0.4, (fin - t) / 2)), "-i", video, "-frames:v", "1", "-vf", "scale=360:-2", "-q:v", "4", ruta])
        if os.path.exists(ruta):
            tomas.append(("T%d %s" % (i + 1, mmss(t)), ruta))
    hojas = hoja(gancho, os.path.join(sal, "hojas", "hoja_hook_4fps.jpg")) \
        + hoja(uno, os.path.join(sal, "hojas", "hoja_1_por_segundo.jpg")) \
        + hoja(tomas, os.path.join(sal, "hojas", "hoja_tomas.jpg"))
    luz, color = [], []
    for _, ruta in uno:
        st = ImageStat.Stat(Image.open(ruta).convert("HSV"))
        color.append(int(st.mean[1] / 2.55))
        luz.append(int(st.mean[2] / 2.55))
    return hojas, luz, color


def transcribir(video, sal, modelo, idioma):
    from faster_whisper import WhisperModel
    m = WhisperModel(modelo, device="cpu", compute_type="int8")
    segs, info = m.transcribe(video, language=idioma, vad_filter=True)
    filas = [{"ini": round(s.start, 2), "fin": round(s.end, 2), "texto": s.text.strip()} for s in segs]
    with open(os.path.join(sal, "transcripcion.txt"), "w", encoding="utf-8") as f:
        f.write("Idioma detectado: %s (%.0f %%)\n\n" % (info.language, info.language_probability * 100))
        f.writelines("[%s] %s\n" % (mmss(x["ini"]), x["texto"]) for x in filas)
    return {"idioma": info.language, "segmentos": filas, "palabras": sum(len(x["texto"].split()) for x in filas)}


def media(v, a, b):
    c = v[a:b]
    return float(np.mean(c)) if len(c) else float("nan")


def analizar(entrada, nombre=None, salida=None, tramo=5, umbral=0.30, modelo="small", idioma=None, sin_tr=False, umbral_suave=0.15):
    es_link = entrada.startswith("http")
    nombre = nombre or ("video" if es_link else re.sub(r"[^a-zA-Z0-9]+", "-", os.path.splitext(os.path.basename(entrada))[0]).strip("-").lower())
    sal = salida or os.path.join(BASE, "%s_%s" % (datetime.date.today().isoformat(), nombre))
    os.makedirs(os.path.join(sal, "video"), exist_ok=True)
    if es_link:
        video = bajar(entrada, os.path.join(sal, "video"))
    else:
        video = os.path.join(sal, "video", os.path.basename(entrada))
        if os.path.abspath(entrada) != os.path.abspath(video):
            shutil.copy2(entrada, video)

    fi = ficha(video)
    dur = fi["duracion_s"]
    t, s = puntajes_de_escena(video)
    secos = cortes_desde(t, s, umbral)
    suaves, dif, F = cambios_suaves(video, umbral_suave)
    # un cambio suave a menos de 0,7 s de un corte seco es el mismo cambio
    cortes = sorted(secos + [c for c in suaves if all(abs(c - h) > 0.7 for h in secos)])
    inicios = [0.0] + cortes
    largos = [round((inicios[i + 1] if i + 1 < len(inicios) else dur) - inicios[i], 2) for i in range(len(inicios))]
    au = audio(video)
    hojas, luz, color = fotogramas(video, sal, dur, cortes)
    # sin pista de audio no hay nada que transcribir (faster-whisper revienta)
    tr = None if sin_tr or not fi["audio_codec"] else transcribir(video, sal, modelo, idioma)

    # movimiento dentro de las tomas: % de la imagen que cambia en 0,5 s, sin contar ±0,7 s alrededor de cada cambio
    td = (np.arange(len(dif)) + 1.5) / F
    dentro = np.array([all(abs(x - c) > 0.7 for c in cortes) for x in td])
    mov_seg = [round(100 * media(dif[(td >= i) & (td < i + 1) & dentro], 0, None), 1) for i in range(int(dur) + 1)]
    en_mov = round(100 * float(np.mean(dif[dentro] >= 0.05)), 0) if dentro.any() else 0

    filas = []
    for a in range(0, int(np.ceil(dur)), tramo):
        b = min(a + tramo, dur)
        nc = sum(1 for c in cortes if a <= c < b)
        dicho = " ".join(x["texto"] for x in tr["segmentos"] if a <= x["ini"] < b) if tr else ""
        filas.append({
            "tramo": "%s–%s" % (mmss(a), mmss(b)), "ini": a, "fin": round(b, 2),
            "cortes": nc, "cambios_por_min": round(nc * 60 / (b - a), 0) if b > a else 0,
            "movimiento": round(media(np.nan_to_num(np.array(mov_seg)), a, int(np.ceil(b))), 1),
            "volumen_db": round(media(au["db_por_segundo"], a, int(b)), 1) if au else None,
            "brillo_sonido_hz": int(np.nan_to_num(media(au["brillo_hz_por_segundo"], a, int(b)))) if au else None,
            "luz": int(np.nan_to_num(media(luz, a, int(np.ceil(b))))), "saturacion": int(np.nan_to_num(media(color, a, int(np.ceil(b))))),  # tramo final de <1 s puede quedar sin muestras
            "dicho": dicho,
        })

    datos = {
        "entrada": entrada, "video": video, "ficha": fi, "umbral_corte": umbral,
        "umbral_cambio_suave": umbral_suave, "cortes_secos_s": secos,
        "cortes_s": cortes, "tomas": len(largos), "pct_tiempo_con_movimiento": en_mov, "duracion_tomas_s": largos,
        "cambios_por_minuto": round(len(cortes) * 60 / dur, 1),
        "toma_media_s": round(float(np.mean(largos)), 2), "toma_mediana_s": round(float(np.median(largos)), 2),
        "toma_mas_larga_s": max(largos), "tomas_primeros_3s": 1 + sum(1 for c in cortes if c < 3),
        "primer_corte_s": cortes[0] if cortes else None,
        "movimiento_por_segundo": mov_seg, "luz_por_segundo": luz, "saturacion_por_segundo": color,
        "audio": au, "transcripcion": tr, "tramos": filas, "hojas": hojas,
    }
    if tr:
        datos["palabras_por_minuto"] = round(tr["palabras"] * 60 / dur, 0)
    json.dump(datos, open(os.path.join(sal, "datos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    L = ["# Mediciones · %s" % nombre, "",
         "Video: `%s`" % video, "",
         "## Ficha medida", "", "| Dato | Valor |", "|---|---|",
         "| Duración | %s (%.1f s) |" % (mmss(dur), dur),
         "| Formato | %s · %d×%d · %s fps · %s MB |" % (fi["proporcion"], fi["ancho"], fi["alto"], fi["fps"], fi["peso_mb"]),
         "| Tomas | %d (%d cortes secos + %d cambios por paneo, fundido o morph) |" % (len(largos), len(secos), len(cortes) - len(secos)),
         "| Cambios de plano por minuto | %s |" % datos["cambios_por_minuto"],
         "| Tiempo con la imagen en movimiento dentro de la toma | %d %% |" % en_mov,
         "| Toma media · mediana · más larga | %s s · %s s · %s s |" % (datos["toma_media_s"], datos["toma_mediana_s"], datos["toma_mas_larga_s"]),
         "| Tomas en los primeros 3 s · primer corte | %d · %s s |" % (datos["tomas_primeros_3s"], datos["primer_corte_s"])]
    if au:
        L += ["| Tempo aproximado | %d BPM (puede ser el doble o la mitad) |" % au["tempo_bpm_aprox"],
              "| Tiempo en silencio (bajo −25 dB) | %d %% |" % au["pct_tiempo_en_silencio"],
              "| Segundos más fuertes | %s |" % ", ".join("%s (%.1f dB)" % (mmss(i), au["db_por_segundo"][i]) for i in sorted(np.argsort(au["db_por_segundo"])[-5:])),
              "| Subidas fuertes de sonido (≥ 5 dB) | %s |" % (", ".join(mmss(p) for p in au["segundos_pico"]) or "ninguna")]
    if tr:
        L += ["| Voz | idioma `%s` · %d palabras · %d palabras/min |" % (tr["idioma"], tr["palabras"], datos["palabras_por_minuto"])]
    L += ["", "## Por tramos de %d s" % tramo, "",
          "Movimiento = % de la imagen que cambia en medio segundo dentro de la toma (cámara + personajes; sin contar el cambio de plano): 0–3 casi quieto, 4–8 movimiento suave, 9 o más cámara muy activa. Luz y saturación de 0 a 100. Brillo del sonido = Hz del centroide (más alto = metales y agudos).", "",
          "| Tramo | Cortes | Cambios/min | Movimiento | Volumen dB | Brillo sonido Hz | Luz | Saturación | Lo que se dice |", "|---|---|---|---|---|---|---|---|---|"]
    for f in filas:
        L.append("| %s | %d | %d | %s | %s | %s | %d | %d | %s |" % (f["tramo"], f["cortes"], f["cambios_por_min"], f["movimiento"], f["volumen_db"], f["brillo_sonido_hz"], f["luz"], f["saturacion"], f["dicho"].replace("|", "/")))
    L += ["", "## Cortes (segundo de cada uno)", "", ", ".join("%.2f" % c for c in cortes) or "sin cortes", "",
          "## Hojas de contacto (mirarlas todas antes de escribir el informe)", ""] + ["- `%s`" % h for h in hojas]
    open(os.path.join(sal, "00_MEDICIONES.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("LISTO →", sal)
    print("Tomas %d · %s cambios/min · hojas: %d" % (len(largos), datos["cambios_por_minuto"], len(hojas)))
    return datos


def autotest():
    """Video sintético de 3 colores × 2 s → deben salir 2 cortes (≈2 s y ≈4 s) y 3 tomas."""
    tmp = tempfile.mkdtemp()
    v = os.path.join(tmp, "prueba.mp4")
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=red:s=180x320:d=2:r=30", "-f", "lavfi", "-i", "color=blue:s=180x320:d=2:r=30",
         "-f", "lavfi", "-i", "color=green:s=180x320:d=2:r=30", "-f", "lavfi", "-i", "sine=f=440:d=6",
         "-filter_complex", "[0][1][2]concat=n=3:v=1:a=0[v]", "-map", "[v]", "-map", "3:a", "-pix_fmt", "yuv420p", v])
    d = analizar(v, nombre="autotest", salida=os.path.join(tmp, "out"), sin_tr=True)
    assert d["tomas"] == 3, d["cortes_s"]
    assert abs(d["cortes_s"][0] - 2) < 0.2 and abs(d["cortes_s"][1] - 4) < 0.2, d["cortes_s"]
    assert len(d["luz_por_segundo"]) == 6 and d["audio"] and os.path.exists(d["hojas"][0])
    shutil.rmtree(tmp)
    print("AUTOTEST OK")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # la consola de Windows no siempre usa UTF-8
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("entrada", nargs="?")
    p.add_argument("--nombre")
    p.add_argument("--salida")
    p.add_argument("--tramo", type=int, default=5)
    p.add_argument("--umbral", type=float, default=0.30, help="corte seco (0–1)")
    p.add_argument("--umbral-suave", type=float, default=0.15, help="cambio por paneo o fundido (0–1); bajar a 0.12 si se escapan cambios")
    p.add_argument("--modelo", default="small")
    p.add_argument("--idioma", default=None)
    p.add_argument("--sin-transcripcion", action="store_true")
    p.add_argument("--autotest", action="store_true")
    a = p.parse_args()
    if a.autotest:
        autotest()
    elif not a.entrada:
        p.error("falta el video o el link")
    else:
        analizar(a.entrada, a.nombre, a.salida, a.tramo, a.umbral, a.modelo, a.idioma, a.sin_transcripcion, a.umbral_suave)
