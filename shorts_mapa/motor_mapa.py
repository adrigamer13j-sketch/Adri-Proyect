"""motor_mapa · formato «mapa vivo» de los Shorts de Historia de España (versión para la nube).

Imita el estilo de motor_geo (PC): satélite en color al principio y al final, relieve gris en las
épocas antiguas, zonas que se pintan creciendo, cámara que vuela, año grande arriba, rótulos amarillos,
etiquetas en pastilla, chinchetas, fotos con pie, flechas, arcos, chispas y ondas.

Uso típico (ver S22_loteria_navidad/anim.py):
    M = Mundo(ext=(lon0, lon1, lat0, lat1))
    capa = M.capa("x"); capa.paises(["ESP"]); capa.pintar(t, "ESP", ROJO, 0.8, "crece", (lon, lat))
    V = Video(M, Camara([...]), G); V.add(Rotulo(...), ...); render(V, "salida.mp4")
"""
import json
import math
import os
import re
import subprocess
import sys
import unicodedata
from multiprocessing import Process

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(AQUI, "assets")
CACHE = os.path.join(ASSETS, "cache")
os.makedirs(CACHE, exist_ok=True)
W, H, FPS = 1080, 1920, 30

FUENTE = os.path.join(ASSETS, "fonts", "Montserrat-Black.ttf")
FUENTE_XB = os.path.join(ASSETS, "fonts", "Montserrat-ExtraBold.ttf")
BLUEMARBLE = os.path.join(CACHE, "bluemarble_21600.jpg")
URL_BLUEMARBLE = ("https://raw.githubusercontent.com/stdcout1/airline3d/7d261a4066f8600d808fbe274d6234267619015f/"
                  "airports/world.topo.bathy.200412.3x21600x10800.jpg")

# colores (como en motor_geo)
ROJO = (205, 30, 35)
AMARILLO = (255, 214, 10)
AMAR = (235, 190, 30)
BLANCO = (255, 255, 255)
VERDE = (30, 130, 60)
AZUL = (40, 80, 200)
MORADO = (130, 60, 170)
NARANJA = (240, 130, 30)
OCRE = (205, 160, 90)
CIAN = (60, 190, 210)
ORO = (225, 160, 30)
NEGRO = (0, 0, 0)


# ------------------------------------------------------------------ utilidades
def ease(p):
    p = min(1.0, max(0.0, p))
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def ease_out(p):
    p = min(1.0, max(0.0, p))
    return 1 - (1 - p) ** 3


def ease_back(p):
    p = min(1.0, max(0.0, p))
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2


def norm(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def fuente(tam, xb=False):
    return ImageFont.truetype(FUENTE_XB if xb else FUENTE, int(tam))


def ruido(h, w, seed=3, base=6, oct=5):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32)
    amp = tot = 0.0
    amp = 1.0
    for o in range(oct):
        gh, gw = max(2, int(base * 2 ** o * h / max(h, w))), max(2, int(base * 2 ** o * w / max(h, w)))
        r = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        acc += np.asarray(r, np.float32) / 255 * amp
        tot += amp
        amp *= 0.5
    acc /= tot
    acc -= acc.min()
    return acc / max(1e-6, acc.max())


# ------------------------------------------------------------------ guion y tiempos
class Guion:
    """Reparte el texto en el tiempo. Sin voz estima el ritmo (palabras por minuto)."""

    def __init__(self, texto, voz=None, ppm=150, inicio=0.35):
        self.texto = texto
        self.palabras = texto.split()
        if voz and os.path.exists(voz + ".palabras.json"):
            d = json.load(open(voz + ".palabras.json", encoding="utf-8"))
            self.tiempos = [(w, a) for w, a, b in d["palabras"]]
            self.dur = d["dur"] + 0.6
        else:
            pesos = []
            for w in self.palabras:
                letras = len(re.sub(r"\W", "", w))
                p = 0.55 + 0.11 * letras
                if re.search(r"\d", w):
                    p += 0.25 * len(re.sub(r"\D", "", w))
                pausa = 0.0
                if w.endswith((".", "?", "!", "…")):
                    pausa = 0.45
                elif w.endswith((":", ";")):
                    pausa = 0.3
                elif w.endswith(","):
                    pausa = 0.18
                pesos.append((p, pausa))
            base = sum(p for p, _ in pesos)
            hablar = len(self.palabras) / ppm * 60 - sum(pa for _, pa in pesos)
            k = hablar / base
            t = inicio
            self.tiempos = []
            for w, (p, pa) in zip(self.palabras, pesos):
                self.tiempos.append((w, t))
                t += p * k + pa
            self.dur = t + 0.8
        self._n = [norm(re.sub(r"[^\w\s]", "", w)) for w, _ in self.tiempos]
        self._ult = 0

    def t(self, frase):
        q = [norm(re.sub(r"[^\w\s]", "", w)) for w in frase.split()]
        q = [x for x in q if x]
        for desde in (self._ult, 0):
            for i in range(desde, len(self._n) - len(q) + 1):
                if self._n[i:i + len(q)] == q:
                    self._ult = i
                    return self.tiempos[i][1]
        raise ValueError(f"Frase no encontrada en el guion: {frase!r}")


