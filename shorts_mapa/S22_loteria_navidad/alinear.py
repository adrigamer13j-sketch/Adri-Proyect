"""Alinea el texto con la voz usando las pausas (sin Whisper). Crea voz.mp3.palabras.json."""
import json, re, subprocess, sys
sys.path.insert(0, "..")
import importlib.util
src = open("anim.py", encoding="utf-8").read()
TEXTO = re.search(r'TEXTO = """(.*?)"""', src, re.S).group(1)
VOZ = "voz.mp3"
out = subprocess.run(["ffmpeg", "-hide_banner", "-i", VOZ, "-af", "silencedetect=noise=-35dB:d=0.15", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
ss = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
se = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", VOZ],
                           capture_output=True, text=True).stdout)
ini = se[0] if ss and ss[0] < 0.05 else 0.0
pares = [(a, b) for a, b in zip(ss, se) if a > 0.05 and b < dur - 0.05]
fin = ss[-1] if ss and ss[-1] > dur - 1.5 and len(ss) > len(se) - 0 else dur
if len(ss) > len(se):
    fin = ss[-1]
palabras = TEXTO.split()
def peso(w):
    l = len(re.sub(r"\W", "", w)); d = len(re.sub(r"\D", "", w))
    return 0.5 + 0.1 * l + 0.55 * d
P = [peso(w) for w in palabras]
cort = [i for i, w in enumerate(palabras) if re.search(r"[.,:;?!…»]$", w)]   # pausa posible tras la palabra i
cum = [0.0]
for p in P: cum.append(cum[-1] + p)
# tramos de voz: [ini, pausa1.a], [pausa1.b, pausa2.a], ..., [pausaN.b, fin]
lim = [ini] + [x for a, b in pares for x in (a, b)] + [fin]
tram = [(lim[2 * k], lim[2 * k + 1]) for k in range(len(pares) + 1)]
habla = sum(b - a for a, b in tram)
rate = habla / cum[-1]
N = len(pares); C = len(cort)
INF = 1e18
# f[j][c]: pausa j (1..N) asignada al corte c; tramo j-1 cubre palabras desde el corte anterior +1 hasta c
def coste(w0, w1, t):
    pred = (cum[w1] - cum[w0]) * rate
    real = t[1] - t[0]
    return (real - pred) ** 2 / max(0.5, pred)
f = [[INF] * C for _ in range(N + 1)]; back = [[-1] * C for _ in range(N + 1)]
for c in range(C):
    f[1][c] = coste(0, cort[c] + 1, tram[0]) if N >= 1 else INF
for j in range(2, N + 1):
    for c in range(C):
        best, bi = INF, -1
        for c0 in range(c):
            v = f[j - 1][c0]
            if v < INF:
                v += coste(cort[c0] + 1, cort[c] + 1, tram[j - 1])
                if v < best: best, bi = v, c0
        f[j][c], back[j][c] = best, bi
best, bc = INF, -1
for c in range(C):
    v = f[N][c] + coste(cort[c] + 1, len(palabras), tram[N])
    if v < best: best, bc = v, c
asig = [0] * (N + 1); c = bc
for j in range(N, 0, -1):
    asig[j] = c; c = back[j][c]
lims = [0] + [cort[asig[j]] + 1 for j in range(1, N + 1)] + [len(palabras)]
res = []
for k, (a, b) in enumerate(tram):
    w0, w1 = lims[k], lims[k + 1]
    tot = cum[w1] - cum[w0]; t = a
    for i in range(w0, w1):
        d = (b - a) * P[i] / tot
        res.append([palabras[i], round(t, 3), round(t + d, 3)]); t += d
    print(f"{a:6.2f}-{b:6.2f}  {' '.join(palabras[w0:w1])[:90]}")
json.dump({"palabras": res, "dur": dur}, open(VOZ + ".palabras.json", "w", encoding="utf-8"), ensure_ascii=False)
print("coste", round(best, 2), "pausas", N, "dur", dur)
