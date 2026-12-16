"""Comprueba integridad del candidato sin extraer ni deserializar archivos."""
import argparse, hashlib, json, zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("respaldo");args=p.parse_args()
base="PulmoIA_V4/PulmoIA_V4_Candidato/"
ref=json.loads((Path(__file__).resolve().parents[1]/"config/sha256.json").read_text())
with zipfile.ZipFile(args.respaldo) as z:
    for name, expected in ref.items():
        actual=hashlib.sha256(z.read(base+name)).hexdigest()
        if actual!=expected: raise SystemExit(f"Hash distinto: {name}")
        print(name,"OK")
print("Integridad del candidato verificada; no se ha ejecutado inferencia.")