# ------------------------------------------------------------------ mundo y capas
class Mundo:
    def __init__(self, ext=(-30, 30, 14, 64), px=100):
        self.lon0, self.lon1, self.lat0, self.lat1 = ext
        self.k = px
        self.cx = math.cos(math.radians((self.lat0 + self.lat1) / 2))
        self.w = int((self.lon1 - self.lon0) * px * self.cx)
        self.h = int((self.lat1 - self.lat0) * px)
        self.capas = []
        self._paises = None
        self._base()

    def gx(self, lon):
        return (lon - self.lon0) * self.k * self.cx

    def gy(self, lat):
        return (self.lat1 - lat) * self.k

    # --- mapas base (color y gris), con caché
    def _base(self):
        clave = f"{self.lon0}_{self.lon1}_{self.lat0}_{self.lat1}_{self.k}"
        rc, rg, rt, rl = (os.path.join(CACHE, f"{n}_{clave}.png") for n in ("color4", "antiguo4", "tierra", "lum"))
        if not all(os.path.exists(r) for r in (rc, rg, rt, rl)):
            if not os.path.exists(BLUEMARBLE):
                subprocess.run(["curl", "-sfL", "-m", "600", "-o", BLUEMARBLE, URL_BLUEMARBLE], check=True)
            Image.MAX_IMAGE_PIXELS = None
            bm = Image.open(BLUEMARBLE)
            s = bm.width / 360.0
            caja = (int((self.lon0 + 180) * s), int((90 - self.lat1) * s), int((self.lon1 + 180) * s),
                    int((90 - self.lat0) * s))
            col = bm.crop(caja).resize((self.w, self.h), Image.LANCZOS)
            tierra = self._mascara_tierra()
            a = np.asarray(col, np.float32) / 255
            # nieve y zonas muy claras: se bajan para que el mapa no tenga tanto blanco
            lum0 = a.mean(2, keepdims=True)
            a = np.where(lum0 > 0.5, a * (0.5 + (lum0 - 0.5) * 0.22) / np.maximum(lum0, 1e-3), a)
            # color realista: algo más de saturación y contraste, mar azul profundo
            g = a.mean(2, keepdims=True)
            a = np.clip(g + (a - g) * 1.12, 0, 1)
            a = np.clip((a - 0.5) * 1.06 + 0.49, 0, 1)
            Image.fromarray((a * 255).astype(np.uint8)).save(rc)
            # antiguo: el mismo satélite, más apagado y cálido (como un mapa viejo), sin fronteras modernas
            lum = np.asarray(col.convert("L"), np.float32) / 255
            bl = np.asarray(Image.fromarray((lum * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18)),
                            np.float32) / 255
            rel = np.clip(0.80 + (lum - bl) * 3.2 + (lum - 0.35) * 0.18, 0.45, 0.98)
            g = a.mean(2, keepdims=True)
            v = g + (a - g) * 0.55
            v = v * np.array([1.06, 0.98, 0.84], np.float32)[None, None, :] + np.array([0.02, 0.01, 0.0])[None, None, :]
            t3 = (tierra[:, :, None] > 0)
            mar = a * np.array([0.78, 0.86, 0.95], np.float32)[None, None, :]
            ant = np.where(t3, v * 0.95, mar)
            Image.fromarray((np.clip(ant, 0, 1) * 255).astype(np.uint8)).save(rg)
            Image.fromarray(tierra * 255).save(rt)
            Image.fromarray((np.clip(np.where(tierra > 0, rel, 0.8), 0, 1) * 255).astype(np.uint8)).save(rl)
        self.color = np.asarray(Image.open(rc).convert("RGB"))
        self.gris = np.asarray(Image.open(rg).convert("RGB"))
        self.tierra = np.asarray(Image.open(rt).convert("L")) > 127
        self.lum = np.asarray(Image.open(rl).convert("L"), np.float32) / 255
        self.fronteras = self._lineas_fronteras()
        self.ruido = ruido(self.h // 4, self.w // 4, 7)

    def paises_geo(self):
        if self._paises is None:
            d = json.load(open(os.path.join(ASSETS, "geo", "countries.geojson"), encoding="utf-8"))
            self._paises = {}
            for f in d["features"]:
                p = f["properties"]
                g = f["geometry"]
                polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
                self._paises.setdefault(p["ADM0_A3"], []).extend(polys)
                if p.get("ISO_A3") and p["ISO_A3"] != "-99":
                    self._paises.setdefault(p["ISO_A3"], []).extend(polys)
        return self._paises

    def _pts(self, anillo):
        return [(self.gx(x), self.gy(y)) for x, y in anillo]

    def raster(self, polys):
        im = Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(im)
        for poly in polys:
            if len(poly[0]) > 2:
                d.polygon(self._pts(poly[0]), fill=255)
            for hueco in poly[1:]:
                if len(hueco) > 2:
                    d.polygon(self._pts(hueco), fill=0)
        return np.asarray(im) > 127

    def _mascara_tierra(self):
        todos = [p for ps in self.paises_geo().values() for p in ps]
        return self.raster(todos).astype(np.uint8)

    def _lineas_fronteras(self):
        r = os.path.join(CACHE, f"fronteras_{self.lon0}_{self.lon1}_{self.lat0}_{self.lat1}_{self.k}.png")
        if not os.path.exists(r):
            im = Image.new("L", (self.w, self.h), 0)
            d = ImageDraw.Draw(im)
            for polys in self.paises_geo().values():
                for poly in polys:
                    d.line(self._pts(poly[0]), fill=255, width=2)
            im.save(r)
        return np.asarray(Image.open(r), np.float32) / 255

    def capa(self, nombre):
        c = Capa(self, nombre)
        self.capas.append(c)
        return c


class Capa:
    def __init__(self, m, nombre):
        self.m, self.nombre = m, nombre
        self.zonas = {}      # nombre -> máscara bool
        self.eventos = {}    # nombre -> [(t, color|None, dur, modo, origen)]

    def _poner(self, nombre, mask):
        for k in self.zonas:
            self.zonas[k] = self.zonas[k] & ~mask
        self.zonas[nombre] = mask
        self.eventos.setdefault(nombre, [])

    def paises(self, isos, nombre=None):
        geo = self.m.paises_geo()
        if nombre is None:
            for iso in isos:
                self._poner(iso, self.m.raster(geo[iso]) & self.m.tierra)
        else:
            mask = np.zeros((self.m.h, self.m.w), bool)
            for iso in isos:
                mask |= self.m.raster(geo[iso])
            self._poner(nombre, mask & self.m.tierra)

    def geojson(self, ruta, campo="name"):
        nombres = []
        for f in json.load(open(ruta, encoding="utf-8"))["features"]:
            g = f["geometry"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            n = f["properties"][campo]
            self._poner(n, self.m.raster(polys) & self.m.tierra)
            nombres.append(n)
        return nombres

    def poligono(self, nombre, pts, dentro=None, solo_tierra=True):
        mask = self.m.raster([[pts]])
        if solo_tierra:
            mask &= self.m.tierra
        if dentro is not None:
            dentro = [dentro] if isinstance(dentro, str) else dentro
            lim = np.zeros_like(mask)
            for z in dentro:
                lim |= self.zonas[z]
            mask &= lim
        self._poner(nombre, mask)

    def pintar(self, t, zonas, color, dur=0.6, modo="fundido", origen=None):
        zonas = [zonas] if isinstance(zonas, str) else zonas
        for z in zonas:
            self.eventos[z].append((t, color, dur, modo, origen))
            self.eventos[z].sort(key=lambda e: e[0])


# ------------------------------------------------------------------ cámara
class Camara:
    """Fotogramas clave (t, lon, lat, ancho en grados). Vuela con suavizado y se acerca despacio entre saltos."""

    def __init__(self, claves, deriva=0.018):
        self.claves = sorted(claves)
        self.deriva = deriva

    def en(self, t):
        c = self.claves
        if t <= c[0][0]:
            return c[0][1:]
        i = max(j for j in range(len(c)) if c[j][0] <= t)
        _, lon, lat, an = c[i]
        prev = c[i - 1] if i > 0 else c[i]
        sig = c[i + 1][0] if i + 1 < len(c) else t + 99
        dur = min(1.25, max(0.5, (sig - c[i][0]) * 0.6))
        p = ease((t - c[i][0]) / dur) if i > 0 else 1.0
        # posición de partida: donde estaba la cámara justo antes (con su deriva)
        if i > 0:
            plon, plat, pan = self._fin(i - 1)
        else:
            plon, plat, pan = lon, lat, an
        lon_ = plon + (lon - plon) * p
        lat_ = plat + (lat - plat) * p
        la = math.log(pan) + (math.log(an) - math.log(pan)) * p
        dist = math.hypot(lon - plon, lat - plat)
        salto = min(0.9, dist / max(an, pan) * 0.9)
        an_ = math.exp(la) * (1 + salto * math.sin(math.pi * p))
        an_ *= math.exp(-self.deriva * max(0.0, t - c[i][0]))
        return lon_, lat_, an_

    def _fin(self, i):
        t1 = self.claves[i + 1][0] - 1e-4
        return self.en(t1)


# ------------------------------------------------------------------ piezas
class Pieza:
    t0, t1 = 0, 0

    def vivo(self, t):
        return self.t0 - 0.01 <= t <= self.t1 + 0.4

    def ent(self, t, d=0.28):
        return min(1.0, max(0.0, (t - self.t0) / d))

    def sal(self, t, d=0.25):
        return min(1.0, max(0.0, (self.t1 - t) / d + 1)) if t > self.t1 else 1.0


_CACHE_TXT = {}


def texto_img(txt, tam, color, borde=True, xb=False, sombra=True, ancho_max=None):
    clave = (txt, tam, color, borde, xb, sombra, ancho_max)
    if clave in _CACHE_TXT:
        return _CACHE_TXT[clave]
    f = fuente(tam, xb)
    while ancho_max and f.getbbox(txt)[2] > ancho_max and tam > 20:
        tam *= 0.94
        f = fuente(tam, xb)
    sw = max(2, int(tam * 0.075)) if borde else 0
    bb = f.getbbox(txt, stroke_width=sw)
    pad = int(tam * 0.35)
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if sombra:
        s = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(s).text((pad - bb[0] + tam * 0.04, pad - bb[1] + tam * 0.07), txt, font=f,
                               fill=(0, 0, 0, 170), stroke_width=sw, stroke_fill=(0, 0, 0, 170))
        im = Image.alpha_composite(im, s.filter(ImageFilter.GaussianBlur(tam * 0.06)))
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), txt, font=f, fill=color + (255,), stroke_width=sw,
                            stroke_fill=(20, 20, 25, 255))
    _CACHE_TXT[clave] = im
    return im


