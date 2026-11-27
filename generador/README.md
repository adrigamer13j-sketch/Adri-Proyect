# Generador de vídeos de mapas "¿Qué pasaría si...?"

Crea Shorts/Reels/TikToks verticales (1080×1920, 30 fps) con el mismo formato que el vídeo analizado en `../analisis-video/ANALISIS.md`: un único plano continuo sobre un mapa, con la cámara siempre en movimiento, rellenos de color orgánicos, banderas recortadas con la forma de los países, fichas de soldado, emojis, líneas y subtítulos palabra a palabra con las palabras clave en rojo. Todo sale de un **guion en texto**. Por defecto el vídeo se genera **sin voz**, para que pongas tu locución después.

## Instalación (una vez)
```bash
./instalar.sh          # dependencias de Python + voz en español + mapa + tipografía
```
También necesitas `ffmpeg`.

## Uso
```bash
python3 mapavideo.py guiones/ejemplo_iberia.yaml -o salida/iberia.mp4      # vídeo final (~1,5 min de render)
python3 mapavideo.py guiones/ejemplo_iberia.yaml --rapido -o salida/prueba.mp4   # borrador (mitad de resolución, 15 fps)
python3 mapavideo.py guiones/ejemplo_iberia.yaml --fotograma 2,5,9,14 -o hoja.png  # revisar momentos sueltos
```
Al arrancar, el programa muestra cuánto dura el vídeo y en qué segundo empieza cada escena, para saber qué fotogramas revisar.

Junto al vídeo genera dos archivos:
- `*_locucion.txt`: el guion de lectura, con el hueco de tiempo exacto de cada frase (p. ej. `[0:02.46 - 0:04.92] (2.5 s) se unieran en un solo país?`). Grabas tu voz siguiéndolo y la colocas encima en CapCut o en tu editor.
- `*.srt`: los subtítulos con sus tiempos, por si los necesitas en el editor. Los subtítulos ya van dibujados en el vídeo.

**Para cuadrar el vídeo con tu voz:** si al grabar una frase te ocupa más o menos tiempo, pon `duracion: 3.4` (en segundos) en esa escena y vuelve a renderizar. Así el vídeo se ajusta exactamente a tu locución.

## Formato del guion (YAML)

```yaml
ritmo: 2.6                                  # palabras por segundo (sin voz). El original va a ~2,6
# voz: {modelo: assets/voz/es-carlfm-x-low.onnx, velocidad: 0.85}   # opcional: voz automática
inicio: {centro: [-20, 35], zoom: 2.0}     # dónde empieza la cámara
musica: musica.mp3                          # opcional, en la misma carpeta que el guion
volumen_musica: 0.12                        # opcional
final: 0.6                                  # segundos extra al acabar

escenas:
  - texto: "¿Qué pasaría si *España* y *Portugal*"   # *palabra* = sale en ROJO
    camara: {encuadrar: iberia, margen: 1.6, dur: 1.6}
    acciones:
      - {tipo: fronteras, paises: iberia, en: 0.6}
```

- Cada **escena** es una frase. Dura `nº de palabras / ritmo` segundos, salvo que pongas `duracion:` en ella. Los subtítulos se reparten solos en bloques de 1 a 3 palabras.
- `en:` son los segundos desde el inicio de la escena en que empieza la acción (por defecto, 0). `dur:` es lo que tarda la animación.
- Una escena sin texto, con `pausa: 1.5`, sirve de pausa.

### Países, grupos y posiciones
- Puedes poner un país por su nombre en español o en inglés, o por su código: `España`, `Spain`, `ESP`, `Estados Unidos`, `USA`…
- Hay grupos ya hechos: `latinoamerica`, `sudamerica`, `centroamerica`, `caribe`, `europa`, `africa`, `asia`, `oceania`, `iberia`, `escandinavia` y `oriente_medio`. También puedes usar `subregion:Southern Europe` o `continente:Africa`.
- Una lista mezclada también vale: `[España, Francia, Italia]`.
- Las posiciones (`lugar`, `desde`, `hasta`) pueden ser un país (se usa su centro) o unas coordenadas `[longitud, latitud]`.

### Cámara
| Opción | Qué hace |
|---|---|
| `encuadrar: <países>` | Encuadra esos países, dejando sitio para el subtítulo. Con `margen:` (por defecto 1.35) se ve más o menos alrededor |
| `centro: <lugar>`, `zoom: N` | Posición exacta. Con zoom 2 se ve el mundo entero, con 8 un continente y con 20 un país mediano |
| `dur`, `en` | Duración del movimiento y retraso de inicio |

Entre movimientos la cámara sigue acercándose despacio (efecto Ken Burns), como en el original. En los saltos largos se aleja un poco a mitad de camino.

### Acciones
| `tipo` | Parámetros | Efecto |
|---|---|---|
| `fronteras` | `paises` | Dibuja las fronteras internas en rojo con brillo. Desaparecen solas cuando esos países se rellenan |
| `rellenar` | `paises`, `color` (verde, rojo, azul, amarillo, naranja, morado, gris, negro, blanco o `#hex`), `desde` | Relleno orgánico "de pintura" que se expande desde `desde`. Usa `rojo` para un país conquistado |
| `bandera` | `pais`, `bandera` (código de 2 letras, opcional) | El país se rellena con su bandera, con sombra |
| `contorno` | `paises`, `visible` | Un trazo rojo recorre el borde de esos países y se desvanece |
| `ficha` | `id`, `lugar`, `bandera` (opcional), `simbolo` (p. ej. `"?"`), `tamano` | Ficha de soldado con un pequeño rebote al aparecer. Si repites el mismo `id`, cambia su aspecto |
| `mover` | `id`, `lugar`, `dur` | Desliza la ficha |
| `quitar` | `id` | Hace desaparecer la ficha |
| `emoji` | `emoji`, `lugar`, `visible`, `crecer` (p. ej. 1.5), `tamano` | Emoji con rebote. Nombres disponibles: musculo, enfadado, prohibido, fuego, calavera, explosion, pensando, dinero, corona, bomba, susto, risa, espadas, bandera_blanca, trofeo, rayo, ojos, apreton, llorando, sonrisa, barco, avion, tanque, check, cruz, alerta. También acepta cualquier código de Twemoji |
| `linea` | `desde`, `hasta`, `color`, `visible` | Arco brillante que se dibuja de un punto a otro (amenaza, alianza o ruta) |

Las capas se pintan en el orden en que ocurren, así que una acción posterior tapa a las anteriores. Por ejemplo, para que un país pase de su bandera a rojo, haz `rellenar` en rojo después de `bandera`.

## Consejos para que se parezca al formato original
- Frases cortas en condicional ("querrían", "declararía") y un giro cada ~10 s ("Sin embargo…", "De la nada…").
- En cada escena debe pasar algo en el mapa. Si cambias de país en la narración, mueve la cámara hacia él.
- Usa el verde para "nosotros", las banderas para los rivales y el rojo para lo conquistado.
- Termina con una sola palabra contundente y sin pantalla final, para que el vídeo enlace en bucle.

## Limitaciones actuales
- La voz automática opcional (Piper, voz `carlfm`) suena robótica. Lo pensado es que pongas tu propia locución.
- Dentro de cada frase, el tiempo de cada subtítulo se reparte según la longitud de las palabras. Si lees a ritmo constante cuadra bien, pero no es exacto al milisegundo.
- El relieve del mapa base es procedural (una imitación del relieve). Las costas y fronteras sí son reales (Natural Earth, dominio público).
- La cámara no da la vuelta por el meridiano 180 (el Pacífico partido en dos lados).
