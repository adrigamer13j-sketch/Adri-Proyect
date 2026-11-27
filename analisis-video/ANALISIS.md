# Análisis del Short "¿Qué pasaría si toda América Latina se convirtiera en un solo país?"

Análisis fotograma a fotograma (30 fps, 1562 fotogramas) para replicar el formato.
Las hojas de contacto de `referencia/` muestran el vídeo entero a 2 fotogramas por segundo (`s_01.jpg` = 0–12 s, `s_02.jpg` = 12–24 s, etc.).

## 1. Ficha técnica

| Parámetro | Valor medido |
|---|---|
| Resolución | 1080 × 1920 (vertical 9:16) |
| FPS | 30 |
| Duración | 52,1 s |
| Cortes de escena | **0**: es un único plano continuo. La "cámara" se mueve sobre un mapa gigante |
| Audio | AAC, -16 LUFS integrados, rango dinámico de 1,2 LU (muy comprimido). No hay ningún silencio de más de 0,25 s: narración seguida sobre música de fondo |
| Palabras | ~135, a unas 2,6 palabras por segundo. Los subtítulos cambian cada 0,3–0,6 s |
| Marca de agua | "Natural Earth" en cursiva gris, abajo a la izquierda (crédito del mapa base) |

## 2. Sistema visual (las reglas del formato)

### Mapa base
- Relieve sombreado de **Natural Earth** (dominio público): océano azul con batimetría, tierras verde y beige con relieve y hielo blanco.
- Siempre está detrás de todo. Nunca hay fondo negro ni transiciones a otra imagen.

### Código de colores (medido en píxeles)
| Elemento | Color | Significado |
|---|---|---|
| País unificado | `#0AB442` (verde intenso, plano, borde ligeramente difuminado) | "Nosotros", el protagonista |
| Fronteras / contorno resaltado | Rojo `#FB3237` con brillo exterior (glow) | Fronteras que desaparecen o región señalada |
| País rival | **Su bandera recortada con la forma del país**, con una ligera sombra o bisel | Actor externo (España, Portugal, EE. UU., Canadá) |
| País conquistado | Rojo sólido (~`#D00000`) | Ha perdido |

### Subtítulos
- **Una a tres palabras** a la vez, en MAYÚSCULAS.
- Tipografía sans serif condensada y muy gruesa (parecidas: *Anton*, *Bebas Neue Bold* u *Oswald Bold*), de unos 60 px de alto.
- Blanca `#FFFFFF` con una sombra paralela oscura suave. Las **palabras clave van en rojo `#FB3237`** (AMÉRICA, CONVIRTIERA, FUERZAS, ESPAÑA, GUERRA…).
- Centrada en horizontal, a una altura de ~1400 px (73 % del alto), siempre fija.
- Comprobado a 30 fps: **aparecen con corte seco**, sin animación de entrada ni de salida (`referencia/subtitulos_30fps.jpg`).
- Van sincronizados palabra a palabra con la voz (al estilo de los subtítulos automáticos de CapCut).

### Iconos / "fichas"
- **Soldado**: círculo verde oscuro con contorno, ilustración plana de un soldado y sombra. Representa un ejército. Aparece con un pop de escala (de 0 a 110 % y luego a 100 %) y **se desliza** por el mapa para indicar un ataque o un movimiento.
- **Soldado con "?"**: duda o petición de ayuda.
- **Ficha con bandera** (soldado sobre el círculo de la bandera): ejército de ese país.
- **Emojis** (💪 bíceps, 😡 cara roja enfadada, 🚫 prohibido): aparecen con pop de escala y un leve balanceo. Pueden crecer para dar énfasis (el 😡 se hace más grande en "DECLARARÍA").
- **Línea verde brillante**: un arco que se dibuja de A a B (amenaza o exigencia de EE. UU. a España).

### Cámara
- **Nunca está quieta.** Siempre hay un zoom o un desplazamiento lento (Ken Burns).
- **Paneos con suavizado** (ease-in-out) entre localizaciones, de 0,7 a 1,2 s. Al cruzar el Atlántico el paneo es rápido, casi un *whip pan* (`referencia/efecto_paneo_atlantico.jpg`).
- Cada cambio de "actor" en la narración implica mover la cámara hacia él. Ese movimiento sustituye a los cortes.
- Hace zoom in para el drama (fichas grandes en Portugal o en EE. UU.) y zoom out para el contexto.

