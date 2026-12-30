"""Tarea de cada mañana: cierres diarios de AMZN (día normal y último cierre), VIX y gamma del mercado; reconstruye la página.
Si se le dan archivos (python actualiza.py DIX.csv VIX.csv sigma ayer fecha) no sale a internet: sirve para probar."""
import csv, io, json, math, subprocess, sys, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo
UA = {"User-Agent": "Mozilla/5.0 (mapa; uso personal)"}
def baja(url): return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode()
def gamma_de(texto, hasta):
    f = [(r["date"], float(r["gex"])) for r in csv.DictReader(io.StringIO(texto)) if r.get("gex") and r["date"] <= hasta]
    d, g = f[-1]; ant = [x for _, x in f[-253:-1]]; p = 100 * sum(x < g for x in ant) / len(ant)
    return dict(fecha=d, pct=round(p, 1), estado="negativa" if g < 0 else "alta" if p >= 80 else "baja" if p <= 20 else "media")
def vix_de(texto, hasta):
    f = [(datetime.strptime(r["DATE"], "%m/%d/%Y").strftime("%Y-%m-%d"), float(r["CLOSE"])) for r in csv.DictReader(io.StringIO(texto))]
    return [v for d, v in f if d <= hasta][-1]
def diario_de(fechas, cierres, vix_texto, bordes):
    """Historia diaria para el panel de opciones: retorno de cada día, día normal (σ de 20 días) hasta ese día y grupo de VIX de ese día."""
    vx = {}
    try: vx = {datetime.strptime(x["DATE"], "%m/%d/%Y").strftime("%Y-%m-%d"): float(x["CLOSE"]) for x in csv.DictReader(io.StringIO(vix_texto))}
    except Exception as e: print("diario sin VIX:", e)
    r = [0.0] + [math.log(cierres[i] / cierres[i - 1]) for i in range(1, len(cierres))]; s, g = [], []
    for i in range(len(r)):
        if i < 20: s.append(0); g.append(-1); continue
        v = r[i - 19:i + 1]; m = sum(v) / 20; sd = math.sqrt(sum((x - m) ** 2 for x in v) / 19); s.append(round(sd, 5))
        x = vx.get(fechas[i]); g.append(sum(x / (sd * math.sqrt(252) * 100) > b for b in bordes) if x and sd > 0 else -1)
    return dict(desde=fechas[0], hasta=fechas[-1], r=[round(x, 5) for x in r], s=s, g=g)
BORDES = json.load(open("mapa_AMZN.json"))["bordes_vix"]; dj = None
if len(sys.argv) > 5:
    dix, vix = open(sys.argv[1]).read(), open(sys.argv[2]).read(); sigma, ayer, fecha = float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
    if len(sys.argv) > 6:
        f = [x for x in csv.DictReader(open(sys.argv[6]))]; dj = diario_de([x["date"] for x in f], [float(x["close"]) for x in f], vix, BORDES)
else:
    import yfinance as yf
    h = yf.Ticker("AMZN").history(period="3mo", interval="1d", auto_adjust=False)["Close"].dropna()
    ny = datetime.now(ZoneInfo("America/New_York"))
    if h.index[-1].strftime("%Y-%m-%d") == ny.strftime("%Y-%m-%d") and ny.hour * 60 + ny.minute < 16 * 60 + 10: h = h.iloc[:-1]      # la sesión de hoy aún no ha cerrado
    r = [math.log(h.iloc[i] / h.iloc[i - 1]) for i in range(len(h) - 20, len(h))]; m = sum(r) / 20
    sigma = math.sqrt(sum((x - m) ** 2 for x in r) / 19); ayer = float(h.iloc[-1]); fecha = h.index[-1].strftime("%Y-%m-%d"); dix = vix = None
    try:
        hh = yf.Ticker("AMZN").history(period="10y", interval="1d", auto_adjust=False)["Close"].dropna(); hh = hh[hh.index <= h.index[-1]]
    except Exception as e: hh = None; print("sin historia larga:", e)
    try: dix = baja("https://squeezemetrics.com/monitor/static/DIX.csv")
    except Exception as e: print("sin gamma:", e)
    try: vix = baja("https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv")
    except Exception as e: print("sin VIX:", e)
if not (0.003 < sigma < 0.15): sys.exit("σ fuera de rango: no se toca la página")
est = dict(sigma=round(sigma, 5), ayer=round(ayer, 2), fecha=fecha)
try: est["vix"] = vix_de(vix, fecha)
except Exception as e: print("VIX no leído:", e)
try: est["gamma"] = gamma_de(dix, fecha)
except Exception as e: print("gamma no leída:", e)
if len(sys.argv) <= 5 and hh is not None and len(hh) > 500: dj = diario_de([d.strftime("%Y-%m-%d") for d in hh.index], [float(x) for x in hh.values], vix, BORDES)
if dj: json.dump(dj, open("diario.json", "w"), separators=(",", ":")); print("diario", dj["desde"], "→", dj["hasta"], len(dj["r"]), "días")
json.dump(est, open("estado.json", "w")); print(est)
subprocess.check_call([sys.executable, "construye.py", "estado.json"])