def pegar(base, im, cx, cy, escala=1.0, alfa=1.0, giro=0.0):
    if escala <= 0.01 or alfa <= 0.01:
        return
    if abs(escala - 1) > 0.01:
        im = im.resize((max(1, int(im.width * escala)), max(1, int(im.height * escala))), Image.BICUBIC)
    if giro:
        im = im.rotate(giro, Image.BICUBIC, expand=True)
    if alfa < 0.999:
        a = im.getchannel("A").point(lambda v: int(v * alfa))
        im = im.copy()
        im.putalpha(a)
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2))) if (
        0 <= int(cx - im.width / 2) and 0 <= int(cy - im.height / 2) and
        int(cx - im.width / 2) + im.width <= base.width and int(cy - im.height / 2) + im.height <= base.height) \
        else base.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)


class Rotulo(Pieza):
    """Texto grande fijo en pantalla (amarillo o blanco) con borde oscuro y rebote al entrar."""

    def __init__(self, txt, t0, t1, y, tam=96, color=BLANCO):
        self.txt, self.t0, self.t1, self.y, self.tam, self.color = txt, t0, t1, y, tam, color

    def pintar(self, img, t, v):
        im = texto_img(self.txt, self.tam, self.color, ancho_max=W - 70)
        e = ease_back(self.ent(t, 0.3))
        pegar(img, im, W / 2, self.y, 0.55 + 0.45 * e, min(1, self.ent(t, 0.15)) * self.sal(t))


