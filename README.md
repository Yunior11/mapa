# Mapa de probabilidades · AMZN

Página: https://yunior11.github.io/mapa/

- `plantilla.html`: la página (gráfico en vivo, caminos reales desde el precio de ahora, la opción del mes).
- `mapa_AMZN.json`: frecuencias medidas en la historia minuto a minuto, 9 caminos fijos y 120 caminos de muestra sin fecha, en "días normales" (lo produce `motor_mapa.py`; las velas de un minuto no están aquí).
- `actualiza.py` + `.github/workflows/actualiza.yml`: varias veces al día lee el último cierre, el día normal, el VIX, la gamma, la fecha de resultados y la call del mes; califica el día anterior (`calificacion.json`) y reconstruye `index.html`.
- `construye.py`: junta plantilla + mapa + estado del día.

No es una recomendación de inversión.
