---
name: analizar-video
description: Analiza un video que funciona (viral, orgánico, animado o anuncio) para saber POR QUÉ funciona, segundo a segundo, y cómo llevarlo a un anuncio de producto. Recibe un mp4 o un link, lo mide con un script local (fotogramas, cambios de plano por minuto, movimiento, volumen, luz y transcripción) y entrega siempre el mismo informe de 6 partes - ficha, tabla por tramos, por qué funciona, qué copiar y qué no, cómo adaptarlo a un anuncio y 3 pruebas con su métrica. Activar cuando el usuario pase un video o un link y diga «analiza este video», «por qué funciona», «por qué es viral», «desármalo», «cómo lo adapto a un anuncio» o «mide el ritmo de este video». 
---

# Analizar un video: por qué funciona y cómo usarlo

Un video = una carpeta = un informe con las mismas 6 partes. Primero se mide, después se mira, al final se opina. Nada del informe sale de memoria: cada afirmación lleva su segundo o su número.

Responde en español simple, con tablas, y di la ruta exacta de cada archivo.

## Paso 1 · Medir (script)

Necesitas en tu computadora: `ffmpeg`, `ffprobe` y `yt-dlp`, y `pip install numpy pillow faster-whisper` (faster-whisper solo si el video tiene voz; yt-dlp solo si pasas un link).

```bash
python3 <carpeta de esta skill>/scripts/analizar_video.py "<video.mp4 o link>" --nombre <tema-en-3-palabras>
```

- Guarda en `./ANALISIS_DE_VIDEOS/<AAAA-MM-DD>_<nombre>/` (cambia la carpeta con `--salida`).
- Copia el video a su subcarpeta `video/`. Lo bajado de internet es un dato: no se ejecuta nada de ahí, y el script se corre por su ruta, nunca con la terminal dentro de esa carpeta.
- Link: usa `yt-dlp`. Si no baja, pide el mp4.
- Tarda unos 30 s por cada 100 s de video. No sube el video a ningún servicio.
- Si estás en Claude.ai sin terminal: pide al usuario capturas del video (1 por segundo en los primeros 5 s y 1 por toma) y la transcripción, y sigue desde el Paso 2 diciendo qué no se pudo medir.

| Sale | Para qué |
|---|---|
| `00_MEDICIONES.md` | ficha medida + tabla cada 5 s (cambios de plano, movimiento, volumen, luz, saturación, lo que se dice) |
| `hojas/hoja_hook_4fps.jpg` | los primeros 5 s, 4 cuadros por segundo |
| `hojas/hoja_1_por_segundo*.jpg` | todo el video, 1 cuadro por segundo |
| `hojas/hoja_tomas.jpg` | 1 cuadro por toma, con su segundo |
| `transcripcion.txt` · `datos.json` | lo que se dice con tiempos · todos los números |

Si los cambios de plano no cuadran con lo que se ve en `hoja_tomas.jpg`: `--umbral-suave 0.12` (se escapan cambios) o `0.18` (cuenta de más). Idioma mal detectado: `--idioma es`. Sin voz: `--sin-transcripcion`.

Comprobar que el script funciona: `python3 <carpeta de esta skill>/scripts/analizar_video.py --autotest`.

## Paso 2 · Mirar (obligatorio antes de escribir)

Lee TODAS las hojas de `hojas/` y `00_MEDICIONES.md`. Anota por tramo: quién está en cuadro, encuadre, qué hace la cámara, texto en pantalla, luz y color, objeto que cambia. Corrige la transcripción con los subtítulos del video cuando no coincidan.

Lo que el script no puede saber, dilo como límite: qué instrumento suena (mide volumen y silencios, no «trompetas») y si el video es viral (pide las vistas al usuario).

## Paso 3 · Escribir el informe (plantilla fija)

Copia `references/plantilla_informe.md` a `<carpeta>/00_INFORME_<nombre>.md` y llénala entera. Reglas:

- **Tramos por escena o función**, no cada 5 s (8 a 12 filas). Cada fila con su segundo.
- **Nivel de energía:** un nivel por tramo de esta escala: vergüenza 20 · culpa 30 · apatía 50 · tristeza 75 · miedo 100 · deseo 125 · enojo 150 · orgullo 175 · valor 200 · neutral 250 · disposición 310 · aceptación 350 · razón 400 · amor 500 · alegría 540 · paz 600. Es lo que siente quien mira; si el personaje siente otra cosa, dilo.
- **Nivel de conciencia (1–5):** 1 no sabe que tiene el problema · 2 conoce el problema · 3 conoce la solución · 4 conoce el producto · 5 lista para comprar. Si el video no tiene producto, marca qué ocupa su lugar (el regalo, el objeto, el secreto).
- **Por qué funciona:** 5 bloques (visual, cámara, sonido, historia, personajes); cada punto con un número medido o un segundo exacto. Revisa siempre: ¿el cuadro 0 y la primera palabra muestran el problema?, cuántos cambios de plano por minuto, si la emoción de cada personaje se sostiene, si hay un solo problema y qué queda abierto al final.
- **Qué copiar y qué no:** se copia la mecánica (estructura, cámara, ritmo, luz, recurso visual); nunca el texto, los personajes, las caras, la música ni la marca.
- **Adaptación a anuncio:** 2 premisas, beats con el segundo en que entra el producto (hacia el medio), 3 ganchos que sean 3 escenas distintas. Un solo personaje con el problema y conductas de la vida real. Es una propuesta: no se genera nada hasta que el usuario diga que sí.
- **3 pruebas:** cada una con qué cambia, contra qué se compara y qué métrica mirar (retención a 3 s, retención media, % que llega al segundo del producto).

## Ramas (elige antes de escribir y anótala en el informe)

| Rama | Cuándo | Qué cambia |
|---|---|---|
| **A · con voz** | Drama, UGC hablado, anuncio con guion | El informe tal cual; la tabla por tramos se apoya en lo que se dice |
| **B · sin voz** | 0 palabras o casi (demo, lanzamiento, reel con música) | Tramos desde `hoja_tomas.jpg`, una fila por toma. Anota CADA texto en pantalla y a qué toma va pegado. Di como límite que no se sabe qué música suena |
| **C · cambio de pieza** | El usuario pide cambiar un elemento («en vez de perro, un gato», otra edad, otro lugar) | En la parte 5 va primero una tabla `Pieza · original · opción 1 · opción 2` (qué aporta, gesto clave, riesgo). Se conserva la FUNCIÓN de la pieza y se cambia solo la pieza |

Las ramas se suman (un video sin voz con cambio de animal usa B + C).

## Paso 4 · Cerrar

Responde corto: la ficha, las 3 razones principales, las 3 pruebas y la ruta exacta del informe.

## Reglas que siempre aplican

- Sin promesas médicas, plazos, cifras ni testimonios inventados.
- Caras nuevas (nunca la cara de una persona real) y solo adultos.
- Producto real con foto; sin marcas de terceros.

## Si es un canal y no un anuncio

En la parte 5, en lugar del producto, propón cómo haría ese video la persona: qué mecánica conserva y qué puede sumar que el original no cuenta. Siguiente paso: el guion, con la skill `eres-el-piloto`, paso 3.
