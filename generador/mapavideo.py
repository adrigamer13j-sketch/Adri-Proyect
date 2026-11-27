#!/usr/bin/env python3
"""Generador de vídeos verticales de mapas "¿Qué pasaría si...?".

Uso:
  python3 mapavideo.py guiones/ejemplo.yaml -o salida.mp4
  python3 mapavideo.py guiones/ejemplo.yaml --rapido -o prueba.mp4   (mitad de resolución, 15 fps)
  python3 mapavideo.py guiones/ejemplo.yaml --fotograma 4.5 -o f.png  (un solo fotograma)

Formato del guion: ver README.md.
"""
import argparse, hashlib, json, math, os, re, subprocess, sys, unicodedata, wave
from multiprocessing import Pool

import numpy as np
import yaml
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, "assets")
CACHE = os.path.join(ASSETS, "cache")
os.makedirs(CACHE, exist_ok=True)

# ---------------------------------------------------------------- estilo
VERDE = (10, 180, 66)
ROJO_TXT = (251, 50, 55)
ROJO_PAIS = (208, 12, 18)
ROJO_LINEA = (255, 40, 40)
VERDE_LINEA = (60, 255, 110)
COLORES = {"verde": VERDE, "rojo": ROJO_PAIS, "azul": (30, 110, 230), "amarillo": (250, 200, 20),
           "naranja": (250, 130, 20), "morado": (130, 60, 200), "gris": (120, 120, 120),
           "negro": (25, 25, 25), "blanco": (245, 245, 245)}
EMOJIS = {"musculo": "1f4aa", "enfadado": "1f621", "prohibido": "1f6ab", "fuego": "1f525",
          "calavera": "1f480", "explosion": "1f4a5", "pensando": "1f914", "dinero": "1f4b0",
          "corona": "1f451", "bomba": "1f4a3", "susto": "1f631", "risa": "1f602", "espadas": "2694",
          "bandera_blanca": "1f3f3", "trofeo": "1f3c6", "rayo": "26a1", "ojos": "1f440",
          "apreton": "1f91d", "llorando": "1f62d", "sonrisa": "1f60e", "barco": "1f6a2",
          "avion": "2708", "tanque": "1fa96", "check": "2705", "cruz": "274c", "alerta": "26a0"}
GRUPOS = {
    "latinoamerica": ["MEX", "GTM", "HND", "SLV", "NIC", "CRI", "PAN", "CUB", "DOM", "HTI", "PRI",
                      "COL", "VEN", "ECU", "PER", "BOL", "BRA", "PRY", "URY", "ARG", "CHL"],
    "sudamerica": "subregion:South America",
    "centroamerica": ["GTM", "BLZ", "HND", "SLV", "NIC", "CRI", "PAN"],
    "caribe": "subregion:Caribbean",
    "europa": "continente:Europe",
    "africa": "continente:Africa",
    "asia": "continente:Asia",
    "oceania": "continente:Oceania",
    "iberia": ["ESP", "PRT"],
    "escandinavia": ["NOR", "SWE", "DNK", "FIN", "ISL"],
    "oriente_medio": "subregion:Western Asia",
}

# --------------------------------------------------------------- utilidades
def norm(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn").strip()

def ease(p):  # ease-in-out cúbico
    p = min(1.0, max(0.0, p))
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2

def ease_out_back(p):
    p = min(1.0, max(0.0, p))
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2

def merc(lon, lat):
    lon = np.asarray(lon, dtype=np.float64); lat = np.clip(np.asarray(lat, dtype=np.float64), -85, 85)
    x = (lon + 180.0) / 360.0
    y = (1 - np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)) / np.pi) / 2
    return x, y

def inv_lat(y):
    return np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * y))))

def fetch(url, path):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        r = subprocess.run(["curl", "-sfL", "-m", "60", "-o", path, url])
        if r.returncode != 0:
            raise RuntimeError(f"No se pudo descargar {url}")
    return path

def svg_png(svg_path, png_path, width):
    if not os.path.exists(png_path):
        import cairosvg
        cairosvg.svg2png(url=svg_path, write_to=png_path, output_width=width)
    return png_path

