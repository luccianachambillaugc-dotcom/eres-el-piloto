---
name: transcribir-videos
description: Saca el texto de videos con minutos, desde links de YouTube o desde archivos de la computadora (mp4, mov, mp3, m4a, wav). De YouTube baja los subtítulos; si no hay, o si es un archivo, transcribe en la computadora con faster-whisper. Activar cuando digan «transcribe este video», «sácame el guion de este link», «transcribe esta carpeta», «qué dice este video» o al pasar de la investigación al análisis.
---

# Transcribir videos

En Windows usa `python` en lugar de `python3`.

```bash
python3 <carpeta de esta skill>/scripts/transcribir.py "<link, archivo o carpeta>" --salida "<carpeta del video>/transcripciones"
```

- Acepta varios links seguidos, cada uno entre comillas.
- YouTube: primero prueba los subtítulos, que tardan segundos. Si no hay, baja el audio y lo transcribe en la computadora.
- El idioma se detecta solo. Para fijarlo: `--idioma es`.
- Lo ya transcrito se salta.
- Videos largos: córrelo en segundo plano y avisa.

## Si YouTube no deja bajar

No insistas ni intentes saltarte el bloqueo. Pide esto a la persona:

1. Abrir el video en YouTube.
2. En la descripción, tocar **Mostrar transcripción**.
3. Copiar el texto y pegarlo en el chat.

## Al terminar

Di la ruta de cada archivo y qué salió de subtítulos automáticos, porque pueden traer errores. No corrijas nombres ni cifras por tu cuenta: márcalos.

El texto es para estudiar la estructura. No se copia en el guion. Siguiente paso: `analizar-video`.