## 3. Efectos clave, cómo funcionan

1. **Las fronteras se dibujan** (1,5–2,5 s): las fronteras internas aparecen como trazos rojos con glow que se van revelando (animación de *trim path* o *stroke-dashoffset*).
2. **Relleno "de pintura" orgánico** (2,5–4 s, `referencia/efecto_relleno_verde.jpg`): el verde **brota del centro** del continente y se expande con un borde irregular, como humo o tinta. Técnicamente es una máscara con ruido turbulento cuyo umbral se anima, recortada a la forma del país. Mientras avanza, las fronteras rojas se fragmentan y desaparecen.
3. **Contorno que recorre una región** (9–11 s): un trazo rojo brillante recorre el borde de cada subregión mientras se nombra ("DEL SUR", "CENTRAL", "Y MÉXICO").
4. **Bandera recortada con la forma del país**: la textura de la bandera queda dentro del polígono del país, con una pequeña sombra que la hace sobresalir del mapa.
5. **Conquista** (30–31 s): las fichas entran en el país y la bandera pasa a rojo sólido.
6. **Disolución con humo** (51 s): la bandera de EE. UU. se "quema" con la misma máscara de ruido que el efecto 2, pero en sentido inverso, y deja ver el rojo sólido en "PERDERÍAN".

## 4. Guion visual, segundo a segundo

| Tiempo | Narración (subtítulos) | Lo que pasa en pantalla |
|---|---|---|
| 0,0–1,0 | ¿QUÉ PASARÍA SI TODA | Mapamundi completo y zoom in lento hacia América |
| 1,0–2,5 | AMÉRICA LATINA SE | Zoom a Sudamérica. Las fronteras rojas se dibujan |
| 2,5–4,0 | CONVIRTIERA EN UN SOLO PAÍS? | Relleno verde orgánico desde el centro. Se extiende a Centroamérica y México. Las fronteras se desvanecen |
| 4,0–6,0 | AL UNIR SUS FUERZAS SE CONVERTIRÍAN EN UNO DE LOS PAÍSES | Zoom out lento con todo el bloque verde |
| 6,0–7,5 | MÁS FUERTES DEL MUNDO | Dos emojis 💪 a los lados de Sudamérica, con pop |
| 7,5–9,0 | Y ESTARÍAN FORMADOS POR TRES PARTES | Paneo leve hacia el norte |
| 9,0–11,0 | DEL SUR / AMÉRICA / CENTRAL / Y MÉXICO | Contorno rojo que recorre cada región mientras la cámara sube |
| 11,0–14,5 | LO PRIMERO QUE QUERRÍAN HACER SERÍA VENGARSE DE ESPAÑA QUE UNA VEZ LOS | Paneo de México hacia el sur y el este |
| 14,5–15,5 | CONQUISTÓ / LAS FUERZAS | Paneo rápido por el Atlántico. España aparece con su bandera |
| 15,5–17,0 | LATINOAMERICANAS. LLEGANDO A EUROPA | Paneo de vuelta a América. Aparecen fichas de soldado en Brasil y México |
| 17,0–19,0 | TENDRÍAN DESEMBARCAR EN ALGÚN LUGAR | Las fichas cruzan el océano hacia la península ibérica |
| 19,0–20,5 | Y PEDIRÍAN AYUDA A PORTUGAL | Las fichas muestran "?" y Portugal se rellena con su bandera |
| 20,5–22,0 | SIN EMBARGO PORTUGAL SE NEGARÍA | Zoom in: fichas grandes junto a España y Portugal |
| 22,0–23,5 | LO QUE ENFURECERÍA MUCHO A LA NACIÓN | Icono 🚫 sobre Portugal. Paneo de vuelta |
| 23,5–26,0 | LATINOAMERICANA DECLARARÍA | 😡 aparece en Sudamérica con fundido y escala, y crece |
| 26,0–30,0 | LA GUERRA A PORTUGAL. AUNQUE LUCHARÍAN CONTRA DOS PAÍSES SIMPLEMENTE DEMASIADO PODEROSOS Y LOS | Paneo a la península. Fichas a la izquierda y zoom out gradual |
| 30,0–31,5 | APLASTARÍAN FÁCILMENTE. | Las fichas entran y la península pasa a rojo sólido |
| 31,5–33,5 | UNIDOS LE GUSTARÍA LO QUE ESTÁ VIENDO | Paneo a EE. UU., que aparece con su bandera y un 😡 |
| 33,5–35,5 | EXIGIRÍA QUE SE DETUVIERAN. | Línea verde brillante que va de EE. UU. a España |
| 35,5–39,0 | LES / ESTADOS UNIDOS NO DUDARÍAN Y LE DECLARARÍAN LA GUERRA. | Paneo de vuelta. Toda la vista muestra América |
| 39,0–41,0 | SIN EMBARGO NO PODRÍAN ROMPER SUS DEFENSAS | Ficha latinoamericana en Centroamérica/México y ficha de EE. UU. |
| 41,0–43,5 | Y PARECERÍA ESTA GUERRA HA TERMINADO | Zoom in a la frontera de EE. UU. con México |
| 43,5–44,5 | DE LA NADA. CANADÁ | Canadá aparece con su bandera y zoom out |
| 44,5–48,0 | TRAICIONARÍA ATACÁNDOLOS POR LA ESPALDA COMO LAS FUERZAS | Ficha de Canadá que baja hacia EE. UU. |
| 48,0–51,0 | ESTADOUNIDENSES NO PODRÍAN REAGRUPARSE PRONTO SE DESMORONARÍA | Empuje de cámara (zoom in y out) |
| 51,0–52,1 | PERDERÍAN. | La bandera de EE. UU. se disuelve con humo y queda en rojo sólido. Fin, enlaza bien con el inicio (bucle) |

