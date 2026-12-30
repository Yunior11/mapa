"""Motor del mapa, versión 3: el cono desde AHORA, minuto a minuto.
Para cada minuto de la sesión (cada 5) y cada minuto futuro (cada 5): percentiles del cambio de precio, en 'días normales' ajustados.
Ajustes de anchura medidos fuera de muestra: (1) VIX frente al movimiento reciente de la acción; (2) lo agitado que va el día (rango máximo-mínimo hasta ahora).
Uso: python motor_mapa3.py minutos.npz DIX.csv VIX.csv [hasta] [salida.json]"""
import numpy as np, pandas as pd, json, sys, os
NPZ, DIX, VIX = sys.argv[1:4]; HASTA = sys.argv[4] if len(sys.argv) > 4 else "9999"; SAL = sys.argv[5] if len(sys.argv) > 5 else "mapa3.json"
Q = [2.5, 10, 25, 50, 75, 90, 97.5]; PASO = 5
z = np.load(NPZ, allow_pickle=True); f = pd.to_datetime(z["fechas"].astype(str)); M = z["M"]
ci = pd.Series(M[:, -1], index=f); r = np.log(ci / ci.shift(1)); sig = r.rolling(20).std().shift(1); ay = ci.shift(1)
vix = pd.read_csv(VIX); vix = pd.Series(vix.CLOSE.values, index=pd.to_datetime(vix.DATE)).shift(1).reindex(f)
vr = vix / (sig * np.sqrt(252) * 100)
ok = (sig.notna() & vr.notna()).values; ent = ok & (f < HASTA)
oc = np.log(M[:, -1] / M[:, 0]) / sig.values
bv = np.quantile(vr[ent], [0.2, 0.4, 0.6, 0.8]); vg = np.searchsorted(bv, vr.values)
fv = np.array([oc[ent & (vg == k)].std() for k in range(5)]) / oc[ent].std()
se = sig.values * fv[np.clip(vg, 0, 4)]                       # día normal ajustado
X = np.log(M / M[:, :1]) / se[:, None]                         # camino desde la apertura
ms = list(range(0, 386, PASO)); alto = np.maximum.accumulate(X, 1); bajo = np.minimum.accumulate(X, 1); rango = alto - bajo
cono, bordes_r, mult = [], [], []
for m in ms:
    ts = list(range(m + PASO, 390, PASO)); ts = ts + [389] if (not ts or ts[-1] != 389) else ts
    inc = X[ent][:, ts] - X[ent][:, [m]]
    cono.append(dict(t=ts, q=np.round(np.percentile(inc, Q, axis=0).T, 3).tolist()))
    if m < 15: bordes_r.append(None); mult.append([1, 1, 1]); continue
    b = np.quantile(rango[ent, m], [1 / 3, 2 / 3]); g = np.searchsorted(b, rango[:, m]); fin = X[:, -1] - X[:, m]
    iqr = lambda x: np.subtract(*np.percentile(x, [90, 10]))
    bordes_r.append(np.round(b, 3).tolist()); mult.append([round(float(iqr(fin[ent & (g == k)]) / iqr(fin[ent])), 3) for k in range(3)])
# --- día de reacción a resultados (la sesión siguiente a la publicación): cuánto más ancho es
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados_AMZN.json"); f_res = 1.0; reac = np.zeros(len(f), bool)
if os.path.exists(RES):
    pub = set(json.load(open(RES))["fechas"]); fs = [str(x.date()) for x in f]; reac = np.array([i > 0 and fs[i - 1] in pub for i in range(len(fs))])
    xr = X[ent & reac, -1]; xn = X[ent & ~reac, -1]; q = lambda v: np.subtract(*np.percentile(v, [90, 10]))
    f_res = round(float(q(xr) / q(xn)), 2); print("días de reacción a resultados:", int((ent & reac).sum()), "· anchura apertura→cierre frente a un día corriente: ×", f_res, "· brecha de apertura media |%|:", round(float(np.abs(np.log(M[ent & reac, 0] / ay.values[ent & reac])).mean() * 100), 2))
# --- biblioteca de caminos reales (sin fecha, en días normales desde la apertura): 24 por grupo de VIX, repartidos de peor a mejor día
caminos = []
for k in range(5):
    i = np.where(ent & ~reac & (vg == k))[0]; i = i[np.argsort(X[i, -1])]; el = i[np.round(np.linspace(0, len(i) - 1, 26)[1:-1]).astype(int)]
    caminos.append([np.diff(np.round(X[j] * 500).astype(int), prepend=0).tolist() for j in el])
