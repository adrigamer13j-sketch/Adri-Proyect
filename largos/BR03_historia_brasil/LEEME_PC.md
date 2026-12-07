# BR03 · A história do Brasil em 10 minutos (vídeo largo «pizarra», canal História Desenhada)

Preparado en una sesión en la nube (sin acceso al PC ni a Chrome). Falta el montaje, que se hace en el PC.

Archivos:
- `VOZ_ELEVENLABS.txt`: guion en portugués de Brasil (1.394 palabras, unos 10 min). Abre como los largos del canal: gancho y «Hoje no História Desenhada vamos falar…». Cierra pidiendo la suscripción (el canal de Brasil aún no tiene otro vídeo largo).
- `mensajes_flow.txt`: 9 mensajes listos para pegar en Google Flow (57 dibujos, 7 por mensaje, estilo pizarra igual que MX03/EP05).
- `prompts_flow.txt`: los 57 prompts numerados (I001…I057 en ese orden).

Prompt para pegar en Claude Code en el PC (carpeta `Canal YouTube IA`):

> Haz el vídeo largo BR03 «A história do Brasil em 10 minutos» para el canal História Desenhada, igual que MX03 e IT02 (motor `episodio.py`, escenas en un `escenas_br.py`). El guion y los prompts de Flow están en la rama `claude/busy-brahmagupta-lwza8e` del repo `adri-proyect`, carpeta `largos/BR03_historia_brasil/`: cópialos a `CANALES_NUEVOS/brasil/BR03_historia_brasil/`. Conéctate a Google Flow en Chrome, manda los 9 mensajes de `mensajes_flow.txt` y descarga los dibujos como `flow/I001.jpg`… (descarga con fetch(img.src) → blob, no con el menú 2K). Monta las escenas siguiendo el guion, con mapas de Brasil donde toque (Tordesilhas, capitanías, bandeirantes, Tratado de Madri, Brasília). Render de vista previa sin voz y copia `_movil`. Cuando mande la voz, `alinear_voz.py` y render final 1080p. Entrégamelo en una página para descargarlo en el móvil, con título y descripción en portugués. Idioma del vídeo: portugués (Brasil).