# --------------------------------------------------------------- geografía
class Geo:
    def __init__(self):
        from shapely.geometry import shape
        d = json.load(open(os.path.join(ASSETS, "geo", "countries.geojson"), encoding="utf-8"))
        self.c, self.alias = {}, {}
        for f in d["features"]:
            p = f["properties"]; code = p["ADM0_A3"]
            geom = f["geometry"]
            polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
            parts, best, best_a = [], None, -1
            for poly in polys:
                rings = []
                for ring in poly:
                    a = np.asarray(ring, dtype=np.float64)
                    x, y = merc(a[:, 0], a[:, 1]); rings.append(np.stack([x, y], 1))
                o = rings[0]
                area = abs(np.sum(o[:-1, 0] * o[1:, 1] - o[1:, 0] * o[:-1, 1])) / 2
                parts.append(rings)
                if area > best_a: best_a, best = area, o
            allp = np.concatenate([r[0] for r in parts])
            iso2 = p.get("ISO_A2_EH") if p.get("ISO_A2", "-99") == "-99" else p["ISO_A2"]
            self.c[code] = dict(code=code, nombre=p.get("NAME_ES") or p["NAME"], parts=parts,
                                bbox=(allp[:, 0].min(), allp[:, 1].min(), allp[:, 0].max(), allp[:, 1].max()),
                                main=(best[:, 0].min(), best[:, 1].min(), best[:, 0].max(), best[:, 1].max()),
                                centro=self._centroid(best), mainring=best, iso2=(iso2 or "").lower(),
                                continente=p["CONTINENT"], subregion=p["SUBREGION"], shape=shape(geom))
            for k in (code, p["NAME"], p.get("NAME_ES"), p.get("NAME_LONG"), p.get("ADMIN"), iso2):
                if k and k != "-99": self.alias.setdefault(norm(k), code)
        self.rings = []  # todos los anillos (para la máscara de tierra)
        for c in self.c.values():
            for part in c["parts"]:
                for i, r in enumerate(part):
                    self.rings.append((r, i > 0, (r[:, 0].min(), r[:, 1].min(), r[:, 0].max(), r[:, 1].max())))

    @staticmethod
    def _centroid(r):
        x, y = r[:, 0], r[:, 1]
        cr = x[:-1] * y[1:] - x[1:] * y[:-1]; a = cr.sum() / 2
        if abs(a) < 1e-12: return float(x.mean()), float(y.mean())
        return float(((x[:-1] + x[1:]) * cr).sum() / (6 * a)), float(((y[:-1] + y[1:]) * cr).sum() / (6 * a))

    def resolve(self, spec):
        if isinstance(spec, (list, tuple)):
            out = []
            for s in spec:
                for c in self.resolve(s):
                    if c not in out: out.append(c)
            return out
        s = norm(spec)
        if s in GRUPOS: return self.resolve(GRUPOS[s])
        if s.startswith("subregion:"):
            return [k for k, v in self.c.items() if norm(v["subregion"]) == s[10:].strip()]
        if s.startswith("continente:"):
            return [k for k, v in self.c.items() if norm(v["continente"]) == s[11:].strip()]
        if s in self.alias: return [self.alias[s]]
        raise ValueError(f"País o grupo desconocido: {spec!r}")

    def punto(self, spec):
        """Devuelve (x, y) mundo para un país o [lon, lat]."""
        if isinstance(spec, dict): spec = [spec["lon"], spec["lat"]]
        if isinstance(spec, (list, tuple)) and len(spec) == 2 and all(isinstance(v, (int, float)) for v in spec):
            x, y = merc(spec[0], spec[1]); return float(x), float(y)
        codes = self.resolve(spec)
        pts = np.array([self.c[c]["centro"] for c in codes]); return tuple(pts.mean(0))

    def bbox(self, codes, main=True):
        bs = np.array([self.c[c]["main" if main else "bbox"] for c in codes])
        return bs[:, 0].min(), bs[:, 1].min(), bs[:, 2].max(), bs[:, 3].max()

    def union(self, codes):
        from shapely.ops import unary_union
        return unary_union([self.c[c]["shape"].buffer(0) for c in codes])

    def lineas(self, geom):
        out = []
        gs = getattr(geom, "geoms", [geom])
        for g in gs:
            if g.is_empty: continue
            if g.geom_type in ("LineString", "LinearRing"):
                a = np.asarray(g.coords)
                if len(a) > 1:
                    x, y = merc(a[:, 0], a[:, 1]); out.append(np.stack([x, y], 1))
            elif hasattr(g, "geoms") or g.geom_type.startswith("Multi") or g.geom_type == "GeometryCollection":
                out += self.lineas(g)
        return out

    def fronteras_internas(self, codes):
        from shapely.ops import unary_union
        u = self.union(codes)
        b = unary_union([self.c[c]["shape"].buffer(0).boundary for c in codes])
        return self.lineas(b.difference(u.boundary.buffer(0.08)))

    def contorno(self, codes):
        return self.lineas(self.union(codes).boundary)

# --------------------------------------------------------------- texturas
T = 4096

