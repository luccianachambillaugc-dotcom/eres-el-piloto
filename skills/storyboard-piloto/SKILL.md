---
name: storyboard-piloto
description: Convierte un guion aprobado en un storyboard listo para producir - una tabla de tomas con lo que se dice y lo que se ve, la ficha fija de cada personaje y lugar, y por cada toma un prompt de imagen y un prompt de video para Google Flow. Funciona con cualquier formato visual. Activar cuando digan «hazme el storyboard», «convierte este guion en escenas», «divide mi guion en tomas», «prepara los prompts para Flow» o cuando el guion ya esté aprobado.
---

# Storyboard

Regla central: **lo que se oye, se ve**. Si una toma se entiende sin sonido, está bien.

## Necesitas

Guion aprobado y `formato.md`. Si falta el formato, usa antes `adapta-formato`. Pregunta solo lo que no esté escrito: vertical (9:16) u horizontal (16:9).

## 1 · Fichas fijas

Se escriben una vez y se pegan iguales en cada prompt.

| Ficha | Qué lleva |
|---|---|
| Formato | El candado de `formato.md`, sin cambiar una palabra |
| Personaje | Edad adulta, cara, pelo, ropa, un rasgo que lo distinga |
| Lugar | Objetos fijos, de dónde viene la luz |
| Producto | Foto real adjunta; forma y color exactos. Nunca se describe un sello o dato que no se vea |
| Voz | Tono, edad, acento, ritmo |

## 2 · Tabla de tomas

Corta el guion donde cambia la acción, la emoción o el lugar. Cada toma tiene una sola acción.

| Toma | Seg. | Se oye | Se ve | Plano | Tipo |
|---|---|---|---|---|---|
| T01 | 3 | Primera frase literal | El problema ya ocurriendo | Cerca | A |

- Tipo **A**: sale quien habla. Tipo **B**: apoyo, como un objeto, el producto o el lugar.
- T01 arranca con movimiento o emoción; nada de saludos.
- Alterna planos: cerca, medio, abierto. No repitas el mismo tres veces.
- Calcula 2,5 palabras por segundo. Si la frase no entra en el clip, divide la toma.
- Suma los segundos y compáralos con la duración del guion.

**🚦 Para aquí.** Muestra solo la tabla y espera el sí. Corregir una tabla es gratis; corregir clips, no.

## 3 · Prompts por toma

Con la tabla aprobada, un bloque por toma. Prompts en inglés, diálogos en el idioma del video, traducción corta en español para que la persona sepa qué dice.

```
### T01 · nombre corto
Adjunta: personaje.png, lugar.png
Guardar como: fotogramas/T01.png

IMAGEN
<candado de formato>. <personaje>. <lugar>. <acción congelada en su mejor momento>. <plano>. 9:16. No text, no logos, no watermark.

VIDEO (desde fotogramas/T01.png)
Starting from this exact image: <una sola acción visible>. Camera: <un solo movimiento o fija>. <Quién habla> says in <idioma y acento>: "<frase literal.>" Voice: <ficha de voz>. Everything else stays the same as the first frame. No subtitles, no on-screen text.
```

- Cada bloque se entiende solo: nada de «igual que la anterior».
- Primero van las imágenes de personaje y lugar (P01, L01). Las demás las usan como referencia.
- Un clip, una voz. Si hay dos personas, nombra a quien habla por algo que se vea.
- Los textos en pantalla se agregan al editar, no en la imagen.

## Entrega

Un solo `storyboard.md` con fichas, tabla y bloques. Siguiente paso: `flow-piloto`.
