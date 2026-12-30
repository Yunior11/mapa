"""Motor del mapa de probabilidades, versión 2: minuto a minuto y con rutas pesadas.
Para cada situación de apertura (7 grupos según la brecha frente al cierre de ayer, en 'días normales' σ) calcula:
  - las franjas minuto a minuto desde la apertura (percentiles 2,5 / 10 / 25 / 75 / 90 / 97,5),
  - 5 rutas según dónde acabó el día frente a la apertura (baja fuerte, baja, plano, sube, sube fuerte): su peso y su recorrido típico,
  - 6 días reales de muestra (para la demostración).
Y para cada minuto del día y cada situación en ese minuto: la distribución del cierre desde ahí (para las probabilidades en vivo)."""
import numpy as np, pandas as pd, json, sys, os
SIM = sys.argv[1] if len(sys.argv) > 1 else "AMZN"; HASTA = sys.argv[2] if len(sys.argv) > 2 else "9999"; SAL = sys.argv[3] if len(sys.argv) > 3 else f"mapa2_{SIM}.json"
NB = 7; QB = [2.5, 10, 25, 75, 90, 97.5]; QC = [1, 2.5, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 97.5, 99]; BORDES_RUTA = [-1.0, -0.35, 0.35, 1.0]
z = np.load(f"minutos_{SIM}.npz", allow_pickle=True); F = z["fechas"].astype(str); M = z["M"].astype(float); pre = z["pre"].astype(float)
extra = f"recientes_{SIM}.npz"
if os.path.exists(extra):
    e = np.load(extra, allow_pickle=True); nuevos = [i for i, f in enumerate(e["fechas"].astype(str)) if f > F[-1]]
    if nuevos: F = np.r_[F, e["fechas"].astype(str)[nuevos]]; M = np.r_[M, e["M"].astype(float)[nuevos]]; pre = np.r_[pre, e["pre"].astype(float)[nuevos]]
cierre = M[:, -1]; ayer = np.r_[np.nan, cierre[:-1]]; sig = pd.Series(np.log(cierre / ayer)).rolling(20).std().shift(1).values
idx = np.where(~np.isnan(sig) & ~np.isnan(ayer) & (F < HASTA))[0]; n = len(idx); fe = F[idx]
ap = M[idx, 0]                                                                       # precio de apertura (cierre del primer minuto)
L = np.log(M[idx] / ayer[idx, None]) / sig[idx, None]                                 # posición frente a ayer, en σ
Lpre = np.log(np.where(np.isnan(pre[idx]), ap, pre[idx]) / ayer[idx]) / sig[idx]
def grupos_de(zv): b = np.quantile(zv, np.linspace(0, 1, NB + 1)[1:-1]); return b, np.searchsorted(b, zv)
# ---- mapa del día, anclado en la apertura ----
b0, g0 = grupos_de(L[:, 0]); D = L - L[:, :1]; dia = []
for k in range(NB):
    s = np.where(g0 == k)[0]; d = D[s]; fin = d[:, -1]; zona = np.searchsorted(BORDES_RUTA, fin); rutas = []
    for r in range(5):
        q = s[zona == r]; dd = D[q]
        rutas.append(dict(peso=round(len(q) / len(s), 4), n=int(len(q)), camino=np.round(np.median(dd, axis=0), 3).tolist() if len(q) else [0] * 390))
    orden = np.argsort(fin); pick = orden[np.linspace(0.08 * len(s), 0.92 * len(s) - 1, 6).astype(int)]
    dia.append(dict(n=int(len(s)), z=round(float(np.median(L[s, 0])), 3), franjas=np.round(np.percentile(d, QB, axis=0), 3).tolist(), rutas=rutas,
                    muestras=[dict(f=str(fe[s[i]]), d=np.round(d[i], 3).tolist()) for i in pick]))
# ---- distribución del cierre desde cada minuto ----
vivo = []
for t in [-1] + list(range(390)):
    zt = Lpre if t < 0 else L[:, t]; b, g = grupos_de(zt); fila = []
    for k in range(NB):
        s = np.where(g == k)[0]; fila.append(np.round(np.percentile(L[s, -1] - zt[s], QC), 3).tolist())
    vivo.append(dict(b=np.round(b, 3).tolist(), c=fila))
out = dict(v=2, sim=SIM, desde=str(fe[0]), hasta=str(fe[-1]), dias=n, qb=QB, qc=QC, bordes_ruta=BORDES_RUTA, bordes_apertura=np.round(b0, 3).tolist(), dia=dia, vivo=vivo,
           sigma_ultima=round(float(pd.Series(np.log(cierre[1:] / cierre[:-1])).iloc[-20:].std()), 5), cierre_ultimo=round(float(cierre[-1]), 2), fecha_ultima=str(F[-1]))
json.dump(out, open(SAL, "w"), separators=(",", ":")); print(SIM, "días", n, fe[0], "→", fe[-1], "· tamaño", os.path.getsize(SAL) // 1024, "KB")
for k in range(NB): print(f"  apertura grupo {k} (z {dia[k]['z']:+.2f}, {dia[k]['n']} días): pesos de las rutas", [f"{r['peso']:.0%}" for r in dia[k]["rutas"]])
