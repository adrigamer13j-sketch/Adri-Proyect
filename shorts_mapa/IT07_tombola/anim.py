"""IT07 · Da dove viene la TOMBOLA di Natale?  (formato mapa vivo, canale Storia Disegnata)

    python3 anim.py                 -> render (previa senza voce se manca voz.mp3)
    python3 anim.py fotos 3 12 40   -> fotogrammi in prueba/
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from motor_mapa import *  # noqa
AQUI = os.path.dirname(os.path.abspath(__file__))

FOTOS = os.path.join(AQUI, "fotos")
VOZ = os.path.join(AQUI, "voz.mp3")

TEXTO = """Resta qui che ti spiego in due minuti da dove viene la tombola di Natale.
Tutto comincia a Genova, nel Cinquecento. Ogni anno si estraevano a sorte i nomi dei politici che dovevano governare la Repubblica. E i genovesi cominciarono a scommettere su chi sarebbe uscito.
Così nasce il Lotto. E il gioco piace così tanto che arriva fino a Napoli, dove diventa una vera passione.
A Napoli ogni cosa ha il suo numero: è la Smorfia. Se sogni un morto giochi il quarantasette, se hai paura il novanta.
Nel 1734 arriva a Napoli un re giovane, Carlo di Borbone. E il Lotto gli piace, perché porta tanti soldi allo Stato.
Ma si racconta che un frate, padre Gregorio Rocco, protesti: il gioco allontana la gente dalla preghiera, soprattutto a Natale.
Alla fine si trova un accordo: durante le feste di Natale, il Lotto si ferma.
E i napoletani che fanno? Non rinunciano. Mettono i novanta numeri in un cesto, e giocano in casa, con la famiglia. Nasce la tombola.
Per segnare i numeri usano quello che hanno: fagioli, lenticchie, bucce di mandarino.
Da Napoli la tombola si diffonde in tutta Italia. E ancora oggi, la sera della Vigilia, in milioni di case qualcuno grida: ambo, terno, tombola!
E le feste finiscono con un'altra estrazione: il 6 gennaio, il giorno della Befana, c'è la Lotteria Italia.
Se vuoi vedere com'era l'Italia del Regno di Napoli e della Repubblica di Genova, trovi tutta la storia d'Italia in quindici minuti nel video qui sotto."""

G = Guion(TEXTO, VOZ)
t = G.t

GENOVA = (8.93, 44.41)
NAPOLI = (14.25, 40.85)
ROMA = (12.49, 41.90)
CENTRO = (12.3, 42.2)
VERDE_IT = (0, 140, 70)

M = Mundo(ext=(0, 26, 28, 56), px=100)
ita = M.capa("italia")
ita.paises(["ITA"])
reg = M.capa("regioni")
REG = reg.geojson(os.path.join(ASSETS, "geo", "italy-regions.geojson"), campo="reg_name")
SUD = [r for r in REG if r in ("Campania", "Calabria", "Puglia", "Basilicata", "Molise", "Abruzzo", "Sicilia")]

T = {}
T["genova"] = t("Tutto comincia a Genova")
T["nomi"] = t("Ogni anno si estraevano")
T["scommettere"] = t("cominciarono a scommettere")
T["lotto"] = t("Così nasce il Lotto")
T["napoli"] = t("arriva fino a Napoli")
T["smorfia"] = t("A Napoli ogni cosa")
T["morto"] = t("Se sogni un morto")
T["paura"] = t("se hai paura")
T["1734"] = t("Nel 1734")
T["soldi"] = t("porta tanti soldi")
T["frate"] = t("Ma si racconta")
T["natale"] = t("soprattutto a Natale")
T["accordo"] = t("Alla fine si trova")
T["ferma"] = t("il Lotto si ferma")
T["fanno"] = t("E i napoletani che fanno")
T["cesto"] = t("Mettono i novanta")
T["nasce"] = t("Nasce la tombola")
T["fagioli"] = t("Per segnare i numeri")
T["diffonde"] = t("Da Napoli la tombola")
T["vigilia"] = t("la sera della Vigilia")
T["ambo"] = t("ambo, terno, tombola")
T["befana"] = t("E le feste finiscono")
T["6gen"] = t("il 6 gennaio")
T["lotteria"] = t("c'è la Lotteria Italia")
T["cierre"] = t("Se vuoi vedere")
T["video"] = t("nel video qui sotto")
FIN = G.dur

cam = Camara([
    (0.0, 12.3, 41.8, 14.0),
    (T["genova"], 9.4, 43.6, 7.0),
    (T["lotto"], 11.8, 42.6, 11.0),
    (T["smorfia"], 14.3, 40.9, 6.0),
    (T["1734"], 14.6, 40.6, 8.5),
    (T["fanno"], 14.3, 40.85, 5.5),
    (T["diffonde"], 12.3, 41.8, 13.5),
    (T["befana"], 12.5, 41.9, 8.0),
    (T["cierre"], 12.3, 41.8, 14.0),
])

