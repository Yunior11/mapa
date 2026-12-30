"""Tarea de cada mañana: lee los cierres diarios de AMZN, calcula el 'día normal' (σ de 20 días) y el último cierre, y reconstruye la página."""
import math, subprocess, sys
from datetime import datetime
from zoneinfo import ZoneInfo
import yfinance as yf
h = yf.Ticker("AMZN").history(period="3mo", interval="1d", auto_adjust=False)["Close"].dropna()
ny = datetime.now(ZoneInfo("America/New_York"))
if h.index[-1].strftime("%Y-%m-%d") == ny.strftime("%Y-%m-%d") and ny.hour * 60 + ny.minute < 16 * 60 + 10: h = h.iloc[:-1]      # la sesión de hoy aún no ha cerrado
r = [math.log(h.iloc[i] / h.iloc[i - 1]) for i in range(len(h) - 20, len(h))]; m = sum(r) / 20
sigma = math.sqrt(sum((x - m) ** 2 for x in r) / 19); ayer = float(h.iloc[-1]); fecha = h.index[-1].strftime("%Y-%m-%d")
print("día normal", round(sigma * 100, 3), "% · último cierre", round(ayer, 2), fecha)
if not (0.003 < sigma < 0.15): sys.exit("σ fuera de rango: no se toca la página")
subprocess.check_call([sys.executable, "construye.py", f"{sigma:.5f}", f"{ayer:.2f}", fecha])
