"""Verifica únicamente métricas derivadas de conteos agregados."""
import csv, math
from pathlib import Path
p = Path(__file__).resolve().parents[1] / "resultados/metricas_agregadas.csv"
with p.open(encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
for r in rows:
    tn, fp, fn, tp, n = (int(r[k]) for k in ("TN", "FP", "FN", "TP", "n"))
    assert tn+fp+fn+tp == n
    recall, esp = tp/(tp+fn), tn/(tn+fp)
    checks = dict(accuracy=(tn+tp)/n, precision=tp/(tp+fp), recall=recall,
        especificidad=esp, f1=2*tp/(2*tp+fp+fn), balanced_accuracy=(recall+esp)/2,
        mayoritaria=max(tn+fp,tp+fn)/n)
    for k,v in checks.items():
        assert math.isclose(v,float(r[k]),abs_tol=1e-9), (r["modelo"],k)
    print(r["modelo"], "OK")
print("Métricas de conteos verificadas; AUC no recalculado.")
