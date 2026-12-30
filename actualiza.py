"""Tarea de cada día: cierres de AMZN (día normal y último cierre), VIX, gamma del mercado, fecha de resultados,
la opción de fábrica (call del mes) y la calificación del propio mapa; reconstruye la página.
Si se le dan archivos (python actualiza.py DIX.csv VIX.csv sigma ayer fecha [precios.csv]) no sale a internet: sirve para probar."""
import csv, io, json, math, os, subprocess, sys, urllib.request
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
UA = {"User-Agent": "Mozilla/5.0 (mapa; uso personal)"}; R = 0.04
MAPA = json.load(open("mapa_AMZN.json")); BORDES = MAPA["bordes_vix"]
PUB = json.load(open("resultados_AMZN.json"))
def baja(url): return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode()
def N(x): return 0.5 * (1 + math.erf(x / math.sqrt(2)))
def bs_call(S, K, T, v):
    if T <= 0 or v <= 0: return max(S - K, 0)
    d1 = (math.log(S / K) + (R + v * v / 2) * T) / (v * math.sqrt(T)); return S * N(d1) - K * math.exp(-R * T) * N(d1 - v * math.sqrt(T))
def vol_impl(p, S, K, T):
    if not p > bs_call(S, K, T, 0.01) + 1e-6: return None
    a, b = 0.01, 6
    for _ in range(60):
        m = (a + b) / 2
        if bs_call(S, K, T, m) > p: b = m
        else: a = m
    return None if b > 5.9 else (a + b) / 2
def gamma_de(texto, hasta):
    f = [(r["date"], float(r["gex"])) for r in csv.DictReader(io.StringIO(texto)) if r.get("gex") and r["date"] <= hasta]
    d, g = f[-1]; ant = [x for _, x in f[-253:-1]]; p = 100 * sum(x < g for x in ant) / len(ant)
    return dict(fecha=d, pct=round(p, 1), estado="negativa" if g < 0 else "alta" if p >= 80 else "baja" if p <= 20 else "media")
def vix_dic(texto): return {datetime.strptime(x["DATE"], "%m/%d/%Y").strftime("%Y-%m-%d"): float(x["CLOSE"]) for x in csv.DictReader(io.StringIO(texto))}
def grupo_vix(v, sd): return sum(v / (sd * math.sqrt(252) * 100) > b for b in BORDES)
def diario_de(fechas, cierres, vx, pub):
    """Historia diaria para el panel de opciones: retorno de cada día, día normal (σ de 20 días) hasta ese día, grupo de VIX y si fue la sesión de reacción a resultados."""
    r = [0.0] + [math.log(cierres[i] / cierres[i - 1]) for i in range(1, len(cierres))]; s, g = [], []
    for i in range(len(r)):
        if i < 20: s.append(0); g.append(-1); continue
        v = r[i - 19:i + 1]; m = sum(v) / 20; sd = math.sqrt(sum((x - m) ** 2 for x in v) / 19); s.append(round(sd, 5))
        x = vx.get(fechas[i]); g.append(grupo_vix(x, sd) if x and sd > 0 else -1)
    e = [1 if i > 0 and fechas[i - 1] in pub else 0 for i in range(len(r))]
    return dict(desde=fechas[0], hasta=fechas[-1], r=[round(x, 5) for x in r], s=s, g=g, e=e)
def mensual(vencs, hoy, minimo=14):
    """El vencimiento mensual (tercer viernes) más cercano al que le queden al menos `minimo` días."""
    for v in sorted(vencs):
        d = date.fromisoformat(v)
        if 15 <= d.day <= 21 and d.weekday() in (3, 4) and (d - hoy).days >= minimo: return v