V = Video(M, cam, G, ref_ancho=10.0,
          estilos=[(0.0, "color"), (T["genova"], "gris"), (T["diffonde"], "color")])


def foto(nombre, *a, **k):
    ruta = os.path.join(FOTOS, nombre + ".jpg")
    if os.path.exists(ruta):
        V.add(Foto(ruta, *a, **k))


# --- gancio
ita.pintar(0.15, "ITA", VERDE_IT, 0.9, "crece", ROMA)
V.add(Rotulo("DA DOVE VIENE", 0.2, T["genova"] - 0.2, 400, 96, BLANCO),
      Rotulo("LA TOMBOLA DI NATALE?", 0.45, T["genova"] - 0.2, 510, 92, AMARILLO),
      Chispas(0.6, T["genova"] - 0.2, CENTRO, 3.0, (255, 200, 60), 80))
ita.pintar(T["genova"] - 0.3, "ITA", None, 0.5)

# --- Genova, Cinquecento
reg.pintar(T["genova"] + 0.3, "Liguria", ROJO, 0.9, "crece", GENOVA)
V.add(Anyo("1500", T["genova"] + 0.2, T["napoli"] - 0.1),
      Chincheta(T["genova"] + 0.5, T["napoli"] - 0.1, GENOVA),
      Etiqueta("REPUBBLICA DI GENOVA", T["genova"] + 0.7, T["lotto"] - 0.1, (9.0, 44.05), "pastilla", ROJO, 28))
foto("genova", T["nomi"], T["scommettere"] - 0.1, ancla=GENOVA, pie="Palazzo Ducale, Genova", ancho=560, giro=-2)
V.add(Rotulo("NOMI ESTRATTI A SORTE", T["nomi"] + 0.4, T["scommettere"] - 0.1, 460, 70, AMARILLO),
      Rotulo("SCOMMESSE!", T["scommettere"] + 0.2, T["lotto"] - 0.1, 460, 110, AMARILLO),
      Chispas(T["scommettere"], T["lotto"] - 0.1, GENOVA, 0.5, (80, 220, 90), 40, seed=3))

# --- il Lotto arriva a Napoli
foto("estrazione", T["lotto"] + 0.3, T["napoli"] - 0.1, pie="Estrazione del Lotto a Roma (Panini)", ancho=600, giro=2)
V.add(Rotulo("NASCE IL LOTTO", T["lotto"], T["smorfia"] - 0.1, 460, 100, AMARILLO),
      Arco(T["napoli"] - 0.2, T["smorfia"] + 0.5, GENOVA, NAPOLI, AMARILLO, curva=-0.2, dur=1.3, grosor=6))
reg.pintar(T["napoli"] + 0.4, SUD, MORADO, 1.0, "crece", NAPOLI)
V.add(Chincheta(T["napoli"] + 0.6, T["diffonde"] - 0.1, NAPOLI),
      Etiqueta("NAPOLI", T["napoli"] + 0.8, T["diffonde"] - 0.1, (14.25, 40.45), "pastilla", MORADO, 30),
      Onda(T["napoli"] + 0.8, NAPOLI, AMARILLO, 300))

# --- la Smorfia
V.add(Rotulo("LA SMORFIA", T["smorfia"] + 0.2, T["1734"] - 0.1, 450, 104, AMARILLO),
      Rotulo("47 = IL MORTO", T["morto"] + 0.3, T["1734"] - 0.1, 1400, 84, BLANCO),
      Rotulo("90 = LA PAURA", T["paura"] + 0.2, T["1734"] - 0.1, 1520, 84, BLANCO))

# --- 1734 Carlo di Borbone
V.add(Anyo("1734", T["1734"], T["fanno"] - 0.1),
      Insignia("borbon", T["1734"] + 0.3, T["fanno"] - 0.1, (17.6, 42.3), "BORBONE", 110))
foto("carlo", T["1734"] + 0.6, T["frate"] - 0.1, ancla=NAPOLI, pie="Carlo di Borbone", ancho=520, giro=2)
V.add(Rotulo("= SOLDI PER LO STATO", T["soldi"], T["frate"] - 0.1, 460, 72, AMARILLO))

# --- il frate e l'accordo
V.add(Rotulo("UN FRATE PROTESTA", T["frate"] + 0.3, T["accordo"] - 0.1, 460, 84, AMARILLO),
      Rotulo("«DISTRAE DALLA PREGHIERA»", T["natale"] - 0.8, T["accordo"] - 0.1, 560, 54, BLANCO),
      Rotulo("A NATALE", T["accordo"] + 0.3, T["fanno"] - 0.1, 450, 100, AMARILLO),
      Rotulo("IL LOTTO SI FERMA", T["ferma"], T["fanno"] - 0.1, 560, 84, BLANCO))
