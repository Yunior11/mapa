# Comprobación fuera de muestra de la versión 2: mapa con 2018-2024, probado en 2025-2026.
import json, numpy as np, pandas as pd
m = json.load(open("mapa2_AMZN_hasta2024.json")); z = np.load("minutos_AMZN.npz", allow_pickle=True); F = z["fechas"].astype(str); M = z["M"].astype(float)
c = M[:, -1]; ay = np.r_[np.nan, c[:-1]]; sig = pd.Series(np.log(c / ay)).rolling(20).std().shift(1).values; te = np.where((F >= "2025-01-01") & ~np.isnan(sig))[0]
E = m["bordes_ruta"]; qc = np.array(m["qc"]) / 100
def pdeb(cdf, d): return float(np.interp(d, cdf, qc, left=0.005, right=0.995))
print("1) Pesos de las rutas al abrir: lo que el mapa decía frente a lo que pasó en 2025-26")
pred = np.zeros(5); real = np.zeros(5); acierto = 0; top = 0
for i in te:
    L = np.log(M[i] / ay[i]) / sig[i]; k = int(np.searchsorted(m["bordes_apertura"], L[0])); w = np.array([r["peso"] for r in m["dia"][k]["rutas"]]); zona = int(np.searchsorted(E, L[-1] - L[0]))
    pred += w; real[zona] += 1; acierto += zona == int(np.argmax(w)); top += w.max()
print("   ruta:            baja fuerte  baja   plano   sube   sube fuerte"); print("   el mapa decía:  ", "  ".join(f"{x:5.0%}" for x in pred / len(te))); print("   pasó:           ", "  ".join(f"{x:5.0%}" for x in real / len(te)))
print(f"   la ruta más probable al abrir acertó {acierto/len(te):.0%} de los días (el mapa le daba {top/len(te):.0%})")
print("2) En vivo: cuando el mapa da X % a una ruta a media sesión, ¿cuántas veces se cumple?")
for t in (30, 90, 180, 270, 330):
    cajas = {}; ac = 0; tp = 0
    for i in te:
        L = np.log(M[i] / ay[i]) / sig[i]; v = m["vivo"][t + 1]; k = int(np.searchsorted(v["b"], L[t])); cdf = v["c"][k]
        cum = [0] + [pdeb(cdf, L[0] + e - L[t]) for e in E] + [1]; w = np.diff(cum); zona = int(np.searchsorted(E, L[-1] - L[0])); j = int(np.argmax(w)); ac += zona == j; tp += w[j]
        for r in range(5): b = min(int(w[r] * 5), 4); a = cajas.setdefault(b, [0, 0, 0.0]); a[0] += 1; a[1] += zona == r; a[2] += w[r]
    print(f"   a las {9+(t+30)//60}:{(t+30)%60:02d}: la ruta más probable acertó {ac/len(te):.0%} (el mapa le daba {tp/len(te):.0%}) · por tramos de probabilidad dicha→cumplida:", "  ".join(f"{cajas[b][2]/cajas[b][0]:.0%}→{cajas[b][1]/cajas[b][0]:.0%}" for b in sorted(cajas)))
