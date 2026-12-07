"""S22 · ¿De dónde viene la Lotería de Navidad?  (formato mapa vivo)

    python3 anim.py                 -> render completo (vista previa sin voz si no hay voz.mp3)
    python3 anim.py fotos 3 12 40   -> fotogramas sueltos en prueba/
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from motor_mapa import *  # noqa
AQUI = os.path.dirname(os.path.abspath(__file__))

FOTOS = os.path.join(AQUI, "fotos")
VOZ = os.path.join(AQUI, "voz.mp3")

TEXTO = """Quédate y te explico de dónde viene la Lotería de Navidad, en dos minutos.
Todo empieza en Nápoles. Allí reinaba Carlos III, y allí vio un juego que daba mucho dinero al Estado: la lotería.
Cuando llega a reinar en España, se la trae. En 1763 se celebra en Madrid el primer sorteo de la Lotería Real.
Pocos años después, en 1771, unos niños del colegio de San Ildefonso empiezan a cantar los números. Y desde entonces lo siguen haciendo.
Pero la Lotería de Navidad nace en plena guerra. En 1808 entra Napoleón, y en 1812 casi toda España está ocupada por los franceses. Casi toda… menos Cádiz.
Allí, las Cortes necesitan dinero para la guerra sin subir los impuestos, y aprueban una lotería nueva.
Y el 18 de diciembre de 1812, en una Cádiz rodeada por el ejército francés, se celebra el primer sorteo de Navidad.
Cuando acaba la guerra, el sorteo se va a Madrid, y a finales del siglo diecinueve ya se le llama Sorteo de Navidad.
Con los años se convierte en una tradición de todo el país: compartir décimos con la familia, con el trabajo, con el bar del barrio.
Y hay pueblos que viven pendientes de ella. Como Sort, en Lleida, que en catalán significa «suerte», y adonde va gente de toda España a comprar.
O Sodeto, en Huesca: en 2011 le tocó el Gordo a casi todo el pueblo… menos a un vecino, que no había comprado.
Hoy es uno de los sorteos que más dinero reparte del mundo. Y cada 22 de diciembre, media España se para a escuchar a los niños de San Ildefonso.
Si quieres ver cómo era la España de Carlos III y de las Cortes de Cádiz, tienes toda la historia de España en doce minutos en el vídeo de aquí abajo."""

G = Guion(TEXTO, VOZ)
t = G.t

NAPOLES = (14.25, 40.85)
MADRID = (-3.70, 40.42)
CADIZ = (-6.29, 36.53)
SORT = (1.13, 42.41)
SODETO = (-0.27, 41.86)
PARIS = (2.35, 48.86)
CENTRO = (-3.6, 39.9)

M = Mundo(ext=(-22, 26, 16, 64), px=100)
esp = M.capa("espana")
esp.paises(["ESP"])
esp.poligono("CADIZ", [(-6.45, 36.25), (-5.95, 36.25), (-5.95, 36.68), (-6.45, 36.68)], dentro="ESP")
ita = M.capa("italia")
ita.poligono("NAPOLES", [(12.3, 41.6), (13.9, 42.5), (16.2, 41.9), (18.6, 40.6), (17.0, 39.9), (16.6, 38.4),
                         (15.6, 37.9), (15.6, 40.0), (14.4, 40.3), (13.4, 41.1)], solo_tierra=True)
ccaa = M.capa("ccaa")
CCAA = ccaa.geojson(os.path.join(ASSETS, "geo", "spain-communities.geojson"))

T = {}
T["hook"] = 0.0
T["napoles"] = t("Todo empieza en Nápoles")
T["carlos"] = t("Allí reinaba Carlos III")
T["juego"] = t("un juego que daba")
T["trae"] = t("Cuando llega a reinar")
T["1763"] = t("En 1763")
T["real"] = t("primer sorteo de la Lotería Real")
T["1771"] = t("Pocos años después")
T["cantar"] = t("empiezan a cantar")
T["guerra"] = t("Pero la Lotería de Navidad nace")
T["1808"] = t("En 1808 entra")
T["1812"] = t("y en 1812 casi")
T["menos"] = t("Casi toda… menos Cádiz")
T["cortes"] = t("Allí, las Cortes")
T["impuestos"] = t("sin subir los impuestos")
T["nueva"] = t("aprueban una lotería nueva")
T["18dic"] = t("Y el 18 de diciembre")
T["rodeada"] = t("rodeada por el ejército")
T["primer"] = t("se celebra el primer sorteo de Navidad")
T["acaba"] = t("Cuando acaba la guerra")
T["finales"] = t("a finales del siglo")
T["anos"] = t("Con los años se convierte")
T["decimos"] = t("compartir décimos")
T["pueblos"] = t("Y hay pueblos")
T["sort"] = t("Como Sort")
T["suerte"] = t("significa «suerte»")
T["sodeto"] = t("O Sodeto")
T["2011"] = t("en 2011 le tocó")
T["vecino"] = t("menos a un vecino")
T["hoy"] = t("Hoy es uno")
T["22"] = t("Y cada 22 de diciembre")
T["cierre"] = t("Si quieres ver")
T["video"] = t("en el vídeo de aquí abajo")
FIN = G.dur

cam = Camara([
    (0.0, -3.2, 40.0, 16.0),
    (T["napoles"], 8.5, 40.3, 17.5),
    (T["carlos"] + 0.3, 13.5, 40.6, 9.0),
    (T["trae"], 5.0, 40.4, 20.0),
    (T["1763"], -3.7, 40.2, 9.0),
    (T["1771"], -3.7, 40.3, 7.5),
    (T["guerra"], -1.0, 41.5, 17.0),
    (T["menos"], -5.6, 37.4, 6.5),
    (T["cortes"], -6.2, 36.7, 4.5),
    (T["18dic"], -6.0, 37.0, 8.0),
    (T["acaba"], -4.9, 38.4, 10.5),
    (T["anos"], -3.6, 39.9, 12.0),
    (T["pueblos"], 0.4, 41.9, 6.5),
    (T["sodeto"], -0.2, 41.8, 5.5),
    (T["hoy"], -3.6, 39.9, 13.0),
    (T["cierre"], -3.4, 39.8, 15.0),
])

V = Video(M, cam, G, ref_ancho=12.0,
          estilos=[(0.0, "color"), (T["napoles"], "gris"), (T["anos"], "color")])


def foto(nombre, *a, **k):
    ruta = os.path.join(FOTOS, nombre + ".jpg")
    if os.path.exists(ruta):
        V.add(Foto(ruta, *a, **k))


# --- gancho
esp.pintar(0.15, "ESP", ROJO, 0.9, "crece", MADRID)
esp.pintar(0.15, "CADIZ", ROJO, 0.9, "crece", MADRID)
V.add(Rotulo("¿DE DÓNDE VIENE", 0.2, T["napoles"] - 0.2, 400, 92, BLANCO),
      Rotulo("LA LOTERÍA DE NAVIDAD?", 0.45, T["napoles"] - 0.2, 510, 96, AMARILLO),
      Chispas(0.6, T["napoles"] - 0.2, CENTRO, 3.5, (255, 200, 60), 80))
esp.pintar(T["napoles"] - 0.3, ["ESP", "CADIZ"], None, 0.5)

# --- Nápoles y Carlos III
ita.pintar(T["napoles"] + 0.3, "NAPOLES", MORADO, 0.9, "crece", NAPOLES)
V.add(Anyo("1734", T["napoles"] + 0.2, T["trae"] - 0.1),
      Chincheta(T["napoles"] + 0.5, T["trae"] - 0.1, NAPOLES),
      Etiqueta("REINO DE NÁPOLES", T["napoles"] + 0.7, T["trae"] - 0.1, (15.6, 41.6), "pastilla", MORADO, 30))
foto("carlos3", T["carlos"] + 0.3, T["juego"] + 0.2, ancla=NAPOLES, pie="Carlos III", ancho=470, giro=-3)
V.add(Rotulo("LA LOTERÍA", T["juego"] + 0.6, T["trae"] - 0.1, 450, 100, AMARILLO),
      Rotulo("= DINERO PARA EL ESTADO", T["juego"] + 1.0, T["trae"] - 0.1, 560, 64, BLANCO))

# --- a España, 1763
esp.pintar(T["trae"] + 0.2, ["ESP", "CADIZ"], ROJO, 1.0, "crece", MADRID)
ita.pintar(T["trae"] + 0.2, "NAPOLES", None, 0.6)
V.add(Arco(T["trae"] + 0.1, T["real"] + 1.2, NAPOLES, MADRID, AMARILLO, curva=0.22, dur=1.3, grosor=6),
      Anyo("1763", T["1763"], T["1771"] - 0.1),
      Chincheta(T["1763"] + 0.4, T["guerra"] - 0.1, MADRID),
      Etiqueta("MADRID", T["1763"] + 0.6, T["guerra"] - 0.1, (-3.7, 39.75), "pastilla", AZUL, 30),
      Onda(T["real"], MADRID, AMARILLO, 300),
      Rotulo("LOTERÍA REAL", T["real"], T["1771"] - 0.1, 470, 104, AMARILLO))

# --- 1771 niños de San Ildefonso
V.add(Anyo("1771", T["1771"], T["guerra"] - 0.1))
foto("ninos", T["1771"] + 0.6, T["guerra"] - 0.2, ancla=MADRID, pie="Niños de San Ildefonso", ancho=560, giro=2)
V.add(Rotulo("CANTAN LOS NÚMEROS", T["cantar"] + 0.2, T["guerra"] - 0.1, 470, 80, AMARILLO))

# --- guerra: 1808 / 1812
V.add(Rotulo("NACE EN UNA GUERRA", T["guerra"] + 0.1, T["1808"] - 0.1, 450, 86, AMARILLO),
      Anyo("1808", T["1808"], T["1812"] - 0.1),
      Insignia("francia", T["1808"] + 0.2, T["menos"] - 0.2, (0.5, 45.3), "NAPOLEÓN", 120),
      Flecha(T["1808"] + 0.3, T["1812"] + 0.5, (0.0, 44.4), (-2.6, 41.6), AMARILLO, 0.12, 0.8),
      Flecha(T["1808"] + 0.5, T["1812"] + 0.5, (-1.8, 43.6), (-4.5, 40.4), AMARILLO, -0.1, 0.8))
esp.pintar(T["1808"] + 0.3, "ESP", AZUL, 3.2, "crece", (-0.5, 43.3))
V.add(Anyo("1812", T["1812"], T["acaba"] - 0.1),
      Etiqueta("OCUPADA POR FRANCIA", T["1812"] + 0.5, T["menos"] - 0.1, (-3.6, 39.3), "pastilla", AZUL, 34),
      Chispas(T["1808"] + 0.4, T["menos"], (-3.0, 40.6), 4.0, (255, 140, 60), 70, seed=4))
V.add(Rotulo("MENOS CÁDIZ", T["menos"] + 0.5, T["cortes"] - 0.1, 450, 110, AMARILLO),
      Chincheta(T["menos"] + 0.4, T["acaba"] - 0.1, CADIZ),
      Onda(T["menos"] + 0.5, CADIZ, BLANCO, 260),
      Chispas(T["menos"] + 0.4, T["acaba"] - 0.2, (-5.7, 36.6), 0.9, (255, 120, 40), 45, seed=7))

# --- Cortes de Cádiz
foto("cortes", T["cortes"] + 0.3, T["18dic"] - 0.2, ancla=CADIZ, pie="Cortes de Cádiz", ancho=600, giro=-2)
V.add(Rotulo("SIN SUBIR IMPUESTOS", T["impuestos"] + 0.1, T["18dic"] - 0.1, 430, 78, AMARILLO),
      Rotulo("→ UNA LOTERÍA NUEVA", T["nueva"], T["18dic"] - 0.1, 530, 64, BLANCO))

# --- 18 de diciembre de 1812
V.add(Rotulo("18 DE DICIEMBRE", T["18dic"] + 0.2, T["primer"] - 0.1, 450, 92, AMARILLO),
      Etiqueta("CÁDIZ", T["18dic"] + 0.3, T["acaba"] - 0.1, (-6.15, 36.25), "pastilla", ROJO, 32),
      Etiqueta("FRANCESES", T["rodeada"], T["acaba"] - 0.1, (-5.0, 37.3), "pastilla", AZUL, 30))
foto("sitio", T["rodeada"] + 0.1, T["primer"] - 0.1, ancla=(-6.1, 36.45), pie="Cádiz sitiada", ancho=560, giro=2)
V.add(Rotulo("PRIMER SORTEO", T["primer"], T["acaba"] - 0.1, 430, 100, AMARILLO),
      Rotulo("DE NAVIDAD", T["primer"] + 0.25, T["acaba"] - 0.1, 540, 100, AMARILLO),
      Onda(T["primer"], CADIZ, AMARILLO, 330),
      Chispas(T["primer"], T["acaba"] - 0.1, CADIZ, 0.8, (80, 220, 90), 50, seed=9))

# --- a Madrid, finales del XIX
esp.pintar(T["acaba"] + 0.3, "ESP", ROJO, 1.2, "crece", CADIZ)
V.add(Flecha(T["acaba"] + 0.4, T["anos"] - 0.1, CADIZ, MADRID, AMARILLO, 0.15, 1.0),
      Chincheta(T["acaba"] + 0.9, T["anos"] - 0.1, MADRID),
      Anyo("1892", T["finales"], T["anos"] - 0.1),
      Rotulo("«SORTEO DE NAVIDAD»", T["finales"] + 0.6, T["anos"] - 0.1, 470, 78, AMARILLO))

# --- tradición: las comunidades se encienden
esp.pintar(T["anos"] + 0.2, ["ESP", "CADIZ"], None, 0.6)
orden = sorted(CCAA, key=lambda n: (ccaa.zonas[n].nonzero()[1].mean() if ccaa.zonas[n].any() else 0))
paleta = [ROJO, AMAR, VERDE, NARANJA, AZUL, MORADO, CIAN, ORO, (190, 60, 110)]
paso = 2.4 / max(1, len(orden))
for k, n in enumerate(orden):
    ccaa.pintar(T["anos"] + 0.3 + k * paso, n, paleta[k % len(paleta)], 0.5)
V.add(Rotulo("UNA TRADICIÓN", T["anos"] + 0.3, T["pueblos"] - 0.1, 420, 96, AMARILLO),
      Rotulo("DE TODO EL PAÍS", T["anos"] + 0.6, T["pueblos"] - 0.1, 530, 80, BLANCO))
foto("decimo", T["decimos"], T["pueblos"] - 0.1, pie="Un décimo de lotería", ancho=620, giro=-2)
ccaa.pintar(T["pueblos"], CCAA, None, 0.7)
esp.pintar(T["pueblos"], ["ESP", "CADIZ"], ROJO, 0.7)

# --- Sort
V.add(Chincheta(T["sort"], T["sodeto"] - 0.1, SORT),
      Etiqueta("SORT (LLEIDA)", T["sort"] + 0.2, T["sodeto"] - 0.1, (1.13, 42.0), "pastilla", AZUL, 30),
      Rotulo("SORT = SUERTE", T["suerte"], T["sodeto"] - 0.1, 450, 104, AMARILLO),
      Chispas(T["suerte"], T["sodeto"] - 0.1, SORT, 0.5, (80, 220, 90), 40, seed=11))
foto("sort", T["suerte"] + 0.6, T["sodeto"] - 0.2, ancla=SORT, pie="Sort", ancho=560, giro=2)

# --- Sodeto
V.add(Chincheta(T["sodeto"], T["hoy"] - 0.1, SODETO),
      Etiqueta("SODETO (HUESCA)", T["sodeto"] + 0.2, T["hoy"] - 0.1, (-0.27, 41.45), "pastilla", AZUL, 30),
      Anyo("2011", T["2011"], T["hoy"] - 0.1),
      Rotulo("¡EL GORDO!", T["2011"] + 0.5, T["hoy"] - 0.1, 470, 120, AMARILLO),
      Onda(T["2011"] + 0.5, SODETO, AMARILLO, 320),
      Chispas(T["2011"] + 0.5, T["hoy"] - 0.1, SODETO, 0.45, (255, 200, 60), 50, seed=13),
      Rotulo("…MENOS A UN VECINO", T["vecino"], T["hoy"] - 0.1, 1500, 62, BLANCO))

# --- hoy
V.add(Rotulo("22 DE DICIEMBRE", T["22"], T["cierre"] - 0.1, 450, 96, AMARILLO),
      Chincheta(T["22"] + 0.3, T["cierre"] - 0.1, MADRID),
      Onda(T["22"] + 0.3, MADRID, AMARILLO, 360),
      Chispas(T["hoy"], T["cierre"] - 0.1, CENTRO, 3.8, (255, 210, 60), 90, seed=15))
foto("teatro", T["22"] + 0.6, T["cierre"] - 0.1, ancla=MADRID, pie="Teatro Real, Madrid", ancho=580, giro=-2)
foto("ninos", T["hoy"] + 0.3, T["22"] - 0.1, ancla=MADRID, pie="San Ildefonso", ancho=520, giro=2)

# --- cierre
V.add(Rotulo("VÍDEO COMPLETO", T["cierre"] + 0.3, FIN, 1500, 84, AMARILLO),
      Rotulo("12 MINUTOS", T["cierre"] + 0.6, FIN, 1620, 84, BLANCO),
      Chispas(T["video"] - 0.5, FIN, CENTRO, 3.5, (255, 200, 60), 80, seed=17))

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "fotos":
        os.makedirs(os.path.join(AQUI, "prueba"), exist_ok=True)
        for s in sys.argv[2:]:
            V.fotograma(float(s)).save(os.path.join(AQUI, "prueba", f"f_{float(s):06.1f}.jpg"), quality=88)
        print({k: round(v, 1) for k, v in T.items()}, "dur", round(FIN, 1))
    else:
        render(os.path.abspath(__file__), V, os.path.join(AQUI, "S22_loteria_navidad.mp4" if os.path.exists(VOZ) else "S22_loteria_navidad_preview.mp4"),
               voz=VOZ if os.path.exists(VOZ) else None)