def fbm(n, octaves, seed, base=4):
    rng = np.random.default_rng(seed); acc = np.zeros((n, n), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        g = base * 2 ** o
        if g > n: break
        r = (rng.random((g, g)) * 255).astype(np.uint8)
        up = np.asarray(Image.fromarray(r).resize((n, n), Image.BICUBIC), np.float32) / 255
        acc += up * amp; tot += amp; amp *= 0.55
    acc /= tot; acc -= acc.min(); acc /= acc.max(); return acc

def texturas(geo):
    pl, po, pn = (os.path.join(CACHE, f) for f in ("tierra.png", "oceano.png", "ruido.png"))
    if all(os.path.exists(p) for p in (pl, po, pn)):
        return Image.open(pl).convert("RGB"), Image.open(po).convert("RGB"), Image.open(pn).convert("L")
    print("Generando texturas del mapa (solo la primera vez)...", flush=True)
    m = Image.new("L", (T, T), 0); d = ImageDraw.Draw(m)
    ice = Image.new("L", (T, T), 0); di = ImageDraw.Draw(ice)
    for code, c in geo.c.items():
        for part in c["parts"]:
            for i, r in enumerate(part):
                pts = (r * T).ravel().tolist()
                d.polygon(pts, fill=0 if i else 255)
                if code in ("GRL", "ATA"): di.polygon(pts, fill=0 if i else 255)
    land = np.asarray(m, np.float32) / 255
    icem = np.asarray(ice.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    lat = inv_lat((np.arange(T) + 0.5) / T)[:, None] * np.ones((1, T))
    e = fbm(T, 8, 1, 6) ** 1.6
    gy, gx = np.gradient(e * 35)
    hs = np.clip(0.62 + (-gx * 0.7 - gy * 0.7) * 0.8, 0.2, 1.1)
    n2 = fbm(T, 6, 2, 4)
    desert = np.clip(np.exp(-((np.abs(lat) - 24) / 9) ** 2) * (0.4 + n2 * 1.2) - 0.25, 0, 1)
    desert *= (lat > -40)
    green = np.array([150, 178, 120]) * (1 - n2[..., None] * 0.25) + np.array([90, 140, 80]) * n2[..., None] * 0.25
    col = green * (1 - desert[..., None]) + np.array([226, 205, 160]) * desert[..., None]
    polar = np.clip((np.abs(lat) - 62) / 10, 0, 1)
    icef = np.maximum(icem, polar)[..., None]
    col = col * (1 - icef) + np.array([238, 242, 245]) * icef
    col = col * (0.86 + 0.2 * hs[..., None])
    L = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))
    coast = np.asarray(m.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255
    deep = np.array([66, 108, 146]); shallow = np.array([118, 156, 188])
    f = np.clip(coast * 1.6, 0, 1)[..., None] * 0.6
    ob = deep * (1 - f) + shallow * f
    oe = fbm(T, 8, 3, 8); gy, gx = np.gradient(oe * 40)
    ohs = np.clip(0.97 + (-gx - gy) * 0.2, 0.85, 1.08)
    ob = ob * (0.93 + 0.1 * oe[..., None]) * ohs[..., None]
    seaice = np.clip((np.abs(lat) - 76) / 6, 0, 1)[..., None] * np.clip(n2[..., None] * 1.6 - 0.2, 0, 1)
    ob = ob * (1 - seaice) + np.array([225, 232, 238]) * seaice
    O = Image.fromarray(np.clip(ob, 0, 255).astype(np.uint8))
    N = Image.fromarray((fbm(2048, 7, 4, 16) * 255).astype(np.uint8))
    L.save(pl); O.save(po); N.save(pn)
    return L, O, N

# --------------------------------------------------------------- sprites
def dibujar_soldado(size=512, fondo=None, simbolo=None):
    s = size; im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    circ = Image.new("L", (s, s), 0); ImageDraw.Draw(circ).ellipse((10, 10, s - 10, s - 10), fill=255)
    if fondo is not None:
        bg = fondo.convert("RGB"); r = max(s / bg.width, s / bg.height)
        bg = bg.resize((int(bg.width * r) + 1, int(bg.height * r) + 1), Image.LANCZOS)
        bg = bg.crop(((bg.width - s) // 2, (bg.height - s) // 2, (bg.width - s) // 2 + s, (bg.height - s) // 2 + s))
    else:
        bg = Image.new("RGB", (s, s), (40, 125, 55))
    inner = Image.new("RGBA", (s, s), (0, 0, 0, 0)); inner.paste(bg, (0, 0))
    di = ImageDraw.Draw(inner)
    k = s / 512
    def R(*v): return [x * k for x in v]
    dark = (25, 40, 25, 255)
    # cuerpo
    di.rounded_rectangle(R(120, 330, 392, 560), radius=90 * k, fill=(92, 110, 60, 255), outline=dark, width=int(10 * k))
    di.rectangle(R(185, 345, 327, 520), fill=(70, 85, 45, 255), outline=dark, width=int(8 * k))
    di.rectangle(R(200, 395, 245, 440), fill=(60, 72, 38, 255), outline=dark, width=int(6 * k))
    di.rectangle(R(267, 395, 312, 440), fill=(60, 72, 38, 255), outline=dark, width=int(6 * k))
    # cuello y cara
    di.rectangle(R(225, 300, 287, 350), fill=(230, 185, 150, 255), outline=dark, width=int(8 * k))
    di.ellipse(R(180, 175, 332, 330), fill=(240, 200, 165, 255), outline=dark, width=int(10 * k))
    # casco
    di.pieslice(R(165, 120, 347, 300), 180, 360, fill=(78, 95, 50, 255), outline=dark, width=int(10 * k))
    di.rounded_rectangle(R(150, 200, 362, 228), radius=12 * k, fill=(66, 80, 42, 255), outline=dark, width=int(8 * k))
    # ojos
    di.ellipse(R(222, 250, 238, 266), fill=dark); di.ellipse(R(274, 250, 290, 266), fill=dark)
    if simbolo:
        ov = Image.new("RGBA", (s, s), (255, 255, 255, 0))
        ImageDraw.Draw(ov).ellipse((10, 10, s - 10, s - 10), fill=(255, 255, 255, 90))
        inner = Image.alpha_composite(inner, ov)
        f = ImageFont.truetype(os.path.join(ASSETS, "fonts", "Anton-Regular.ttf"), int(300 * k))
        ImageDraw.Draw(inner).text((s / 2, s / 2 - 10 * k), simbolo, font=f, anchor="mm", fill=(255, 255, 255, 255),
                                   stroke_width=int(14 * k), stroke_fill=(20, 30, 20, 255))
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0)); out.paste(inner, (0, 0), circ)
    ImageDraw.Draw(out).ellipse((10, 10, s - 10, s - 10), outline=(20, 35, 20, 255), width=int(14 * k))
    sh = Image.new("RGBA", (s + 40, s + 40), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((24, 34, s + 16, s + 26), fill=(0, 0, 0, 110))
    sh = sh.filter(ImageFilter.GaussianBlur(10 * k))
    sh.alpha_composite(out, (20, 20))
    return sh

def bandera(iso2, width=1200):
    svg = fetch(f"https://raw.githubusercontent.com/lipis/flag-icons/main/flags/4x3/{iso2}.svg",
                os.path.join(CACHE, "flags", f"{iso2}.svg"))
    return Image.open(svg_png(svg, os.path.join(CACHE, "flags", f"{iso2}_{width}.png"), width)).convert("RGB")

def emoji(nombre, size=256):
    cp = EMOJIS.get(norm(nombre), nombre)
    svg = fetch(f"https://raw.githubusercontent.com/jdecked/twemoji/main/assets/svg/{cp}.svg",
                os.path.join(CACHE, "emoji", f"{cp}.svg"))
    im = Image.open(svg_png(svg, os.path.join(CACHE, "emoji", f"{cp}_{size}.png"), size)).convert("RGBA")
    pad = Image.new("RGBA", (size + 40, size + 40), (0, 0, 0, 0))
    a = im.split()[3].filter(ImageFilter.GaussianBlur(6))
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0)); shadow.putalpha(a.point(lambda v: v * 0.45))
    pad.alpha_composite(shadow, (20, 28)); pad.alpha_composite(im, (20, 20))
    return pad