## 5. Estructura narrativa (la plantilla)

1. **Gancho en forma de pregunta hipotética** (0–4 s): "¿Qué pasaría si X?" con el efecto más vistoso (el relleno) en los primeros 3 segundos.
2. **Presentación del nuevo actor** (4–11 s): lo fuerte que es (💪) y de qué partes se compone.
3. **Primer conflicto** (11–31 s): motivación (venganza), movimiento de tropas, aliado que se niega, guerra y victoria.
4. **Escalada** (31–48 s): entra una potencia mayor (EE. UU.), parece que gana, giro inesperado ("De la nada, Canadá…").
5. **Final seco** (51 s): una sola palabra ("PERDERÍAN.") y corte. No hay llamada a la acción ni pantalla final, así que el vídeo enlaza en bucle.

Recursos de guion: frases cortas en condicional ("querrían", "declararía"), giros con "Sin embargo" y "De la nada" cada ~10 s y ninguna pausa.

## 6. Cómo replicarlo

Opción A, la estándar en este nicho: **After Effects + plugin GEOlayers 3**. Incluye mapas base de Natural Earth, contornos de países con *trim path*, rellenos y cámara. Los subtítulos se hacen con CapCut o con Submagic.

Opción B, **por código** (gratis y automatizable). Es la que te propongo construir:
- Mapa base: raster de relieve sombreado de Natural Earth (dominio público) y polígonos de países de Natural Earth (`ne_50m_admin_0_countries`).
- Render: Python (Shapely, Pillow o Skia, más NumPy para la máscara de ruido) o Remotion (React).
- Cámara: fotogramas clave con centro (longitud y latitud) y zoom, interpolados con ease-in-out.
- Voz: texto a voz (TTS) en español. Los tiempos de cada palabra se sacan con Whisper para sincronizar los subtítulos.
- Exportación: ffmpeg a 1080 × 1920, 30 fps, H.264, audio normalizado a -14/-16 LUFS.
- Entrada: un archivo de guion (JSON o YAML) con cada línea, sus palabras clave en rojo y las acciones del mapa (`rellenar`, `contorno`, `bandera`, `ficha`, `mover`, `emoji`, `línea`, `conquistar`, `cámara`).
