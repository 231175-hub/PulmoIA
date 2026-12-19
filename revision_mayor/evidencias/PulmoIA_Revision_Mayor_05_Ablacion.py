import io, zipfile, hashlib, json
from pathlib import Path
from datetime import datetime
import numpy as np
import pandas as pd
import joblib
from sklearn.metrics import roc_auc_score

ROOT=Path.home()/'Downloads'
PREFIX='PulmoIA_V4/Evaluacion_Reservados/'
with zipfile.ZipFile(ROOT/'PulmoIA_V4_RC1.zip') as z:
    raw=z.read('PulmoIA_V4_Candidato/modelo_pulmoia_v4_rc1.joblib')
assert hashlib.sha256(raw).hexdigest()=='fc774b0c79dbbd6602f939efb58f79193fd25085438191edf92dfd023cf08367'
m=joblib.load(io.BytesIO(raw))
with zipfile.ZipFile(ROOT/'PulmoIA_V4_Investigacion_Privada_R3.zip') as z:
    raw=z.read(PREFIX+'predicciones_reservados_privadas.csv')
    assert hashlib.sha256(raw).hexdigest()=='84fd1e46ad19aedd6cd2a37fa99ef4b13f48125bf5050cfbc6aa255cb5a07632'
    d=pd.read_csv(io.BytesIO(raw))
    def load(n): return np.load(io.BytesIO(z.read(PREFIX+n)),allow_pickle=False)
    x=load('X_clinica_reservados.npy')
    a=[load('X_hear_reservados_phone_'+p+'.npy') for p in 'abc']
y=d.etiqueta.to_numpy(); assert len(d)==120 and d.barcode.nunique()==120 and set(y)=={0,1} and y.sum()==22
assert x.shape==(120,5) and not np.isinf(x).any() and np.isnan(x).sum()==8
assert all(v.shape==(120,512) and np.isfinite(v).all() for v in a)
assert m['peso_audio']==.25 and m['peso_clinica']==.75
for k in ['modelo_audio','modelo_clinica','calibrador_fusion','calibrador_clinico']:
    assert np.array_equal(m[k].classes_,[0,1]), k
A=np.column_stack([m['modelo_audio'].decision_function(v) for v in a]); C=m['modelo_clinica'].decision_function(x)
mu=np.asarray(m['media_scores']); sd=np.asarray(m['escala_scores']); assert mu.shape==sd.shape==(2,) and (sd>0).all()
# Verify the presumed audio/clinical ordering against archived predictions before proceeding.
AZ=(A-mu[0])/sd[0]; CZ=(C-mu[1])/sd[1]
F=.25*AZ+.75*CZ[:,None]
cal=lambda model,s:model.predict_proba(np.asarray(s).reshape(-1,1))[:,1]
ref=d[[f'probabilidad_phone_{p}' for p in 'abc']].to_numpy()
pr=cal(m['calibrador_fusion'],F).reshape(F.shape)
err=np.max(np.abs(pr-ref)); print('ERROR MAXIMO FUSION:',err)
assert np.allclose(pr,ref,atol=1e-6,rtol=0),'No se reproduce fusion original; detener y revisar orden/estandarizacion.'
assert np.array_equal((pr>=m['umbral_prob_fusion']).astype(int),d[[f'prediccion_phone_{p}' for p in 'abc']].to_numpy())
# Clinical calibrator input may be raw or standardized; report which reproduces archive.
for name,s in [('crudo',C),('estandarizado',CZ)]:
    e=np.max(np.abs(cal(m['calibrador_clinico'],s)-d.probabilidad_clinica.to_numpy()))
    print('ERROR CLINICA',name,e)
    if e<=1e-6:
        assert np.array_equal((cal(m['calibrador_clinico'],s)>=m['umbral_prob_clinico']).astype(int),d.prediccion_clinica.to_numpy()); break
else: raise AssertionError('No se reproduce control clinico')
for j,p in enumerate('abc'):
    r=d[f'score_audio_phone_{p}'].to_numpy(); e=min(np.max(np.abs(A[:,j]-r)),np.max(np.abs(AZ[:,j]-r)))
    print('ERROR AUDIO',p,e); assert e<=1e-6,'No se reproduce score audio'