# --------------------------------------------------------------- voz
def sintetizar(texto, modelo, velocidad, ruta):
    if not os.path.exists(ruta):
        subprocess.run([sys.executable, "-m", "piper", "-m", modelo, "--length-scale", str(velocidad),
                        "-f", ruta], input=texto.encode("utf-8"), check=True, capture_output=True)
    with wave.open(ruta) as w:
        sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16)
    # quitar silencios: los del principio/final y acortar los internos a 0,12 s máx.
    n = int(0.02 * sr); m = len(a) // n
    if m == 0: return a, sr
    loud = np.abs(a[:m * n]).reshape(m, n).max(1) > 500
    keep, run = [], 0
    for i, l in enumerate(loud):
        run = 0 if l else run + 1
        keep.append(l or run <= 6)
    idx = np.where(loud)[0]
    if not len(idx): return a, sr
    blocks = [a[i * n:(i + 1) * n] for i in range(max(0, idx[0] - 1), min(m, idx[-1] + 3)) if keep[i]]
    return np.concatenate(blocks), sr

# --------------------------------------------------------------- guion -> línea de tiempo
def trocear(texto):
    """Divide el texto en bloques de subtítulos de 1-3 palabras. *palabra* = roja."""
    words = []
    for tok in texto.split():
        rojo = "*" in tok
        words.append((tok.replace("*", ""), rojo))
    chunks, cur = [], []
    for w, r in words:
        cur.append((w, r))
        chars = sum(len(x[0]) for x in cur)
        if re.search(r"[.,;:!?]$", w) or len(cur) >= 3 or chars >= 11:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    return chunks