class Anyo(Rotulo):
    """Año grande arriba, en blanco."""

    def __init__(self, txt, t0, t1, tam=118, y=320):
        super().__init__(txt, t0, t1, y, tam, BLANCO)


class Etiqueta(Pieza):
    """Etiqueta pegada al mapa: texto blanco con borde o «pastilla» de color con marco blanco."""

    def __init__(self, txt, t0, t1, pos, estilo=None, color=(35, 45, 140), tam=30, giro=0):
        self.txt, self.t0, self.t1, self.pos = txt, t0, t1, pos
        self.estilo, self.color, self.tam, self.giro = estilo, color, tam, giro
        self._im = None

    def imagen(self):
        if self._im is None:
            if self.estilo == "pastilla":
                f = fuente(self.tam, xb=True)
                bb = f.getbbox(self.txt)
                pw, ph = bb[2] - bb[0] + int(self.tam * 0.9), int(self.tam * 1.55)
                m = 6
                im = Image.new("RGBA", (pw + 2 * m + 8, ph + 2 * m + 8), (0, 0, 0, 0))
                d = ImageDraw.Draw(im)
                d.rounded_rectangle((m + 4, m + 6, m + 4 + pw, m + 6 + ph), radius=int(ph * 0.22), fill=(0, 0, 0, 110))
                d.rounded_rectangle((m, m, m + pw, m + ph), radius=int(ph * 0.22), fill=self.color + (255,),
                                    outline=(255, 255, 255, 255), width=max(3, self.tam // 9))
                d.text((m + pw / 2, m + ph / 2), self.txt, font=f, fill=(255, 255, 255, 255), anchor="mm")
                self._im = im
            else:
                self._im = texto_img(self.txt, self.tam, BLANCO, xb=True)
        return self._im

    def pintar(self, img, t, v):
        x, y = v.pant(*self.pos)
        e = ease_back(self.ent(t, 0.3))
        pegar(img, self.imagen(), x, y, (0.4 + 0.6 * e) * v.escala_obj(), min(1, self.ent(t, 0.12)) * self.sal(t),
              self.giro)


class Chincheta(Pieza):
    def __init__(self, t0, t1, pos, color=(225, 40, 40)):
        self.t0, self.t1, self.pos, self.color = t0, t1, pos, color
        r = 26
        im = Image.new("RGBA", (4 * r, 5 * r), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cx, cy = 2 * r, 1.6 * r
        d.ellipse((cx - r * 0.5 + 6, 4.3 * r - 4, cx + r * 0.5 + 6, 4.3 * r + 6), fill=(0, 0, 0, 90))
        d.polygon([(cx - r * 0.62, cy + r * 0.5), (cx + r * 0.62, cy + r * 0.5), (cx, 4.3 * r)], fill=color + (255,))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color + (255,), outline=(255, 255, 255, 255), width=4)
        d.ellipse((cx - r * 0.38, cy - r * 0.38, cx + r * 0.38, cy + r * 0.38), fill=(255, 255, 255, 255))
        self.im = im.filter(ImageFilter.SMOOTH)
        self.r = r

    def pintar(self, img, t, v):
        x, y = v.pant(*self.pos)
        p = self.ent(t, 0.35)
        caida = (1 - ease_back(p)) * 90
        s = v.escala_obj()
        pegar(img, self.im, x, y - 2.1 * self.r * s - caida, s, min(1, p * 3) * self.sal(t))


class Onda(Pieza):
    def __init__(self, t0, pos, color=BLANCO, r=260, dur=1.1):
        self.t0, self.t1, self.pos, self.color, self.r, self.dur = t0, t0 + dur, pos, color, r, dur

    def vivo(self, t):
        return self.t0 <= t <= self.t1

    def pintar(self, img, t, v):
        x, y = v.pant(*self.pos)
        p = (t - self.t0) / self.dur
        for k in range(2):
            q = p - k * 0.22
            if not 0 <= q <= 1:
                continue
            r = self.r * ease_out(q) * v.escala_obj()
            a = int(230 * (1 - q))
            capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(capa).ellipse((x - r, y - r, x + r, y + r), outline=self.color + (a,), width=9)
            img.alpha_composite(capa)


def _bezier(a, b, curva, n=80):
    (x0, y0), (x1, y1) = a, b
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    cx, cy = mx - dy * curva, my + dx * curva
    s = np.linspace(0, 1, n)
    return np.stack([(1 - s) ** 2 * x0 + 2 * (1 - s) * s * cx + s ** 2 * x1,
                     (1 - s) ** 2 * y0 + 2 * (1 - s) * s * cy + s ** 2 * y1], 1)


class Flecha(Pieza):
    """Flecha discontinua que avanza de a a b (en lon, lat)."""

    def __init__(self, t0, t1, a, b, color=AMARILLO, curva=0.1, dur=0.8, grosor=12):
        self.t0, self.t1, self.a, self.b, self.color, self.curva, self.dur, self.g = t0, t1, a, b, color, curva, dur, grosor

    def pintar(self, img, t, v):
        pts = _bezier(v.pant(*self.a), v.pant(*self.b), self.curva)
        p = ease(min(1, (t - self.t0) / self.dur))
        n = max(2, int(len(pts) * p))
        al = self.sal(t)
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)
        g = int(self.g * v.escala_obj())
        lon_seg = 0
        for i in range(1, n):
            seg = (pts[i - 1], pts[i])
            lon_seg += math.dist(*seg)
            if int(lon_seg / (g * 2.2)) % 2 == 0:
                d.line([tuple(seg[0]), tuple(seg[1])], fill=(40, 30, 0, int(140 * al)), width=g + 6)
                d.line([tuple(seg[0]), tuple(seg[1])], fill=self.color + (int(255 * al),), width=g)
        if n >= 3:
            x1, y1 = pts[n - 1]
            x0, y0 = pts[n - 3]
            ang = math.atan2(y1 - y0, x1 - x0)
            L = g * 3.2
            tri = [(x1 + math.cos(ang) * L * 0.6, y1 + math.sin(ang) * L * 0.6),
                   (x1 + math.cos(ang + 2.5) * L, y1 + math.sin(ang + 2.5) * L),
                   (x1 + math.cos(ang - 2.5) * L, y1 + math.sin(ang - 2.5) * L)]
            d.polygon(tri, fill=self.color + (int(255 * al),), outline=(40, 30, 0, int(160 * al)))
        img.alpha_composite(capa)


class Arco(Pieza):
    """Línea curva brillante que se dibuja de a a b, con una bola de luz en la punta."""

    def __init__(self, t0, t1, a, b, color=AMARILLO, curva=0.15, dur=1.2, grosor=5, brillo=True):
        self.t0, self.t1, self.a, self.b, self.color = t0, t1, a, b, color
        self.curva, self.dur, self.g, self.brillo = curva, dur, grosor, brillo

    def pintar(self, img, t, v):
        pts = _bezier(v.pant(*self.a), v.pant(*self.b), self.curva, 120)
        p = ease(min(1, (t - self.t0) / self.dur))
        n = max(2, int(len(pts) * p))
        al = self.sal(t)
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)
        xy = [tuple(q) for q in pts[:n]]
        d.line(xy, fill=self.color + (int(120 * al),), width=self.g * 4, joint="curve")
        brillo = capa.filter(ImageFilter.GaussianBlur(7)) if self.brillo else None
        d.line(xy, fill=self.color + (int(255 * al),), width=self.g, joint="curve")
        if p < 1:
            x, y = xy[-1]
            r = self.g * 2.6
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(255 * al)))
        if brillo is not None:
            img.alpha_composite(brillo)
        img.alpha_composite(capa)