reg.pintar(T["ferma"], "Campania", (90, 90, 100), 0.6)

# --- nasce la tombola
reg.pintar(T["fanno"] + 0.3, "Campania", ROJO, 0.8, "crece", NAPOLI)
V.add(Rotulo("E I NAPOLETANI?", T["fanno"], T["cesto"] - 0.1, 450, 96, AMARILLO))
foto("numeri", T["cesto"], T["fagioli"] - 0.1, pie="Antichi numeri della tombola", ancho=560, giro=-2)
V.add(Rotulo("NASCE LA TOMBOLA", T["nasce"], T["diffonde"] - 0.1, 450, 96, AMARILLO),
      Onda(T["nasce"], NAPOLI, AMARILLO, 340),
      Chispas(T["nasce"], T["diffonde"] - 0.1, NAPOLI, 0.6, (255, 200, 60), 50, seed=9),
      Rotulo("FAGIOLI · LENTICCHIE", T["fagioli"] + 0.4, T["diffonde"] - 0.1, 1560, 60, BLANCO),
      Rotulo("BUCCE DI MANDARINO", T["fagioli"] + 1.2, T["diffonde"] - 0.1, 1650, 60, NARANJA))
foto("tabellone", T["fagioli"], T["diffonde"] - 0.1, pie="Tombola con i fagioli", ancho=640, giro=2, pos=(W / 2, 1100))

# --- tutta Italia
reg.pintar(T["diffonde"] + 0.1, SUD + ["Liguria"], None, 0.5)
orden = sorted(REG, key=lambda n: -(reg.zonas[n].nonzero()[0].mean() if reg.zonas[n].any() else 0))
paleta = [ROJO, VERDE_IT, AMAR, NARANJA, MORADO, CIAN, ORO, (190, 60, 110), AZUL]
paso = 2.6 / max(1, len(orden))
for k, n in enumerate(orden):
    reg.pintar(T["diffonde"] + 0.3 + k * paso, n, paleta[k % len(paleta)], 0.5, "crece", NAPOLI)
V.add(Rotulo("IN TUTTA ITALIA", T["diffonde"] + 0.2, T["befana"] - 0.1, 450, 96, AMARILLO),
      Rotulo("LA VIGILIA", T["vigilia"], T["befana"] - 0.1, 560, 76, BLANCO),
      Rotulo("AMBO!", T["ambo"], T["befana"] - 0.1, 1350, 90, AMARILLO),
      Rotulo("TERNO!", T["ambo"] + 0.45, T["befana"] - 0.1, 1470, 90, AMARILLO),
      Rotulo("TOMBOLA!", T["ambo"] + 0.9, T["befana"] - 0.1, 1600, 110, AMARILLO),
      Chispas(T["ambo"], T["befana"] - 0.1, CENTRO, 3.0, (255, 210, 60), 90, seed=15))

# --- Befana e Lotteria Italia
reg.pintar(T["befana"], REG, None, 0.6)
ita.pintar(T["befana"], "ITA", VERDE_IT, 0.7)
V.add(Anyo("6 GENNAIO", T["6gen"], T["cierre"] - 0.1, tam=100),
      Chincheta(T["befana"] + 0.3, T["cierre"] - 0.1, ROMA),
      Rotulo("LOTTERIA ITALIA", T["lotteria"], T["cierre"] - 0.1, 450, 96, AMARILLO))
foto("befana", T["6gen"] + 0.2, T["cierre"] - 0.1, ancla=ROMA, pie="La Befana", ancho=520, giro=-2)

# --- chiusura
V.add(Rotulo("VIDEO COMPLETO", T["cierre"] + 0.3, FIN, 1500, 84, AMARILLO),
      Rotulo("15 MINUTI", T["cierre"] + 0.6, FIN, 1620, 84, BLANCO),
      Chispas(T["video"] - 0.5, FIN, CENTRO, 3.0, (255, 200, 60), 80, seed=17))

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "fotos":
        os.makedirs(os.path.join(AQUI, "prueba"), exist_ok=True)
        for s in sys.argv[2:]:
            V.fotograma(float(s)).save(os.path.join(AQUI, "prueba", f"f_{float(s):06.1f}.jpg"), quality=88)
        print({k: round(v, 1) for k, v in T.items()}, "dur", round(FIN, 1))
    else:
        render(os.path.abspath(__file__), V,
               os.path.join(AQUI, "IT07_tombola.mp4" if os.path.exists(VOZ) else "IT07_tombola_previa.mp4"),
               voz=VOZ if os.path.exists(VOZ) else None)