class Guion:
    def __init__(self, path, geo, fps):
        self.cfg = yaml.safe_load(open(path, encoding="utf-8"))
        self.geo, self.fps = geo, fps
        cfg = self.cfg; voz = cfg.get("voz") or {}
        self.con_voz = voz is True or (isinstance(voz, dict) and bool(voz) and voz.get("activar", True))
        if voz is True: voz = {}
        ritmo = float(cfg.get("ritmo", 2.6))  # palabras por segundo sin voz (el original va a ~2,6)
        if self.con_voz:
            modelo = os.path.join(ROOT, voz.get("modelo", "assets/voz/es-carlfm-x-low.onnx"))
            vel = float(voz.get("velocidad", 0.8))
            wavdir = os.path.join(CACHE, "voz"); os.makedirs(wavdir, exist_ok=True)
            sr = json.load(open(modelo + ".json"))["audio"]["sample_rate"]
        else:
            sr = 16000
        audio, t = [], 0.0
        self.inicios = []
        self.escenas_t = []
        self.eventos, self.camaras, self.subs = [], [], []
        ini = cfg.get("inicio", {"centro": [0, 20], "zoom": 1.0})
        self.cam0 = self._cam_target(ini)
        for i, esc in enumerate(cfg["escenas"]):
            texto = esc.get("texto", "")
            self.inicios.append(t)
            if "duracion" in esc:
                dur = float(esc["duracion"]); a = None
            elif not texto.strip():
                dur = float(esc.get("pausa", 1.0)); a = None
            elif self.con_voz:
                limpio = texto.replace("*", "")
                key = hashlib.md5(f"{limpio}|{modelo}|{vel}".encode()).hexdigest()[:16]
                a, sr = sintetizar(limpio, modelo, vel, os.path.join(wavdir, f"{key}.wav"))
                dur = len(a) / sr
            else:
                a = None; dur = len(texto.split()) / ritmo + 0.15
            dur = max(dur, float(esc.get("duracion_min", 0)))
            if a is None: a = np.zeros(int(dur * sr), np.int16)
            elif len(a) / sr < dur: a = np.concatenate([a, np.zeros(int((dur - len(a) / sr) * sr), np.int16)])
            audio.append(a)
            self.escenas_t.append((t, t + dur, texto.replace("*", "")))
            if texto.strip():
                chunks = trocear(texto); wts = [sum(len(w) for w, _ in c) + 3 for c in chunks]
                acc = t
                for c, wt in zip(chunks, wts):
                    d = dur * wt / sum(wts); self.subs.append((acc, acc + d, c)); acc += d
            cam = esc.get("camara")
            if cam:
                tgt = self._cam_target(cam)
                self.camaras.append((t + float(cam.get("en", 0)), float(cam.get("dur", min(1.0, max(0.4, dur * 0.8)))), tgt))
            for ac in esc.get("acciones", []) or []:
                self.eventos.append(self._evento(ac, t))
            t += dur
        self.duracion = t + float(cfg.get("final", 0.6))
        self.audio = np.concatenate(audio + [np.zeros(int(sr * float(cfg.get("final", 0.6))), np.int16)])
        self.sr = sr
        self._post()
        self._cam_build()

    def _cam_target(self, cam):
        if "encuadrar" in cam:
            codes = self.geo.resolve(cam["encuadrar"])
            x0, y0, x1, y1 = self.geo.bbox(codes)
            m = float(cam.get("margen", 1.35))
            z = min(1 / ((x1 - x0) * m), (H / W) * 0.62 / ((y1 - y0) * m))
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            cy += (H * 0.06) / (W * z)  # deja sitio al subtítulo
            return (cx, cy, z)
        cx, cy = self.geo.punto(cam.get("centro", [0, 20]))
        return (cx, cy, float(cam.get("zoom", 4)))

    def _evento(self, ac, t):
        e = dict(ac); e["tipo"] = norm(ac["tipo"]); e["t0"] = t + float(ac.get("en", 0))
        tp = e["tipo"]; g = self.geo
        defaults = {"fronteras": 1.0, "rellenar": 1.4, "bandera": 0.4, "contorno": 0.8, "ficha": 0.35,
                    "mover": 1.0, "quitar": 0.3, "emoji": 0.35, "linea": 0.9}
        e["dur"] = float(ac.get("dur", defaults.get(tp, 0.5)))
        if tp in ("fronteras", "rellenar", "bandera", "contorno"):
            e["codes"] = g.resolve(ac["paises"] if "paises" in ac else ac["pais"])
        if tp == "fronteras": e["lineas"] = g.fronteras_internas(e["codes"])
        if tp == "contorno":
            e["lineas"] = g.contorno(e["codes"]); e["visible"] = float(ac.get("visible", 1.5))
        if tp == "rellenar":
            c = ac.get("color", "verde")
            e["rgb"] = tuple(COLORES.get(norm(c), None) or tuple(int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)))
            e["origen"] = g.punto(ac["desde"]) if "desde" in ac else g.punto(e["codes"])
            ox, oy = e["origen"]
            pts = np.concatenate([g.c[c]["mainring"] for c in e["codes"]])
            e["R"] = float(np.hypot(pts[:, 0] - ox, pts[:, 1] - oy).max()) + 1e-9
        if tp == "bandera":
            code = e["codes"][0]
            iso = ac.get("bandera", g.c[code]["iso2"])
            e["flag"] = bandera(iso); e["main"] = g.c[code]["main"]
        if tp in ("ficha", "emoji"):
            e["pos"] = g.punto(ac["en_lugar"] if "en_lugar" in ac else ac["lugar"])
        if tp == "mover": e["pos"] = g.punto(ac["lugar"])
        if tp == "linea":
            e["a"] = g.punto(ac["desde"]); e["b"] = g.punto(ac["hasta"]); e["visible"] = float(ac.get("visible", 2.0))
            c = ac.get("color", "verde_linea")
            e["rgb"] = VERDE_LINEA if c == "verde_linea" else (ROJO_LINEA if norm(c) == "rojo" else COLORES.get(norm(c), VERDE_LINEA))
        if tp == "emoji":
            e["sprite"] = emoji(ac["emoji"]); e["visible"] = float(ac.get("visible", 2.0))
            e["crecer"] = float(ac.get("crecer", 1.0)); e["tam"] = float(ac.get("tamano", 130))
        return e

    def _post(self):
        ev = sorted(self.eventos, key=lambda e: e["t0"]); self.eventos = ev
        for e in ev:
            if e["tipo"] == "fronteras":
                e["fade"] = None
                for f in ev:
                    if f["tipo"] in ("rellenar", "bandera") and f["t0"] >= e["t0"] and set(f["codes"]) & set(e["codes"]):
                        e["fade"] = (f["t0"] + f["dur"] * 0.2, max(0.3, f["dur"] * 0.8)); break
        # fichas: construir pistas (posición, sprite) por id
        self.fichas = {}
        for e in ev:
            tp = e["tipo"]
            if tp == "ficha":
                fid = e.get("id", f"f{len(self.fichas)}")
                f = self.fichas.get(fid)
                iso = e.get("bandera")
                if iso and len(iso) != 2: iso = self.geo.c[self.geo.resolve(iso)[0]]["iso2"]
                spr = dibujar_soldado(256, bandera(iso, 600) if iso else None, e.get("simbolo"))
                if f is None:
                    self.fichas[fid] = f = dict(t_in=e["t0"], tam=float(e.get("tamano", 95)), moves=[], sprites=[(e["t0"], spr)],
                                                pos0=e["pos"], t_out=None)
                else:
                    f["sprites"].append((e["t0"], spr))
            elif tp == "mover":
                self.fichas[e["id"]]["moves"].append((e["t0"], e["dur"], e["pos"]))
            elif tp == "quitar":
                self.fichas[e["id"]]["t_out"] = (e["t0"], e["dur"])

    def _cam_build(self):
        keys = sorted(self.camaras, key=lambda k: k[0])
        self.ck = []; prev, prev_end = self.cam0, 0.0
        for t0, dur, tgt in keys:
            frm = self._drift(prev, t0 - prev_end)
            self.ck.append((t0, dur, frm, tgt)); prev, prev_end = tgt, t0 + dur

    @staticmethod
    def _clamp(c):
        x, y, z = c; z = max(z, 1920 / 1080 * 1.02)
        half = (1920 / 1080) / (2 * z)
        return (x, min(max(y, half), 1 - half), z)

    @staticmethod
    def _drift(s, dt):
        return (s[0], s[1], s[2] * (1 + 0.018 * min(max(dt, 0), 12)))

    def camara(self, t):
        cur = None
        for k in self.ck:
            if k[0] <= t: cur = k
        if cur is None: return self._clamp(self._drift(self.cam0, t))
        t0, dur, a, b = cur
        if t >= t0 + dur: return self._clamp(self._drift(b, t - t0 - dur))
        p = ease((t - t0) / dur)
        x = a[0] + (b[0] - a[0]) * p; y = a[1] + (b[1] - a[1]) * p
        z = math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * p)
        dist = math.hypot(b[0] - a[0], b[1] - a[1]) * min(a[2], b[2])  # en anchos de pantalla
        dip = min(0.5, max(0.0, (dist - 1.2) / 5))
        z /= 1 + dip * math.sin(math.pi * p)
        return self._clamp((x, y, z))

# --------------------------------------------------------------- render
W, H, RS = 1080, 1920, 1.0
G = None  # estado global para los procesos