class Chispas(Pieza):
    """Chispas que parpadean alrededor de un punto (guerra, golpe, fiesta)."""

    def __init__(self, t0, t1, pos, radio=1.0, color=(255, 140, 60), n=60, deriva=(0, 0), seed=1):
        self.t0, self.t1, self.pos, self.radio, self.color, self.n, self.der = t0, t1, pos, radio, color, n, deriva
        rng = np.random.default_rng(seed)
        ang = rng.random(n) * 6.283
        rr = np.sqrt(rng.random(n)) * radio
        self.dx, self.dy = np.cos(ang) * rr, np.sin(ang) * rr * 0.8
        self.fase = rng.random(n)
        self.vida = 0.5 + rng.random(n) * 0.6
        self.tam = 5 + rng.random(n) * 9

    def pintar(self, img, t, v):
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)
        al = min(1, self.ent(t, 0.3)) * self.sal(t)
        s = v.escala_obj()
        tt = t - self.t0
        for i in range(self.n):
            q = (tt / self.vida[i] + self.fase[i]) % 1.0
            a = math.sin(math.pi * q) * al
            if a < 0.05:
                continue
            lon = self.pos[0] + self.dx[i] + self.der[0] * q
            lat = self.pos[1] + self.dy[i] + self.der[1] * q + 0.15 * self.radio * q
            x, y = v.pant(lon, lat)
            r = self.tam[i] * s * (0.6 + 0.6 * q)
            d.ellipse((x - r * 2.2, y - r * 2.2, x + r * 2.2, y + r * 2.2), fill=self.color + (int(70 * a),))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 245, 200, int(255 * a)))
        img.alpha_composite(capa.filter(ImageFilter.GaussianBlur(1.2)))