def opcion_de(tk, hoy, S, vivo, hora):
    venc = mensual(tk.options, hoy)
    if not venc: return None
    ch = tk.option_chain(venc); c = ch.calls; T = ((date.fromisoformat(venc) - hoy).days + 0.3) / 365; fil = []
    num = lambda x: float(x) if x == x and x is not None else 0.0
    # El precio de la acción que corresponde a estas cotizaciones (van con unos 15 minutos de retraso y la acción no): se saca de la propia cadena,
    # con calls y puts del mismo strike (paridad). Sin esto, si la acción se movió en esos minutos, la volatilidad sale torcida.
    S_op = S
    if vivo:
        pu = {float(o["strike"]): (num(o.get("bid")), num(o.get("ask"))) for _, o in ch.puts.iterrows()}; par = []
        for _, o in c.iterrows():
            K = float(o["strike"]); b, a = num(o.get("bid")), num(o.get("ask")); pb, pa = pu.get(K, (0, 0))
            if abs(K / S - 1) < 0.03 and b > 0 and a > 0 and pb > 0 and pa > 0 and (a - b) / a < 0.2 and (pa - pb) / pa < 0.2: par.append((a + b) / 2 - (pa + pb) / 2 + K * math.exp(-R * T))
        if len(par) >= 2:
            par.sort(); med = par[len(par) // 2]
            if abs(med / S - 1) < 0.03: S_op = med
    for _, o in c.iterrows():
        K = float(o["strike"])
        if abs(K / S - 1) > 0.085: continue
        b, a, u = num(o.get("bid")), num(o.get("ask")), num(o.get("lastPrice")); bien = vivo and a > 0 and b > 0 and (a - b) / a < 0.25
        p = (a + b) / 2 if bien else u
        v = vol_impl(p, S_op, K, T) if p > 0 else None
        if v and 0.08 < v < 1.5: fil.append([K, round(v, 4), round(b, 2) if bien else None, round(a, 2) if bien else None])
    return dict(venc=venc, S=round(S_op, 2), S_yahoo=round(S, 2), vivo=vivo, hora=hora, strikes=fil) if len(fil) >= 3 else None
def busca(b, z): return sum(z > x for x in b)
def prob_fijos(m, z):
    t = MAPA["tabla_fijos"][min(len(MAPA["ms"]) - 1, m // MAPA["paso"])]; return t["p"][busca(t["b"], z)] if t["b"] else t["p"][0]
def califica(tk, fechas, cierres, vx, pub, previa):
    """El mapa se califica solo: para cada sesión terminada, ¿cayó el cierre dentro de las franjas que el mapa daba al abrir y a las 12:00?
    ¿Acertó el camino más probable de las 10:00 y de las 12:00 dónde terminaba el día? ¿Y el 'cierra en verde' cuando la apertura lo decía claro?"""
    b = tk.history(period="60d", interval="5m", auto_adjust=False); b.index = b.index.tz_convert("America/New_York")
    ya = {x["f"]: x for x in previa}; idx = {f: i for i, f in enumerate(fechas)}; r = [0.0] + [math.log(cierres[i] / cierres[i - 1]) for i in range(1, len(cierres))]
    for f, d in b.groupby(b.index.strftime("%Y-%m-%d")):
        i = idx.get(f)
        if i is None or i < 25 or len(d) < 76: continue
        v = r[i - 20:i]; m = sum(v) / 20; sd = math.sqrt(sum((x - m) ** 2 for x in v) / 19); x = vx.get(fechas[i - 1]); reac = fechas[i - 1] in pub
        se = sd * (MAPA["factor_vix"][grupo_vix(x, sd)] if x else 1) * (MAPA["factor_resultados"] if reac else 1)
        p0 = float(d["Open"].iloc[0]); c = float(cierres[i]); z0 = math.log(c / p0) / se; q = MAPA["cono"][0]["q"][-1]; hm = d.index.strftime("%H:%M")
        am = d[hm < "12:00"]; pm = float(am["Close"].iloc[-1]); serie = [p0] + [float(y) for y in am["Close"]]
        mi = MAPA["ms"].index(150); rango = math.log(max(serie) / min(serie)) / se; bo = MAPA["bordes_rango"][mi]; mu = MAPA["mult"][mi][0 if rango < bo[0] else 1 if rango < bo[1] else 2]
        zm = math.log(c / pm) / se; qm = [y * mu for y in MAPA["cono"][mi]["q"][-1]]
        dentro = lambda z, qq: [int(qq[2] < z < qq[4]), int(qq[1] < z < qq[5]), int(qq[0] < z < qq[6])]
        fin = busca(MAPA["corte_fin"], z0); k = []
        for hora, mm in (("10:00", 30), ("12:00", 150)):
            pr = prob_fijos(mm, math.log(float(d[hm < hora]["Close"].iloc[-1]) / p0) / se); f3 = [sum(pr[j::3]) for j in range(3)]; k.append(int(f3.index(max(f3)) == fin))
        pv = MAPA["verde"]["p"][busca(MAPA["verde"]["b"], math.log(p0 / cierres[i - 1]) / sd)]; ve = None if 0.4 < pv < 0.6 else int((pv > 0.5) == (c > cierres[i - 1]))
        ya[f] = dict(f=f, p0=round(p0, 2), c=round(c, 2), lo=round(p0 * math.exp(se * q[1]), 2), hi=round(p0 * math.exp(se * q[5]), 2), a=dentro(z0, q), d=dentro(zm, qm), k=k, v=ve, fin=fin)
    return [ya[x] for x in sorted(ya)]
def hoy_de(tk, hoy):
    """Las velas de 5 minutos de la sesión de hoy, para que la página muestre el recorrido aunque se abra tarde."""
    b = tk.history(period="1d", interval="5m", auto_adjust=False)
    if not len(b): return None
    b.index = b.index.tz_convert("America/New_York"); b = b[b.index.strftime("%Y-%m-%d") == hoy.isoformat()]; b = b[(b.index.strftime("%H:%M") >= "09:30") & (b.index.strftime("%H:%M") < "16:00")]
    if not len(b): return None
    sal = dict(fecha=hoy.isoformat(), p0=round(float(b["Open"].iloc[0]), 2), p=[[min(389, (t.hour * 60 + t.minute - 570) + 4), round(float(c), 2)] for t, c in zip(b.index, b["Close"])])
    try:                                                   # el Nasdaq (QQQ) de hoy, para separar lo que es del mercado de lo que es propio de Amazon
        import yfinance as yf
        q = yf.Ticker("QQQ").history(period="1d", interval="5m", auto_adjust=False); q.index = q.index.tz_convert("America/New_York")
        q = q[(q.index.strftime("%Y-%m-%d") == hoy.isoformat()) & (q.index.strftime("%H:%M") >= "09:30") & (q.index.strftime("%H:%M") < "16:00")]
        if len(q): sal.update(q0=round(float(q["Open"].iloc[0]), 2), q=[[min(389, (t.hour * 60 + t.minute - 570) + 4), round(float(c), 2)] for t, c in zip(q.index, q["Close"])])
    except Exception as e: print("Nasdaq de hoy no leído:", e)
    return sal
dj = None; est = {}
if len(sys.argv) > 5:
    dix, vix = open(sys.argv[1]).read(), open(sys.argv[2]).read(); sigma, ayer, fecha = float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]; vx = vix_dic(vix)
    if len(sys.argv) > 6:
        f = [x for x in csv.DictReader(open(sys.argv[6]))]; dj = diario_de([x["date"] for x in f], [float(x["close"]) for x in f], vx, set(PUB["fechas"]))
    if os.path.exists("estado.json"): est = {k: v for k, v in json.load(open("estado.json")).items() if k in ("opcion", "calif", "hoy")}
else:
    import yfinance as yf
    tk = yf.Ticker("AMZN"); ny = datetime.now(ZoneInfo("America/New_York")); hoy = ny.date(); minuto = ny.hour * 60 + ny.minute
    hh = tk.history(period="10y", interval="1d", auto_adjust=False)["Close"].dropna(); h = hh
    en_sesion = h.index[-1].strftime("%Y-%m-%d") == hoy.isoformat() and minuto < 16 * 60 + 10
    if en_sesion: h = h.iloc[:-1]                                                             # la sesión de hoy aún no ha cerrado
    r = [math.log(h.iloc[i] / h.iloc[i - 1]) for i in range(len(h) - 20, len(h))]; m = sum(r) / 20
    sigma = math.sqrt(sum((x - m) ** 2 for x in r) / 19); ayer = float(h.iloc[-1]); fecha = h.index[-1].strftime("%Y-%m-%d"); dix = vix = None; vx = {}
    try: dix = baja("https://squeezemetrics.com/monitor/static/DIX.csv")
    except Exception as e: print("sin gamma:", e)
    try: vix = baja("https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"); vx = vix_dic(vix)
    except Exception as e: print("sin VIX:", e)
    try:                                                                                      # próxima fecha de resultados
        cal = tk.calendar; prox = cal.get("Earnings Date") if isinstance(cal, dict) else None
        for d in (prox or []):
            s = d.isoformat()[:10]
            if s >= hoy.isoformat() and all(abs((date.fromisoformat(x) - d).days) > 20 for x in PUB["fechas"]): PUB["fechas"].append(s); print("fecha de resultados nueva:", s)
            elif s >= hoy.isoformat():
                cerca = [x for x in PUB["fechas"] if abs((date.fromisoformat(x) - d).days) <= 20 and x >= hoy.isoformat()]
                if cerca and cerca[0] != s: PUB["fechas"][PUB["fechas"].index(cerca[0])] = s; print("fecha de resultados corregida:", cerca[0], "→", s)
        PUB["fechas"].sort(); json.dump(PUB, open("resultados_AMZN.json", "w"), ensure_ascii=False, indent=0)
    except Exception as e: print("resultados no leídos:", e)
    pub = set(PUB["fechas"]); fs = [d.strftime("%Y-%m-%d") for d in h.index]; cs = [float(x) for x in h.values]
    if len(h) > 500: dj = diario_de(fs, cs, vx, pub)
    previo = json.load(open("estado.json")) if os.path.exists("estado.json") else {}
    try:
        vivo = en_sesion and 9 * 60 + 50 <= minuto; S = float(hh.iloc[-1]) if vivo else ayer
        op = opcion_de(tk, hoy, S, vivo, ny.strftime("%H:%M")); ant = previo.get("opcion")
        # Fuera de la sesión Yahoo solo deja el último precio negociado de cada opción, que es peor dato que la compra/venta de la última lectura en vivo:
        # se conserva esa lectura mientras sea del mismo vencimiento.
        if op and not vivo and ant and ant.get("vivo") and ant.get("venc") == op["venc"] and ant["venc"] >= hoy.isoformat(): op = ant
        est["opcion"] = op or ant; print("opción de fábrica:", op and (op["venc"], "S de la cadena", op["S"], "S de Yahoo", op["S_yahoo"], op["vivo"], len(op["strikes"]), [x for x in op["strikes"] if abs(x[0] / op["S"] - 1) < 0.012]))
    except Exception as e: est["opcion"] = previo.get("opcion"); print("opción no leída:", e)
    try:
        cal = califica(tk, fs, cs, vx, pub, json.load(open("calificacion.json")) if os.path.exists("calificacion.json") else [])
        json.dump(cal, open("calificacion.json", "w"), separators=(",", ":"))
        ck = [x for x in cal if "k" in x]; cv = [x for x in ck if x.get("v") is not None]
        est["calif"] = dict(n=len(cal), desde=cal[0]["f"], hasta=cal[-1]["f"], a=[sum(x["a"][k] for x in cal) for k in range(3)], d=[sum(x["d"][k] for x in cal) for k in range(3)], ult=cal[-1],
                            nk=len(ck), k=[sum(x["k"][j] for x in ck) for j in range(2)], nv=len(cv), v=sum(x["v"] for x in cv)) if cal else None
        print("calificación:", est["calif"])
    except Exception as e: est["calif"] = previo.get("calif"); print("calificación no hecha:", e)
if len(sys.argv) <= 5:
    try: est["hoy"] = hoy_de(tk, hoy) if en_sesion or minuto >= 16 * 60 else None
    except Exception as e: print("velas de hoy no leídas:", e)
if not (0.003 < sigma < 0.15): sys.exit("σ fuera de rango: no se toca la página")
est.update(sigma=round(sigma, 5), ayer=round(ayer, 2), fecha=fecha, resultados=[x for x in PUB["fechas"] if x >= (date.fromisoformat(fecha) - timedelta(days=7)).isoformat()])
if vx: est["vix"] = max((d, v) for d, v in vx.items() if d <= fecha)[1]
try: est["gamma"] = gamma_de(dix, fecha)
except Exception as e: print("gamma no leída:", e)
if dj: json.dump(dj, open("diario.json", "w"), separators=(",", ":")); print("diario", dj["desde"], "→", dj["hasta"], len(dj["r"]), "días")
json.dump(est, open("estado.json", "w")); print({k: v for k, v in est.items() if k not in ("opcion", "hoy")}, "velas de hoy:", est.get("hoy") and len(est["hoy"]["p"]))
subprocess.check_call([sys.executable, "construye.py", "estado.json"])