def setup_global(geo, guion, tex, escala):
    global G, W, H, RS
    RS = escala; W, H = int(1080 * escala) // 2 * 2, int(1920 * escala) // 2 * 2
    L, O, N = tex
    font = ImageFont.truetype(os.path.join(ASSETS, "fonts", "Anton-Regular.ttf"), int(70 * RS))
    try:
        credit = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf", int(22 * RS))
    except OSError:
        credit = ImageFont.load_default()
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.hypot((xx - W / 2) / (W * 0.75), (yy - H / 2) / (H * 0.75))
    vig = Image.fromarray((np.clip(1 - 0.35 * r ** 2.2, 0, 1) * 255).astype(np.uint8))
    G = dict(geo=geo, g=guion, L=L, O=O, N=N, Narr=np.asarray(N, np.float32) / 255, font=font, credit=credit, vig=vig, subs_cache={})

def view(cam):
    cx, cy, z = cam; S = W * z
    return cx - W / (2 * S), cy - H / (2 * S), S

def draw_rings_mask(rings, vx0, vy0, S, ss=2):
    m = Image.new("L", (W * ss, H * ss), 0); d = ImageDraw.Draw(m)
    wx1, wy1 = vx0 + W / S, vy0 + H / S
    for r, hole, bb in rings:
        if bb[2] < vx0 or bb[0] > wx1 or bb[3] < vy0 or bb[1] > wy1: continue
        if (bb[2] - bb[0]) * S < 0.6 and (bb[3] - bb[1]) * S < 0.6: continue
        pts = ((r - (vx0, vy0)) * (S * ss)).ravel().tolist()
        if len(pts) >= 6: d.polygon(pts, fill=0 if hole else 255)
    return m.reduce(ss) if ss > 1 else m

def country_rings(codes):
    out = []
    for c in codes:
        for part in G["geo"].c[c]["parts"]:
            for i, r in enumerate(part):
                out.append((r, i > 0, (r[:, 0].min(), r[:, 1].min(), r[:, 0].max(), r[:, 1].max())))
    return out

_ring_cache = {}
def rings_for(codes):
    k = tuple(codes)
    if k not in _ring_cache: _ring_cache[k] = country_rings(codes)
    return _ring_cache[k]

def sample(img, vx0, vy0, S, box, size):
    n = img.width
    x0, y0, x1, y1 = box
    ext = ((vx0 + x0 / S) * n, (vy0 + y0 / S) * n, (vx0 + x1 / S) * n, (vy0 + y1 / S) * n)
    return img.transform(size, Image.EXTENT, ext, Image.BILINEAR)

def sombra(frame, mask, bb, alpha=0.4, off=4, blur=6):
    x0, y0, x1, y1 = bb; pad = int(blur * 3 * RS) + off
    X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
    m = mask.crop((X0, Y0 - int(off * RS), X1, Y1 - int(off * RS))).filter(ImageFilter.GaussianBlur(blur * RS))
    m = m.point(lambda v: int(v * alpha))
    frame.paste((0, 0, 0), (X0, Y0, X1, Y1), m)

def glow_lines(frame, lines, frac, alpha, rgb, vx0, vy0, S, width=4.5):
    if alpha <= 0.01 or frac <= 0: return
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    wx1, wy1 = vx0 + W / S, vy0 + H / S
    for ln in lines:
        if ln[:, 0].max() < vx0 or ln[:, 0].min() > wx1 or ln[:, 1].max() < vy0 or ln[:, 1].min() > wy1: continue
        n = max(2, int(len(ln) * frac))
        pts = ((ln[:n] - (vx0, vy0)) * S).ravel().tolist()
        d.line(pts, fill=255, width=max(1, int(width * RS)), joint="curve")
    bb = m.getbbox()
    if not bb: return
    glow = m.filter(ImageFilter.GaussianBlur(7 * RS)).point(lambda v: min(255, int(v * 2.2 * alpha)))
    frame.paste(rgb, (0, 0), glow)
    frame.paste(tuple(min(255, c + 60) for c in rgb), (0, 0), m.point(lambda v: int(v * alpha)))

def reveal_mask(e, t, vx0, vy0, S, bb):
    q = min(1.0, max(0.0, (t - e["t0"]) / e["dur"]))
    p = (1 - (1 - q) ** 2) * 1.08          # ease-out: empieza ya y frena al final
    x0, y0, x1, y1 = bb
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    ox, oy = e["origen"]; R = e["R"]
    u = (vx0 + xs / S - ox) / R; v = (vy0 + ys / S - oy) / R
    dist = np.hypot(u, v)
    N = G["Narr"]; n = N.shape[0]
    def g(k, off):
        return N[((v * k + off) * n).astype(np.int64) % n, ((u * k + off) * n).astype(np.int64) % n]
    nz = 0.6 * g(0.6, 0.3) + 0.4 * g(2.2, 0.7)
    val = 0.8 * dist + 0.28 * nz
    a = np.clip((p - val) / 0.02, 0, 1)
    return Image.fromarray((a * 255).astype(np.uint8))

