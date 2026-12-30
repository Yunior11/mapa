"""Junta la plantilla, el mapa y el estado del día en una sola página (index.html).
Uso: python construye.py estado.json   (o sin argumentos: usa estado.json si existe)"""
import json, os, sys
A = os.path.dirname(os.path.abspath(__file__)); m = open(os.path.join(A, "mapa_AMZN.json")).read()
ruta = sys.argv[1] if len(sys.argv) > 1 else os.path.join(A, "estado.json")
est = json.load(open(ruta)) if os.path.exists(ruta) else dict(sigma=0.015, ayer=None, fecha="")
dj = os.path.join(A, "diario.json"); dia = open(dj).read() if os.path.exists(dj) else "null"
h = open(os.path.join(A, "plantilla.html")).read().replace("/*MAPA*/null", m).replace("/*DIARIO*/null", dia).replace('/*ESTADO*/{sigma:0.015,ayer:null,fecha:""}', json.dumps(est))
open(os.path.join(A, "index.html"), "w").write(h); print("index.html", len(h) // 1024, "KB", est)
