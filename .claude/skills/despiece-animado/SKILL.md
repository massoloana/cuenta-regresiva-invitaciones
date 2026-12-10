---
name: despiece-animado
description: Animación de vista explosionada ("despiece") de un objeto dibujado como lámina técnica de manual en grafito sobre papel, con nombres en español, rearmado en cámara lenta, banda sonora sintetizada y video 16:9 y 9:16. Usar cuando se pida un despiece, vista explotada o animación de armado/desarmado de un objeto en este estilo, o "otro como el del tocadiscos".
---

# Despiece animado: estética, armado y sonido

La pieza de referencia es `portfolio/tocadiscos-despiece/`. **Empezá copiando esa carpeta** y reemplazá
la geometría de las piezas; casi todo lo demás (cámara, filtro grafito, papel, títulos, export de eventos,
banda sonora, controles) se reutiliza tal cual. Leé su `index.html` y `audio/banda_sonora.py` antes de escribir nada.

Estructura de cada pieza nueva: `portfolio/<objeto>-despiece/` con `index.html`, `fonts/SpecialElite.woff2`,
`audio/banda_sonora.py`, `audio/banda.mp3`, `video/<objeto>-despiece-16x9.mp4` y `-9x16.mp4`.

## 1. Estética (aprobada, no cambiarla sin pedido)

**Dibujo**
- Lámina de despiece de manual de servicio redibujada: proyección axonométrica
  `P(u,v,z) = [u·c − v·s, k·(u·s + v·c) − z]` con θ = −14°, k = .5. Piezas como polígonos extruidos,
  cilindros y discos. El orden de pintado sale del orden en el DOM.
- Línea `#2e2e30` (tinta), relleno blanco que el filtro vuelve color papel, y tres grises planos.
  Ejes de recorrido punto-raya.
- **Grafito:** las MISMAS líneas rectas de siempre, con borde irregular y grano. Nada de líneas chuecas
  ni temblorosas. Se logra con el filtro `#graphite` del tocadiscos (copiarlo exacto), que envuelve
  `#cam` y las líneas guía (`#labL`). El texto queda fuera del filtro.
  - `feDisplacementMap` con scale .6: solo aspereza fina de borde.
  - Matriz de color oscura `.8/.78/.73 + .155`: trazo con contraste.
  - Presión que va y viene: `wob`, k = ±.15.
  - Diente del papel: `tooth`, k = ±.21.
  - Las texturas son canvas periódicos (sin costuras) generados por JS y cargados con `feImage` + `feTile`.
    Nunca uses `feTurbulence` ni ruido SVG en mosaico: aparecen parches cuadrados.
- **Papel:** `#f4eee1` con grano y manchas suaves.
  - Textura: canvas de 1024 px sin costuras (value noise periódico + grano), color 110,99,80,
    `background-size: 512px`, `mix-blend-mode: multiply`.
  - Dos capas: `.paper.back` debajo del dibujo con opacidad .32 (el fondo lleva casi todo el ruido)
    y `.paper` encima con .2. Así el ruido sobre el objeto queda a la mitad que en el fondo.
  - Antes de dar por buena una textura, verificá que no haya saltos de brillo en filas o columnas.

**Tipografía**
- Special Elite (OFL), embebida como woff2 con `font-display: block` y precargada.
- **Título** arriba al centro con el nombre del objeto:
  - mayúsculas (`text-transform`), `letter-spacing` .32em (más `text-indent` igual para centrarlo)
  - `font-size: min(4.4vh, 7vw)`, `top: 4.2vh`, color `#202022`
  - La cámara y los nombres reservan esa franja: `tb = 8.5 %` del alto en `fitZ`, y los nombres no
    suben más allá del 13 % del alto.
- **Nombres de piezas** en español:
  - texto `#202022` con contorno color papel (`paint-order: stroke`)
  - línea guía punteada con punta de flecha hasta la pieza
  - aparecen de a uno, de arriba hacia abajo, con el objeto desarmado; se van antes del rearmado

**Controles:** dos botones redondos abajo a la derecha (sonido, pausa) y un deslizador para recorrer
la línea de tiempo. Se ocultan en `body.rec` al grabar. El sonido arranca apagado.

## 2. Reglas de armado y cámara

1. **Desarme:** cada pieza se aleja por su eje. Primero las piezas exteriores, después las interiores;
   al volver, entran primero las interiores (`seg`, con `s` = demora y `d` = duración por pieza).
   El peso (h/m/l) define la curva y el rebote.
2. **Poco tiempo desarmado.** Mostrá los nombres y volvé pronto: en el tocadiscos, `hold` 3.8 s.
3. **Rearmado en cámara lenta** (`slow` 4.2 s, tramo final `PMAX−(PMAX−SNAP)·v·(1.2−.2v)`).
   Después viene un `snap` corto que encastra, y un `settle` con rebote chico.
4. **Las piezas se enhebran de verdad.** Un eje pasa por el CENTRO de cada agujero en todo momento.
   - Redibujalo por tramos alrededor de las piezas que atraviesa (`threadSpindle`, `spTop`).
   - Revisá con recortes ampliados los cuadros donde cruza.
   - El disco arranca ya enhebrado y cae desde poca altura.
5. **Nada se sale de la base** cuando está armado. Revisá anillos, platos y tornillos contra el contorno
   de la base. Ningún tornillo puede parecer apoyado en otra pieza.
