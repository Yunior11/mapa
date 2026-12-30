"""Junta la plantilla, el mapa y el estado del día en una sola página (mapa/index.html). Uso: python mapa/construye.py [sigma] [cierre_ayer] [fecha]"""
import json, os, sys
A = os.path.dirname(os.path.abspath(__file__)); m = open(os.path.join(A, "mapa_AMZN.json")).read(); mj = json.loads(m)
est = dict(sigma=float(sys.argv[1]) if len(sys.argv) > 1 else mj["sigma_ultima"], ayer=float(sys.argv[2]) if len(sys.argv) > 2 else None, fecha=sys.argv[3] if len(sys.argv) > 3 else "")
h = open(os.path.join(A, "plantilla.html")).read().replace("/*MAPA*/null", m).replace('/*ESTADO*/{sigma:0.015,ayer:null,fecha:""}', json.dumps(est))
open(os.path.join(A, "index.html"), "w").write(h); print("index.html", len(h) // 1024, "KB", est)
