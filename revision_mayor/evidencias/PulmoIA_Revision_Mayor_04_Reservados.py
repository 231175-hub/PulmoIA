# -*- coding: utf-8 -*-
"""Analisis retrospectivo de predicciones congeladas V4-RC1.
No entrena, ajusta umbrales ni exporta identificadores de participantes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile
from datetime import datetime

import numpy as np
import pandas as pd

SEMILLA = 42
N_BOOT = 5000
MIEMBRO = "PulmoIA_V4/Evaluacion_Reservados/predicciones_reservados_privadas.csv"
TELEFONOS = ["a", "b", "c"]
PARES = [("a", "b"), ("a", "c"), ("b", "c")]
METRICAS_CLAS = ["sensibilidad", "especificidad", "accuracy", "balanced_accuracy", "precision", "f1"]
BASE = Path.home() / "Downloads"


def ci(samples):
    samples = np.asarray(samples, dtype=float)
    valid = samples[np.isfinite(samples)]
    if not len(valid):
        return np.nan, np.nan, 0
    lo, hi = np.percentile(valid, [2.5, 97.5])
    return float(lo), float(hi), len(valid)


def registro(base, valor, replicas):
    lo, hi, n = ci(replicas)
    return {**base, "valor": float(valor), "ic95_inf": lo, "ic95_sup": hi, "replicas_validas": n}


def division(x, y):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    return np.divide(x, y, out=np.full(np.broadcast_shapes(x.shape, y.shape), np.nan), where=y != 0)


def ejecutar(args):
    print("=" * 72)
    print("PULMOIA - EVALUACION RETROSPECTIVA V4-RC1")
    print("=" * 72)
    with zipfile.ZipFile(args.zip) as z:
        raw = z.read(MIEMBRO)
    from io import BytesIO
    df = pd.read_csv(BytesIO(raw), dtype={"barcode": "string"})
    requeridas = ["barcode", "particion", "etiqueta", "probabilidad_clinica", "prediccion_clinica"]
    for t in TELEFONOS:
        requeridas += [f"probabilidad_phone_{t}", f"prediccion_phone_{t}", f"score_audio_phone_{t}"]
    faltantes = set(requeridas) - set(df.columns)
    if faltantes:
        raise ValueError(f"Columnas faltantes: {sorted(faltantes)}")
    df = df[requeridas].copy()
    if df.isna().any().any() or df.barcode.str.strip().eq("").any():
        raise ValueError("Faltantes o identificadores vacios en columnas requeridas.")
    if df.barcode.duplicated().any() or len(df) != 120:
        raise ValueError("No hay exactamente 120 participantes unicos.")
    for col in requeridas[2:]:
        df[col] = pd.to_numeric(df[col], errors="raise")
        if not np.isfinite(df[col]).all():
            raise ValueError(f"Valor no finito en {col}.")
        if col.startswith("probabilidad") and not df[col].between(0, 1).all():
            raise ValueError(f"Puntuacion fuera de [0,1] en {col}.")
        if (col.startswith("prediccion") or col == "etiqueta") and not df[col].isin([0, 1]).all():
            raise ValueError(f"Valores no binarios en {col}.")
    y = df.etiqueta.to_numpy(dtype=int)
    pos, neg = y == 1, y == 0
    np_, nn_ = int(pos.sum()), int(neg.sum())
    if (np_, nn_) != (22, 98):
        raise ValueError("Etiquetas no coinciden con 22 positivos y 98 negativos del manuscrito.")
    particiones = df.groupby("particion", dropna=False).etiqueta.agg(pacientes="size", positivos="sum")
    if len(particiones) != 2 or not (particiones.pacientes.eq(60) & particiones.positivos.eq(11)).all():
        raise ValueError("Las particiones no coinciden con 60 participantes y 11 positivos por grupo.")
    print("\nINTEGRIDAD [OK]")
    print("Participantes:", len(df), "| TB+: ", np_, "| TB-: ", nn_)
    print(particiones.to_string())
    sha = hashlib.sha256(raw).hexdigest()
    print("SHA256 del CSV:", sha)
    rng = np.random.default_rng(SEMILLA)
    cp = rng.multinomial(np_, np.full(np_, 1/np_), size=N_BOOT).astype(float)
    cn = rng.multinomial(nn_, np.full(nn_, 1/nn_), size=N_BOOT).astype(float)
    counts = np.empty((N_BOOT, len(y)))
    counts[:, pos] = cp
    counts[:, neg] = cn

    def media(v):
        return counts @ np.asarray(v, dtype=float) / len(y)

    def media_pos(v):
        return cp @ np.asarray(v, dtype=float)[pos] / np_

    def media_neg(v):
        return cn @ np.asarray(v, dtype=float)[neg] / nn_

    resultados = {}
    conf = []
    def guardar(mod, tel, met, valor, boot):
        resultados[(mod,tel,met)] = (float(valor), np.asarray(boot,dtype=float))

    def rama(mod, tel, score, prob=None, pred=None):
        sp, sn = score[pos], score[neg]
        wins = (sp[:, None] > sn[None, :]).astype(float) + .5*(sp[:,None] == sn[None,:])
        guardar(mod,tel,"auc",wins.mean(), ((cp @ wins)*cn).sum(axis=1)/(np_*nn_))
        if prob is not None:
            e = (prob-y)**2
            guardar(mod,tel,"brier",e.mean(),media(e))
        if pred is not None:
            tp, tn = int(pred[pos].sum()), int((1-pred[neg]).sum())
            fp, fn = nn_-tn, np_-tp
            conf.append({"modalidad":mod,"telefono":tel,"TP":tp,"TN":tn,"FP":fp,"FN":fn})
            sens, esp = tp/np_, tn/nn_
            sb, eb = media_pos(pred), media_neg(1-pred)
            for m, v, b in [
                ("sensibilidad",sens,sb),("especificidad",esp,eb),
                ("accuracy",(tp+tn)/len(y),(np_*sb+nn_*eb)/len(y)),
                ("balanced_accuracy",(sens+esp)/2,(sb+eb)/2),
                ("precision",division(tp,tp+fp),division(np_*sb,np_*sb+nn_*(1-eb))),
                ("f1",division(2*tp,2*tp+fp+fn),division(2*np_*sb,2*np_*sb+nn_*(1-eb)+np_*(1-sb)))
            ]:
                guardar(mod,tel,m,v,b)

    p_cl = df.probabilidad_clinica.to_numpy(float)
    d_cl = df.prediccion_clinica.to_numpy(int)
    rama("clinica","compartida",p_cl,p_cl,d_cl)
    for t in TELEFONOS:
        a = df[f"score_audio_phone_{t}"].to_numpy(float)
        p = df[f"probabilidad_phone_{t}"].to_numpy(float)
        d = df[f"prediccion_phone_{t}"].to_numpy(int)
        rama("audio",t,a)
        rama("fusion",t,p,p,d)
    for mod in ["audio","fusion"]:
        for met in ["auc","brier"]+METRICAS_CLAS:
            keys = [(mod,t,met) for t in TELEFONOS]
            if all(k in resultados for k in keys):
                vals, boots = zip(*(resultados[k] for k in keys))
                # Promedio aritmetico por telefono preservando el pareamiento.
                guardar(mod,"macro",met,np.mean(vals),np.mean(boots,axis=0))
    filas = [registro({"modalidad":m,"telefono":t,"metrica":k},v,b) for (m,t,k),(v,b) in resultados.items()]
    tabla = pd.DataFrame(filas)
    comparaciones = []
    def delta(k1,k0):
        v1,b1=resultados[k1]; v0,b0=resultados[k0]
        comparaciones.append(registro({"modalidad_1":k1[0],"telefono_1":k1[1],"modalidad_0":k0[0],"telefono_0":k0[1],"metrica":k1[2]},v1-v0,b1-b0))
    for t in TELEFONOS+["macro"]:
        delta(("audio",t,"auc"),("clinica","compartida","auc"))
        delta(("fusion",t,"auc"),("audio",t,"auc"))
        for met in ["auc","brier"]+METRICAS_CLAS:
            delta(("fusion",t,met),("clinica","compartida",met))
    for a,b in PARES:
        delta(("audio",b,"auc"),("audio",a,"auc"))
        for met in ["auc","brier"]+METRICAS_CLAS:
            delta(("fusion",b,met),("fusion",a,met))

    estabilidad = []
    acuerdos = {}
    def est(mod,par,met,v,boot):
        estabilidad.append(registro({"modalidad":mod,"par":par,"metrica":met},v,boot))
    def corr_boot(a,b):
        ma, mb = media(a), media(b)
        va, vb = np.maximum(media(a*a)-ma*ma,0), np.maximum(media(b*b)-mb*mb,0)
        return np.clip(division(media(a*b)-ma*mb,np.sqrt(va*vb)),-1,1)
    def corr_puntual(a,b):
        if np.std(a)==0 or np.std(b)==0: return np.nan
        return np.corrcoef(a,b)[0,1]

    for a,b in PARES:
        par=f"{a.upper()}-{b.upper()}"
        ac1=df[f"score_audio_phone_{a}"].to_numpy(float)
        ac2=df[f"score_audio_phone_{b}"].to_numpy(float)
        pf1=df[f"probabilidad_phone_{a}"].to_numpy(float)
        pf2=df[f"probabilidad_phone_{b}"].to_numpy(float)
        df1=df[f"prediccion_phone_{a}"].to_numpy(int)
        df2=df[f"prediccion_phone_{b}"].to_numpy(int)
        for mod,x1,x2 in [("audio",ac1,ac2),("fusion",pf1,pf2)]:
            dif=np.abs(x1-x2)
            est(mod,par,"pearson_score",corr_puntual(x1,x2),corr_boot(x1,x2))
            # Las unidades de los scores acusticos no son probabilidades.
            est(mod,par,"diferencia_absoluta_media_score",dif.mean(),media(dif))
        acuerdo=(df1==df2).astype(float)
        acuerdos[par]=acuerdo
        est("fusion",par,"concordancia_clasificacion",acuerdo.mean(),media(acuerdo))
        # La prediccion clinica es una sola columna, compartida; no se simula
        # una evaluacion independiente con tres telefonos.
        est("clinica_compartida_por_construccion",par,"concordancia_clasificacion",1.,np.ones(N_BOOT))
    ref=(acuerdos["A-B"]+acuerdos["A-C"])/2
    est("fusion","promedio A-B/A-C","concordancia_clasificacion",ref.mean(),media(ref))
    for a,b in [("A-B","A-C"),("A-B","B-C"),("A-C","B-C")]:
        d=acuerdos[a]-acuerdos[b]
        est("fusion",f"{a} menos {b}","delta_concordancia_pareada",d.mean(),media(d))
    est("fusion_vs_clinica_compartida","promedio A-B/A-C","delta_concordancia_pareada",ref.mean()-1,media(ref)-1)

    print("\nMETRICAS PUNTUALES E IC95 (FRACCIONES; no porcentajes)")
    print(tabla[tabla.metrica.isin(["auc","brier","sensibilidad","especificidad"])].round(6).to_string(index=False))
    dfconf=pd.DataFrame(conf)
    print("\nMATRICES DE CONFUSION")
    print(dfconf.to_string(index=False))
    dfcomp=pd.DataFrame(comparaciones)
    print("\nCOMPARACIONES PAREADAS MACRO (modalidad 1 menos modalidad 0)")
    print(dfcomp[(dfcomp.telefono_1=="macro") & dfcomp.metrica.isin(["auc","brier","sensibilidad","especificidad"])].round(6).to_string(index=False))
    dfest=pd.DataFrame(estabilidad)
    print("\nESTABILIDAD POR TELEFONO")
    print(dfest.round(6).to_string(index=False))

    # Comparacion con las cifras redondeadas preexistentes en el manuscrito.
    esperado={("audio","a","auc"):0.7319,("audio","b","auc"):0.7709,("audio","c","auc"):0.7463,
              ("fusion","a","auc"):0.6039,("fusion","b","auc"):0.6104,("fusion","c","auc"):0.6076,
              ("clinica","compartida","auc"):0.5582,
              ("audio","macro","auc"):0.7497,("fusion","macro","auc"):0.6073,
              ("clinica","compartida","brier"):0.2510,("fusion","a","brier"):0.2279,
              ("fusion","b","brier"):0.2326,("fusion","c","brier"):0.2238}
    validacion=[]
    for k,e in esperado.items():
        valor=resultados[k][0]
        # AUC redondeado a 4 decimales, promedio publicado tambien redondeado.
        ok=abs(valor-e)<=0.00011
        validacion.append({"modalidad":k[0],"telefono":k[1],"metrica":k[2],"recalculado":valor,"publicado_redondeado":e,"coincide":bool(ok)})
    for mod,t,tp,tn in [("clinica","compartida",17,28),("fusion","a",17,37),("fusion","b",17,35),("fusion","c",17,38)]:
        r=dfconf[(dfconf.modalidad==mod)&(dfconf.telefono==t)].iloc[0]
        for met,valor,e in [("TP",int(r.TP),tp),("TN",int(r.TN),tn)]:
            validacion.append({"modalidad":mod,"telefono":t,"metrica":met,"recalculado":valor,"publicado_redondeado":e,"coincide":valor==e})
    validacion.append({"modalidad":"fusion","telefono":"promedio A-B/A-C","metrica":"concordancia","recalculado":ref.mean(),"publicado_redondeado":.9875,"coincide":abs(ref.mean()-.9875)<1e-10})
    dfval=pd.DataFrame(validacion)
    print("\nREPRODUCCION DE CIFRAS DEL MANUSCRITO")
    print(dfval.round(6).to_string(index=False))
    ok=bool(dfval.coincide.all())
    print("Coincidencia de todas las comprobaciones:", "SI" if ok else "NO: REVISAR ANTES DE INCORPORAR")

    # Solo se guardan datos agregados. No se escribe df ni su barcode.
    salida=args.salida / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    salida.mkdir(parents=True,exist_ok=False)
    for n,t in [("metricas_ic95.csv",tabla),("matrices_confusion.csv",dfconf),("comparaciones_pareadas.csv",dfcomp),
                ("estabilidad_multidispositivo.csv",dfest),("verificacion_manuscrito.csv",dfval)]:
        t.to_csv(salida/n,index=False,encoding="utf-8-sig",float_format="%.9f")
    (salida/"metodologia.json").write_text(json.dumps({
        "version":"V4-RC1","cohorte":"evaluacion retrospectiva excluida del entrenamiento directo; no independiente",
        "n":120,"positivos":np_,"negativos":nn_,"semilla":SEMILLA,"bootstrap_replicas":N_BOOT,
        "bootstrap":"estratificado por clase, unidad participante, mismas muestras para ramas y telefonos; IC percentiles 2.5 y 97.5",
        "macro":"media aritmetica de metricas por telefono dentro de cada replica pareada",
        "restricciones":"predicciones congeladas; sin ajuste de umbral; audio solo AUC y estabilidad continua (sin umbral/calibrador); clinica compartida por construccion; IC descriptivos no ajustados por multiplicidad y condicionados a predicciones guardadas",
        "sha256_csv":sha,"reproduccion_manuscrito_coincide":ok},ensure_ascii=False,indent=2),encoding="utf-8")
    print("\nRESULTADOS AGREGADOS GUARDADOS EN:")
    print(salida)
    print("Sin identificadores ni filas individuales exportadas.")
    print("ANALISIS FINALIZADO")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--zip",type=Path,default=BASE/"PulmoIA_V4_Investigacion_Privada_R3.zip")
    p.add_argument("--salida",type=Path,default=BASE/"PulmoIA_Revision_Mayor_Reservados")
    ejecutar(p.parse_args())
