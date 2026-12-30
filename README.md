# Mapa de probabilidades · AMZN

Página: https://yunior11.github.io/mapa/

- `plantilla.html`: la página (gráfico, abanico desde el precio de ahora, tablas).
- `mapa_AMZN.json`: las frecuencias medidas en la historia minuto a minuto (lo produce `motor_mapa.py`; los datos de un minuto no están aquí).
- `actualiza.py` + `.github/workflows/actualiza.yml`: cada mañana lee el último cierre, el día normal, el VIX y la gamma del mercado, y reconstruye `index.html`.
- `construye.py`: junta plantilla + mapa + estado del día.

No es una recomendación de inversión.