6. **Caras visibles correctas.** Según la orientación de la pieza, dibujá la cara que realmente se ve
   (ver el contrapeso: `by > 0` muestra la cara exterior). Los tubos o vástagos que asoman se recortan
   con el desplazamiento; no viajan pegados a la pieza.
7. **Cortes o aperturas que se cierran:** una sola función monótona compartida por todas las capas
   (`cutAt`). Que nunca se "cure" dos veces ni rebote.
8. **Cámara:**
   - El zoom-in es **un solo trazo continuo** (`sine` entre `ZT0` y `ZT0+ZD`, en el tocadiscos
     3.2 s que terminan 0.6 s después del rearmado). Nunca se frena a mitad de camino.
   - Su magnitud `zEff` se limita por formato, para que con `fitZ` ninguna pieza salga del cuadro.
     La cámara usa `min(1 + (zEff−1)·zm, fitZ)`.
   - El zoom nunca va más rápido que el armado.
   - Si cambia el encuadre (por ejemplo, al agregar el título), recalculá la curva de zoom en
     1280×720, 720×1280 y 390×844. Comprobá que de verdad acerque: si `zEff` da 1, no hay zoom.
9. **Final:** cuando el objeto está armado, hacelo funcionar. En el tocadiscos: cae un 45, el brazo gira,
   baja la púa y suena. Después cierra el bucle.
10. La página expone `window.__td` con `seek(t)`, `video()`, `end`, `cyc` y `events()`.
    Todo es determinista en `t` (sin `Date.now` en la geometría) para poder grabar cuadro por cuadro.

## 3. Reglas de sonido

La banda se sintetiza en numpy (`audio/banda_sonora.py`) a partir de `events()` de la página.
Nunca se ajusta a ojo: todo sale de los tiempos reales.

- **Desarme:** cada pieza suena según SU velocidad real.
  - `follow_noise`: ruido filtrado con fc = 420 + 2400·vel, amplitud vel^1.4.
  - Ganancia `SFX·1.25·{h:.34, m:.22, l:.14}·√(vmax/vtop)`.
  - Si una pieza sale lenta, su whoosh es lento; nunca un whoosh fijo.
- **Rearmado:**
  - Whooshes de regreso por grupo, de `back` a `land` (barrido 200→900 Hz).
  - Golpe de llegada en el **contacto visual** (desplazamiento < 1.2 unidades), no cuando x = 0.
    Thunk, clack o tick según el peso; se descartan duplicados a menos de 30 ms con el mismo peso.
  - Tick de asentamiento muy suave.
- **Cámara:** un swell (barrido 120→420 Hz, envolvente sin(πu)^1.5) exactamente en `ZT0 … ZT0+ZD`.
  Si cambia el zoom, regenerá la banda.
- **Nombres:** una nota de marimba por nombre al aparecer.
- **Funcionamiento:** disco, motor, púa, crujido y una melodía lo-fi.
- **Mezcla baja:**
  - Efectos `SFX = .62` (unos 4 dB debajo de la melodía).
  - Se normaliza con el RMS de la melodía a −22 dB y un limitador suave sobre .8.
  - Resultado de referencia: alrededor de −24 LUFS integrados.
- En la página: `<audio loop>` sincronizado con `t`. Se resincroniza si se desvía más de .15 s.

Claude no puede escuchar el audio. Decíselo a la persona y pedile que lo revise.

## 4. Flujo de trabajo

**Resolución: siempre 1080p** (1920×1080 y 1080×1920). Nunca un formato mayor salvo que la persona
lo pida explícitamente.

Los scripts están en `.claude/skills/despiece-animado/scripts/`. Playwright ya está instalado; no
lo reinstales.

```bash
S=.claude/skills/despiece-animado/scripts; P=portfolio/<objeto>-despiece
node $S/seek.js $P/index.html 1280 720 /tmp/x 0 6.5 15 20    # cuadros sueltos para revisar
node $S/frame-check.js $P/index.html 1280 720                  # debe decir "all in frame"
node $S/frame-check.js $P/index.html 720 1280
node $S/events.js $P/index.html /tmp/events.json
python3 $P/audio/banda_sonora.py /tmp/events.json /tmp/banda.wav
ffmpeg -y -i /tmp/banda.wav -c:a libmp3lame -b:a 160k $P/audio/banda.mp3
node $S/render.js $P/index.html 1280 720 /tmp/fr-h &           # 1920×1080 (dsf 1.5 por defecto)
node $S/render.js $P/index.html 720 1280 /tmp/fr-v &           # 1080×1920
wait
$S/encode.sh /tmp/fr-h /tmp/banda.wav <end+0.4> $P/video/<objeto>-despiece-16x9.mp4
$S/encode.sh /tmp/fr-v /tmp/banda.wav <end+0.4> $P/video/<objeto>-despiece-9x16.mp4
```

Antes de entregar:
- Revisá una grilla de cuadros de los momentos clave: desarmado, nombres, rearmado, zoom máximo y
  funcionando.
- Revisá con recortes ampliados cada agujero o eje.
- Medí los fps sin interfaz gráfica: con el filtro, alrededor de 50.
- Publicá la página como artifact (`index.html`, `audio/banda.mp3`, `fonts/`), mandá los dos videos
  y hacé commit en la rama de trabajo.

Respondé en español rioplatense (voseo).