def render(t):
    g = G["g"]; geo = G["geo"]
    cam = g.camara(t); vx0, vy0, S = view(cam)
    full = (0, 0, W, H)
    frame = Image.composite(sample(G["L"], vx0, vy0, S, full, (W, H)),
                            sample(G["O"], vx0, vy0, S, full, (W, H)),
                            draw_rings_mask(geo.rings, vx0, vy0, S))
    for e in g.eventos:
        if e["t0"] > t: break
        tp = e["tipo"]
        if tp == "rellenar" or tp == "bandera":
            m = draw_rings_mask(rings_for(e["codes"]), vx0, vy0, S)
            bb = m.getbbox()
            if not bb: continue
            if tp == "rellenar" and t < e["t0"] + e["dur"]:
                rm = reveal_mask(e, t, vx0, vy0, S, bb)
                sub = ImageChops.multiply(m.crop(bb), rm); m = Image.new("L", (W, H), 0); m.paste(sub, bb)
            if tp == "bandera" and t < e["t0"] + e["dur"]:
                a = ease((t - e["t0"]) / e["dur"]); m = m.point(lambda v: int(v * a))
            sombra(frame, m, bb, alpha=0.45 if tp == "bandera" else 0.3)
            if tp == "rellenar":
                frame.paste(e["rgb"], (0, 0), m.filter(ImageFilter.GaussianBlur(0.8 * RS)))
            else:
                mx0, my0, mx1, my1 = e["main"]
                fx0, fy0 = (mx0 - vx0) * S, (my0 - vy0) * S
                fw, fh = max(2.0, (mx1 - mx0) * S), max(2.0, (my1 - my0) * S)
                fl = e["flag"]; r = max(fw / fl.width, fh / fl.height)
                nw, nh = int(fl.width * r) + 2, int(fl.height * r) + 2
                canvas = fl.resize((bb[2] - bb[0], bb[3] - bb[1]), Image.BILINEAR)  # islas lejanas: bandera estirada
                ox = int(fx0 + fw / 2 - nw / 2) - bb[0]; oy = int(fy0 + fh / 2 - nh / 2) - bb[1]
                # sólo redimensionar la parte visible
                cx0, cy0 = max(0, -ox), max(0, -oy)
                cx1, cy1 = min(nw, canvas.width - ox), min(nh, canvas.height - oy)
                if cx1 > cx0 and cy1 > cy0:
                    part = fl.resize((cx1 - cx0, cy1 - cy0), Image.BILINEAR,
                                     box=(cx0 / r, cy0 / r, min(fl.width, cx1 / r), min(fl.height, cy1 / r)))
                    canvas.paste(part, (ox + cx0, oy + cy0))
                frame.paste(canvas, bb[:2], m.crop(bb))
        elif tp == "fronteras":
            frac = ease((t - e["t0"]) / e["dur"]); alpha = 1.0
            if e["fade"]:
                alpha = 1 - ease((t - e["fade"][0]) / e["fade"][1])
            glow_lines(frame, e["lineas"], frac, alpha, ROJO_LINEA, vx0, vy0, S, 4)
        elif tp == "contorno":
            frac = ease((t - e["t0"]) / e["dur"])
            alpha = 1 - ease((t - e["t0"] - e["dur"] - e["visible"]) / 0.35)
            glow_lines(frame, e["lineas"], frac, alpha, ROJO_LINEA, vx0, vy0, S, 6)
        elif tp == "linea":
            frac = ease((t - e["t0"]) / e["dur"])
            alpha = 1 - ease((t - e["t0"] - e["dur"] - e["visible"]) / 0.35)
            a, b = np.array(e["a"]), np.array(e["b"]); dvec = b - a
            perp = np.array([dvec[1], -dvec[0]]); perp = perp if perp[1] < 0 else -perp
            ctrl = (a + b) / 2 + perp * 0.25
            s = np.linspace(0, 1, 80)[:, None]
            curve = (1 - s) ** 2 * a + 2 * (1 - s) * s * ctrl + s ** 2 * b
            glow_lines(frame, [curve], frac, alpha, e["rgb"], vx0, vy0, S, 6)
    # fichas
    for fid, f in g.fichas.items():
        if t < f["t_in"]: continue
        pos = np.array(f["pos0"])
        for t0, dur, p in f["moves"]:
            if t >= t0:
                q = ease((t - t0) / dur); pos = pos + (np.array(p) - pos) * q
        sc = ease_out_back((t - f["t_in"]) / 0.35)
        if f["t_out"]:
            to, du = f["t_out"]
            if t > to + du: continue
            if t > to: sc *= 1 - ease((t - to) / du)
        spr = [s for t0, s in f["sprites"] if t0 <= t][-1]
        zr = min(2.2, max(0.55, (cam[2] / 4.0) ** 0.35))
        size = int(f["tam"] * RS * zr * sc)
        if size < 4: continue
        im = spr.resize((size, size), Image.LANCZOS)
        px, py = (pos[0] - vx0) * S, (pos[1] - vy0) * S
        frame.paste(im, (int(px - size / 2), int(py - size / 2)), im)
    for e in g.eventos:
        if e["t0"] > t: break
        if e["tipo"] != "emoji": continue
        tin = t - e["t0"]; end = e["dur"] + e["visible"]
        if tin > end + 0.3: continue
        sc = ease_out_back(tin / e["dur"]) * (1 + (e["crecer"] - 1) * ease(tin / max(0.01, end)))
        if tin > end: sc *= 1 - ease((tin - end) / 0.3)
        size = int(e["tam"] * RS * sc)
        if size < 4: continue
        im = e["sprite"].resize((size, size), Image.LANCZOS).rotate(6 * math.sin(tin * 7), Image.BICUBIC)
        px, py = (e["pos"][0] - vx0) * S, (e["pos"][1] - vy0) * S
        frame.paste(im, (int(px - size / 2), int(py - size / 2)), im)
    frame = Image.composite(frame, Image.new("RGB", (W, H), (10, 20, 35)), G["vig"])
    d = ImageDraw.Draw(frame)
    d.text((int(20 * RS), H - int(40 * RS)), "Natural Earth", font=G["credit"], fill=(70, 80, 90))
    for a, b, chunk in g.subs:
        if a <= t < b:
            frame.paste(*subtitulo(chunk)); break
    return frame