class Insignia(Pieza):
    """Escudo redondo con franjas de colores (bandera) y un nombre debajo."""

    def __init__(self, tipo, t0, t1, pos, nombre="", diam=120, franjas=None, vertical=False, texto=""):
        self.t0, self.t1, self.pos, self.nombre, self.diam = t0, t1, pos, nombre, diam
        franjas = franjas or {"francia": [(0, 60, 160), (255, 255, 255), (220, 30, 45)],
                              "espana": [(200, 20, 30), (250, 200, 0), (250, 200, 0), (200, 20, 30)],
                              "napoles": [(255, 255, 255)],
                              "borbon": [(255, 255, 255)]}.get(tipo, [(160, 20, 30)])
        vertical = vertical or tipo == "francia"
        D = diam * 2
        im = Image.new("RGBA", (D + 20, D + 20), (0, 0, 0, 0))
        circ = Image.new("RGBA", (D, D), (0, 0, 0, 0))
        dc = ImageDraw.Draw(circ)
        n = len(franjas)
        for k, c in enumerate(franjas):
            if vertical:
                dc.rectangle((k * D / n, 0, (k + 1) * D / n, D), fill=c + (255,))
            else:
                dc.rectangle((0, k * D / n, D, (k + 1) * D / n), fill=c + (255,))
        if tipo in ("napoles", "borbon"):
            f = fuente(D * 0.42)
            dc.text((D / 2, D / 2), "⚜" if False else "B", font=f, fill=(200, 160, 30, 255), anchor="mm")
        if texto:
            dc.text((D / 2, D / 2), texto, font=fuente(D * 0.22), fill=(255, 255, 255, 255), anchor="mm",
                    stroke_width=3, stroke_fill=(0, 0, 0, 255))
        m = Image.new("L", (D, D), 0)
        ImageDraw.Draw(m).ellipse((0, 0, D - 1, D - 1), fill=255)
        sombra = Image.new("RGBA", (D + 20, D + 20), (0, 0, 0, 0))
        ImageDraw.Draw(sombra).ellipse((10, 16, D + 10, D + 16), fill=(0, 0, 0, 120))
        im.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(6)))
        im.paste(circ, (6, 6), m)
        ImageDraw.Draw(im).ellipse((6, 6, D + 6, D + 6), outline=(255, 255, 255, 255), width=10)
        self.im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
        self.et = texto_img(nombre, 30, BLANCO, xb=True) if nombre else None

    def pintar(self, img, t, v):
        x, y = v.pant(*self.pos)
        e = ease_back(self.ent(t, 0.35))
        s = (0.3 + 0.7 * e) * v.escala_obj()
        a = min(1, self.ent(t, 0.12)) * self.sal(t)
        pegar(img, self.im, x, y, s, a)
        if self.et is not None:
            pegar(img, self.et, x, y + self.im.height * s * 0.55 + 18 * s, s, a)