print('REPRODUCCION ORIGINAL: OK')
weights=[0,.1,.25,.5,.75,1]; S=np.stack([w*AZ+(1-w)*CZ[:,None] for w in weights])
pos=np.flatnonzero(y==1); neg=np.flatnonzero(y==0); rng=np.random.default_rng(42); B=5000
# Stratified participant bootstrap, shared indices across all weights and phones.
idx=np.concatenate([rng.choice(pos,(B,len(pos)),replace=True),rng.choice(neg,(B,len(neg)),replace=True)],axis=1)
wp=np.stack([np.bincount(i[:len(pos)],minlength=len(y))[pos] for i in idx]); wn=np.stack([np.bincount(i[len(pos):],minlength=len(y))[neg] for i in idx])
rows=[]; dist={}; point={}
def record(w,metric,device,v,b):
    b=np.asarray(b); assert np.isfinite(b).all(); lo,hi=np.quantile(b,[.025,.975]); rows.append(dict(peso_audio=w,peso_clinica=1-w,metrica=metric,telefono=device,valor=v,ic95_inf=lo,ic95_sup=hi)); dist[w,metric,device]=b; point[w,metric,device]=v
for w,s in zip(weights,S):
    aucs=[]; bs=[]
    for j,p in enumerate('ABC'):
        v=s[:,j]; dif=v[pos,None]-v[None,neg]; h=(dif>0)+.5*(dif==0); b=np.sum((wp@h)*wn,axis=1)/(len(pos)*len(neg)); q=roc_auc_score(y,v); record(w,'auc',p,q,b); aucs.append(q); bs.append(b)
    record(w,'auc','macro',np.mean(aucs),np.mean(bs,axis=0))
    for j,k,p in [(0,1,'A-B'),(0,2,'A-C'),(1,2,'B-C')]:
        u,v=s[:,j],s[:,k]; U,V=u[idx],v[idx]; U=U-U.mean(axis=1,keepdims=True); V=V-V.mean(axis=1,keepdims=True); b=(U*V).sum(axis=1)/np.sqrt((U*U).sum(axis=1)*(V*V).sum(axis=1)); record(w,'pearson',p,np.corrcoef(u,v)[0,1],b)
        record(w,'diferencia_absoluta_score',p,np.abs(u-v).mean(),np.abs(u-v)[idx].mean(axis=1))
paired=[]
for w in weights:
    if w==.25: continue
    for metric,p in [('auc','macro'),('pearson','A-B'),('pearson','A-C'),('pearson','B-C')]:
        k=(w,metric,p); r=(.25,metric,p); lo,hi=np.quantile(dist[k]-dist[r],[.025,.975]); paired.append(dict(peso_audio=w,referencia_audio=.25,metrica=metric,telefono=p,delta=point[k]-point[r],ic95_inf=lo,ic95_sup=hi))
out=ROOT/'PulmoIA_Revision_Mayor_Ablacion'/datetime.now().strftime('%Y%m%d_%H%M%S_%f'); out.mkdir(parents=True)
t=pd.DataFrame(rows); q=pd.DataFrame(paired); t.to_csv(out/'ablacion_ic95.csv',index=False); q.to_csv(out/'comparaciones_pareadas.csv',index=False)
(out/'metodologia.json').write_text(json.dumps(dict(replicas=B,semilla=42,unidad='participante',estratificacion='etiqueta',pesos=weights,modelo_modificado=False,seleccion_modelo=False,intervalos='percentiles exploratorios sin ajuste multiplicidad',scores='margenes estandarizados, sin recalibracion ni umbrales nuevos'),indent=2),encoding='utf-8')
print('\nAUC MACRO'); print(t[(t.metrica=='auc')&(t.telefono=='macro')].to_string(index=False)); print('\nCORRELACIONES'); print(t[t.metrica=='pearson'].to_string(index=False)); print('\nCOMPARACIONES AUC VS 25/75'); print(q[q.metrica=='auc'].to_string(index=False)); print('\nRESULTADOS:',out)