def subtitulo(chunk):
    key = tuple(chunk)
    if key in G["subs_cache"]: return G["subs_cache"][key]
    f = G["font"]; sp = f.getlength(" ")
    words = [(w.upper(), r) for w, r in chunk]
    widths = [f.getlength(w) for w, _ in words]
    tw = sum(widths) + sp * (len(words) - 1)
    pad = int(30 * RS); h = int(f.size * 1.5)
    im = Image.new("RGBA", (int(tw) + pad * 2, h + pad * 2), (0, 0, 0, 0))
    sh = Image.new("L", im.size, 0); ds = ImageDraw.Draw(sh); d = ImageDraw.Draw(im)
    x = pad
    for (w, r), wd in zip(words, widths):
        ds.text((x, pad + int(5 * RS)), w, font=f, fill=200)
        x += wd + sp
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0)); shadow.putalpha(sh.filter(ImageFilter.GaussianBlur(5 * RS)))
    im = Image.alpha_composite(shadow, im); d = ImageDraw.Draw(im)
    x = pad
    for (w, r), wd in zip(words, widths):
        d.text((x, pad), w, font=f, fill=ROJO_TXT if r else (255, 255, 255),
               stroke_width=max(1, int(1.5 * RS)), stroke_fill=(40, 10, 10) if r else (60, 60, 60))
        x += wd + sp
    pos = (W // 2 - im.width // 2, int(H * 0.715) - im.height // 2)
    G["subs_cache"][key] = (im, pos, im)
    return G["subs_cache"][key]

def _work(i):
    return render(i / G["fps"]).tobytes()

def _ts(t, srt=True):
    h, r = divmod(t, 3600); m, sec = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{sec:06.3f}".replace(".", ",") if srt else f"{int(m)}:{sec:05.2f}"

def escribir_tiempos(g, salida):
    """Guarda los subtítulos (.srt) y un guion de locución con los tiempos de cada frase."""
    base = os.path.splitext(salida)[0]
    with open(base + ".srt", "w", encoding="utf-8") as f:
        for i, (a, b, c) in enumerate(g.subs, 1):
            f.write(f"{i}\n{_ts(a)} --> {_ts(b)}\n{' '.join(w for w, _ in c).upper()}\n\n")
    with open(base + "_locucion.txt", "w", encoding="utf-8") as f:
        f.write(f"Guion de locución: lee cada frase en su hueco. Duración total: {g.duracion:.1f} s\n\n")
        for a, b, txt in g.escenas_t:
            if txt.strip(): f.write(f"[{_ts(a, False)} - {_ts(b, False)}]  ({b - a:.1f} s)  {txt}\n")
    print("Tiempos guardados en", base + ".srt", "y", base + "_locucion.txt", flush=True)

# --------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("guion"); ap.add_argument("-o", "--salida", default="salida.mp4")
    ap.add_argument("--rapido", action="store_true", help="mitad de resolución y 15 fps")
    ap.add_argument("--fotograma", help="segundo(s) a renderizar como imagen, p. ej. 3.5 o 1,2,3 (hoja de contacto)")
    ap.add_argument("--procesos", type=int, default=os.cpu_count())
    args = ap.parse_args()
    escala, fps = (0.5, 15) if args.rapido else (1.0, 30)
    geo = Geo(); tex = texturas(geo)
    print("Preparando guion...", flush=True)
    g = Guion(args.guion, geo, fps)
    print(f"Duración: {g.duracion:.1f} s | escenas empiezan en:",
          ", ".join(f"{a:.1f}" for a in g.inicios), flush=True)
    setup_global(geo, g, tex, escala); G["fps"] = fps
    if args.fotograma is not None:
        ts = [float(v) for v in args.fotograma.split(",")]
        if len(ts) == 1:
            render(ts[0]).save(args.salida)
        else:
            tw, th = W // 4, H // 4; cols = min(6, len(ts)); rows = (len(ts) + cols - 1) // cols
            sheet = Image.new("RGB", (tw * cols, th * rows))
            for i, tt in enumerate(ts):
                im = render(tt).resize((tw, th), Image.LANCZOS)
                ImageDraw.Draw(im).text((6, 6), f"{tt:.1f}s", fill=(255, 255, 0))
                sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
            sheet.save(args.salida)
        print("Guardado", args.salida); return
    escribir_tiempos(g, args.salida)
    n = int(g.duracion * fps)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
    musica = g.cfg.get("musica")
    ruta_m = musica and os.path.join(os.path.dirname(os.path.abspath(args.guion)), musica)
    vol = float(g.cfg.get("volumen_musica", 0.12))
    if g.con_voz:
        tmp_wav = os.path.join(CACHE, "_audio.wav")
        with wave.open(tmp_wav, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(g.sr); w.writeframes(g.audio.tobytes())
        cmd += ["-i", tmp_wav]
        if musica:
            cmd += ["-stream_loop", "-1", "-i", ruta_m]
            af = f"[2:a]volume={vol}[m];[1:a][m]amix=inputs=2:duration=first,loudnorm=I=-14:LRA=3:TP=-1.5[a]"
        else:
            af = "[1:a]loudnorm=I=-14:LRA=3:TP=-1.5[a]"
        cmd += ["-filter_complex", af, "-map", "0:v", "-map", "[a]"]
    elif musica:
        cmd += ["-stream_loop", "-1", "-i", ruta_m, "-filter_complex", f"[1:a]volume={vol}[a]", "-map", "0:v", "-map", "[a]"]
    else:
        cmd += ["-an"]
    if g.con_voz or musica:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-t", f"{g.duracion:.3f}",
            "-movflags", "+faststart", args.salida]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    print(f"Renderizando {n} fotogramas ({W}x{H} @ {fps} fps, {g.duracion:.1f} s)...", flush=True)
    with Pool(args.procesos) as pool:
        for i, buf in enumerate(pool.imap(_work, range(n), chunksize=4)):
            ff.stdin.write(buf)
            if i % (fps * 2) == 0: print(f"  {i}/{n}", flush=True)
    ff.stdin.close(); ff.wait()
    print("Listo:", args.salida)

if __name__ == "__main__":
    main()