# --- caminos fijos del día: 9 clases según cómo va a media sesión (12:45) y dónde termina; cada una con un día real que la representa
MID = 195; base = ent & ~reac
am = np.quantile(X[base, MID], [1 / 3, 2 / 3]); ac = np.quantile(X[base, -1], [1 / 3, 2 / 3])
clase = np.searchsorted(am, X[:, MID]) * 3 + np.searchsorted(ac, X[:, -1])                        # 0..8  (mañana × cierre)
N1 = ["Baja por la mañana", "Mañana plana", "Sube por la mañana"]; N2 = ["termina abajo", "termina plano", "termina arriba"]
previo = np.array([(clase[base] == k).mean() for k in range(9)]); fijos = []
for k in range(9):
    i = np.where(base & (clase == k))[0]; mu = X[i].mean(0); j = i[np.argmin(((X[i][:, ::5] - mu[::5]) ** 2).sum(1))]
    fijos.append(dict(nombre=f"{N1[k // 3]} y {N2[k % 3]}", man=k // 3, fin=k % 3, peso=round(float(previo[k]), 4), camino=np.diff(np.round(X[j] * 500).astype(int), prepend=0).tolist()))
BZ = 9; tab = []
for m in ms:
    if m == 0: tab.append(dict(b=[], p=[np.round(previo, 4).tolist()])); continue
    b = np.quantile(X[base, m], np.linspace(0, 1, BZ + 1)[1:-1]); g = np.searchsorted(b, X[:, m]); fil = []
    for q in range(BZ):
        c = np.bincount(clase[base & (g == q)], minlength=9) + 2 * previo; fil.append(np.round(c / c.sum(), 4).tolist())
    tab.append(dict(b=np.round(b, 3).tolist(), p=fil))
gz = np.log(M[:, 0] / ay.values) / sig.values; bg = [-1.5, -0.75, -0.3, 0.3, 0.75, 1.5]; gg = np.searchsorted(bg, gz); cv = M[:, -1] > ay.values
verde = dict(b=bg, p=[round(float(cv[ent & (gg == q)].mean()), 3) for q in range(7)], n=[int((ent & (gg == q)).sum()) for q in range(7)])
sube_reac = round(float((X[ent & reac, -1] > 0).mean()), 3)
print("clases:", [(c["nombre"], c["peso"]) for c in fijos]); print("verde frente a ayer según brecha:", verde, "· sube desde la apertura en día de reacción:", sube_reac, int((ent & reac).sum()))
def prob_clases(m, z, zmid=None):
    mi = min(len(ms) - 1, m // PASO); t = tab[mi]; p = np.array(t["p"][int(np.searchsorted(t["b"], z))] if t["b"] else t["p"][0])
    if zmid is not None and m >= MID: p = p * (np.arange(9) // 3 == int(np.searchsorted(am, zmid))); p = p / p.sum() if p.sum() > 0 else np.eye(9)[int(np.searchsorted(am, zmid)) * 3 + 1]
    return p
if HASTA != "9999":
    fu = ok & (f >= HASTA) & ~reac; idx = np.where(fu)[0]; print("comprobación de los caminos fijos fuera de muestra:", len(idx), "días")
    for m in (0, 30, 90, 150, 195, 240, 300, 345):
        P = np.array([prob_clases(m, X[i, m], X[i, MID]) for i in idx]); top = P.argmax(1); fin3 = np.array([[p[k::3].sum() for k in range(3)] for p in P]); t3 = fin3.argmax(1)
        print(f"  min {m:3d} ({9 + (m + 30) // 60}:{(m + 30) % 60:02d}): camino más probable acierta {100*(top == clase[idx]).mean():4.1f}% (decía {100*P.max(1).mean():4.1f}%) · dónde termina (abajo/plano/arriba) acierta {100*(t3 == clase[idx] % 3).mean():4.1f}% (decía {100*fin3.max(1).mean():4.1f}%)")
# día de muestra para la demostración (uno corriente)
i = np.where(ent)[0][-200:]; cand = i[np.argsort(np.abs(oc[i] - 0.6))[:1]][0]
out = dict(v=3, hasta=str(f[ent][-1].date()), dias=int(ent.sum()), q=Q, paso=PASO, ms=ms, cono=cono, bordes_rango=bordes_r, mult=mult,
           factor_resultados=f_res, fijos=fijos, tabla_fijos=tab, corte_man=np.round(am, 3).tolist(), corte_fin=np.round(ac, 3).tolist(), min_man=MID, verde=verde, sube_reaccion=sube_reac, caminos=caminos, escala_caminos=500, bordes_vix=np.round(bv, 3).tolist(), factor_vix=np.round(fv, 3).tolist(),
           muestra=dict(f=str(f[cand].date()), ayer=round(float(ay.iloc[cand]), 2), sigma=round(float(sig.iloc[cand]), 5), vix=float(vix.iloc[cand]), p=np.round(M[cand], 2).tolist()))
json.dump(out, open(SAL, "w"), separators=(",", ":")); print("días", int(ent.sum()), "→", out["hasta"], "·", os.path.getsize(SAL) // 1024, "KB", "· factor VIX", out["factor_vix"])
print("multiplicadores por lo agitado (min 30, 120, 240, 330):", [mult[ms.index(m)] for m in (30, 120, 240, 330)])
if HASTA != "9999":                                             # comprobación fuera de muestra
    fu = ok & (f >= HASTA); print("fuera de muestra:", int(fu.sum()), "días")
    for m in (0, 30, 90, 180, 270, 330):
        mi = ms.index(m); c = cono[mi]
        for t in sorted({min(m + 30, 389), min(m + 120, 389), 389}):
            if t not in c["t"]: continue
            q = np.array(c["q"][c["t"].index(t)]); inc = X[fu, t] - X[fu, m]
            g = np.ones(fu.sum(), int) if bordes_r[mi] is None else np.searchsorted(bordes_r[mi], rango[fu, m]); k = np.array(mult[mi])[g]
            cob = lambda a, b, kk: round(float(((inc > q[a] * kk) & (inc < q[b] * kk)).mean()), 2)
            print(f"  min {m:3d}→{t:3d}  bandas 50/80/95 con ajuste: {cob(2,4,k)} {cob(1,5,k)} {cob(0,6,k)}   sin ajuste de agitación: {cob(2,4,1)} {cob(1,5,1)} {cob(0,6,1)}   por grupo (80): " + " ".join(str(round(float(((inc > q[1]*k) & (inc < q[5]*k))[g == j].mean()), 2)) if (g == j).any() else "-" for j in range(3)) + "  sube " + str(round(float((inc > 0).mean()), 2)))