class Foto(Pieza):
    """Foto real con marco blanco, un poco girada, con su pie en negro. Entra con rebote."""

    def __init__(self, ruta, t0, t1, ancla=None, pie="", pos=None, ancho=600, giro=-2.0, recorte=None):
        self.t0, self.t1, self.ancla, self.pie, self.pos, self.ancho, self.giro = t0, t1, ancla, pie, pos, ancho, giro
        f = Image.open(ruta).convert("RGB")
        if recorte:
            f = f.crop(recorte)
        r = min(1.35, max(0.62, f.height / f.width))
        cw, ch = ancho, int(ancho * r)
        sc = max(cw / f.width, ch / f.height)
        f = f.resize((int(f.width * sc) + 1, int(f.height * sc) + 1), Image.LANCZOS)
        f = f.crop(((f.width - cw) // 2, (f.height - ch) // 2, (f.width - cw) // 2 + cw, (f.height - ch) // 2 + ch))
        b = 16
        pie_h = 52 if pie else 0
        im = Image.new("RGBA", (cw + 2 * b + 24, ch + 2 * b + pie_h + 24), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle((14, 18, cw + 2 * b + 14, ch + 2 * b + pie_h + 18), fill=(0, 0, 0, 120))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
        ImageDraw.Draw(im).rectangle((4, 4, cw + 2 * b + 4, ch + 2 * b + pie_h + 4), fill=(250, 250, 248, 255))
        im.paste(f, (4 + b, 4 + b))
        if pie:
            tam = 26
            fnt = fuente(tam, xb=True)
            while fnt.getbbox(pie)[2] > cw - 10 and tam > 14:
                tam -= 1
                fnt = fuente(tam, xb=True)
            ImageDraw.Draw(im).text((4 + b + cw / 2, 4 + b + ch + pie_h / 2 + 6), pie, font=fnt,
                                    fill=(15, 15, 15, 255), anchor="mm")
        self.im = im

    def pintar(self, img, t, v):
        if self.pos is not None:
            x, y = self.pos
        else:
            x, y = W / 2, 1180
        p = self.ent(t, 0.4)
        e = ease_back(p)
        a = min(1, p * 2.5) * self.sal(t, 0.3)
        if t > self.t1:
            e = 1 - 0.3 * (t - self.t1) / 0.4
        if self.ancla is not None and a > 0.05:
            ax, ay = v.pant(*self.ancla)
            capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
            d = ImageDraw.Draw(capa)
            d.line((ax, ay, x, y), fill=(255, 255, 255, int(200 * a)), width=4)
            d.ellipse((ax - 9, ay - 9, ax + 9, ay + 9), fill=(255, 255, 255, int(255 * a)))
            img.alpha_composite(capa)
        pegar(img, self.im, x, y + (1 - min(1, p * 1.4)) * 140, 0.5 + 0.5 * e, a, self.giro)


# ------------------------------------------------------------------ vídeo
class Video:
    def __init__(self, m, cam, guion, ref_ancho=13.0, estilos=None):
        self.m, self.cam, self.g = m, cam, guion
        self.dur = guion.dur
        self.ref = ref_ancho
        self.piezas = []
        self.estilos = estilos or [(0.0, "color")]   # [(t, "color"|"gris")]
        self._vista = None

    def add(self, *ps):
        self.piezas.extend(ps)

    # --- vista actual
    def pant(self, lon, lat):
        x0, y0, s = self._vista
        return (self.m.gx(lon) - x0) * s, (self.m.gy(lat) - y0) * s

    def escala_obj(self):
        return min(1.35, max(0.7, (self.ref / self._an) ** 0.35))

    def _estilo(self, t):
        """Devuelve (estilo_anterior, estilo_actual, progreso de la transición)."""
        prev, act, t_c = self.estilos[0][1], self.estilos[0][1], -9
        for tt, e in self.estilos:
            if t >= tt:
                prev, act, t_c = act, e, tt
        return prev, act, min(1.0, (t - t_c) / 1.0)

    def fotograma(self, t):
        m = self.m
        lon, lat, an = self.cam.en(t)
        self._an = an
        anpx = an * m.k * m.cx
        s = W / anpx
        x0 = m.gx(lon) - anpx / 2
        altpx = anpx * H / W
        y0 = m.gy(lat) - altpx / 2
        x0 = min(max(0, x0), m.w - anpx)
        y0 = min(max(0, y0), m.h - altpx)
        self._vista = (x0, y0, s)
        # recorte del mundo (con un nivel de reducción si estamos muy lejos)
        paso = max(1, int(anpx // 1500) + 1)
        xa, ya = int(x0), int(y0)
        xb, yb = min(m.w, int(x0 + anpx) + 2), min(m.h, int(y0 + altpx) + 2)
        sl = (slice(ya, yb, paso), slice(xa, xb, paso))
        prev, act, p = self._estilo(t)
        base = (m.color if act == "color" else m.gris)[sl].astype(np.float32)
        if p < 1:
            otra = (m.color if prev == "color" else m.gris)[sl].astype(np.float32)
            rz = m.ruido[(slice(ya // 4, yb // 4 + 1), slice(xa // 4, xb // 4 + 1))]
            rz = np.asarray(Image.fromarray((rz * 255).astype(np.uint8)).resize((base.shape[1], base.shape[0])),
                            np.float32) / 255
            k = np.clip((p * 1.6 - rz * 0.6) / 0.15, 0, 1)[:, :, None]
            base = otra * (1 - k) + base * k
        if act == "color" or (p < 1 and prev == "color"):
            fr = m.fronteras[sl][:, :, None] * (0.30 if act == "color" else 0.30 * (1 - p))
            base = base * (1 - fr) + 255 * fr
        lum = m.lum[sl][:, :, None]
        hh, ww = base.shape[:2]
        gy, gx = np.mgrid[ya:ya + hh * paso:paso, xa:xa + ww * paso:paso]
        rn = m.ruido[np.clip(gy // 4, 0, m.ruido.shape[0] - 1), np.clip(gx // 4, 0, m.ruido.shape[1] - 1)]
        for capa in m.capas:
            for z, evs in capa.eventos.items():
                if not evs or evs[0][0] > t:
                    continue
                mask = capa.zonas[z][sl]
                if not mask.any():
                    continue
                cov, col = self._estado(evs, t, gx, gy, rn)
                if cov is None:
                    continue
                for (c, a) in col:
                    if c is None:
                        continue
                    alfa = (a * mask)[:, :, None] * 0.74
                    tinte = np.array(c, np.float32)[None, None, :] * (0.30 + 0.80 * lum)
                    base = base * (1 - alfa) + tinte * alfa
                # borde claro de la zona
                if cov:
                    mk = mask.astype(np.float32)
                    borde = np.zeros_like(mk)
                    borde[1:, :] += np.abs(mk[1:, :] - mk[:-1, :])
                    borde[:, 1:] += np.abs(mk[:, 1:] - mk[:, :-1])
                    bb = (np.clip(borde, 0, 1) * cov * 0.35)[:, :, None]
                    base = base * (1 - bb) + 255 * bb
        im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
        # región exacta de la vista dentro del recorte
        fx, fy = (x0 - xa) / paso, (y0 - ya) / paso
        im = im.resize((W, H), Image.BICUBIC, box=(fx, fy, fx + anpx / paso, fy + altpx / paso))
        img = im.convert("RGBA")
        for pz in self.piezas:
            if pz.vivo(t):
                pz.pintar(img, t, self)
        return img.convert("RGB")

    def _estado(self, evs, t, gx, gy, rn):
        """Colores visibles de una zona en t: lista de (color, alfa_array_o_escalar), y si se ve algo."""
        prev_col = None
        i = -1
        for j, e in enumerate(evs):
            if e[0] <= t:
                i = j
        for j in range(i):
            prev_col = evs[j][1]
        t0, col, dur, modo, origen = evs[i]
        p = min(1.0, (t - t0) / max(0.01, dur))
        if p >= 1:
            return (1.0 if col is not None else 0.0), [(col, 1.0)] if col is not None else [(None, 0)]
        if modo == "crece" and origen is not None:
            ox, oy = self.m.gx(origen[0]), self.m.gy(origen[1])
            d = np.hypot(gx - ox, gy - oy)
            dmax = d.max() + 1
            frente = ease_out(p) * dmax * 1.15
            k = np.clip((frente - d + (rn - 0.5) * dmax * 0.35) / (dmax * 0.06), 0, 1)
            capas = []
            if prev_col is not None:
                capas.append((prev_col, 1 - k if col is None else 1.0))
            if col is not None:
                capas.append((col, k))
            return 1.0, capas
        e = ease(p)
        capas = []
        if prev_col is not None:
            capas.append((prev_col, 1 - e))
        if col is not None:
            capas.append((col, e))
        return (e if col is not None else 1 - e), capas


# ------------------------------------------------------------------ render
def _parte(script, salida, f0, f1):
    import importlib.util
    spec = importlib.util.spec_from_file_location("anim", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    V = mod.V
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                          "-pix_fmt", "yuv420p", salida], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(V.fotograma(f / FPS).tobytes())
        if f % 150 == 0:
            print(f"  {salida[-10:]} {f}/{f1}", flush=True)
    p.stdin.close()
    p.wait()


def render(script, V, salida, partes=4, voz=None, desde=None, hasta=None):
    a = int((desde or 0) * FPS)
    b = int((hasta if hasta is not None else V.dur) * FPS)
    cortes = np.linspace(a, b, partes + 1).astype(int)
    ps, trozos = [], []
    for k in range(partes):
        tr = f"{salida}.p{k}.mp4"
        trozos.append(tr)
        pr = Process(target=_parte, args=(script, tr, cortes[k], cortes[k + 1]))
        pr.start()
        ps.append(pr)
    for pr in ps:
        pr.join()
    lista = salida + ".lista.txt"
    open(lista, "w").write("".join(f"file '{os.path.abspath(x)}'\n" for x in trozos))
    dur = (b - a) / FPS
    if voz and os.path.exists(voz):
        audio = ["-ss", str(desde or 0), "-i", voz]
    else:
        audio = ["-f", "lavfi", "-t", f"{dur:.2f}", "-i", "anullsrc=r=44100:cl=stereo"]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, *audio,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", salida],
                   check=True)
    for x in trozos + [lista]:
        os.remove(x)
    print("Listo", salida, f"{dur:.1f} s")
