"""Regenera métricas agregadas y figuras. Uso: python metricas_clasificacion.py respaldo.zip.
RC2: predicciones guardadas, verificadas contra métricas originales.
V4-RC1: conteos agregados publicados en Tabla IV del manuscrito, no nuevas inferencias.
No exporta identificadores ni registros individuales.
"""
from pathlib import Path
import sys,zipfile
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix,roc_auc_score
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import fitz
out=Path(__file__).resolve().parent/'figuras'
plt.rcParams.update({'font.family':'serif','font.serif':['Liberation Serif','DejaVu Serif'],'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,'axes.axisbelow':True,'pdf.fonttype':42,'savefig.facecolor':'white'})
blue,orange,green,gray='#4C72B0','#DD8452','#55A868','#777777'
def row(model,n,tn,fp,fn,tp,auc=None):
    assert tn+fp+fn+tp==n
    return dict(modelo=model,n=n,TN=tn,FP=fp,FN=fn,TP=tp,accuracy=(tn+tp)/n,precision=tp/(tp+fp),recall=tp/(tp+fn),especificidad=tn/(tn+fp),f1=2*tp/(2*tp+fp+fn),balanced_accuracy=(tp/(tp+fn)+tn/(tn+fp))/2,mayoritaria=max(tn+fp,tp+fn)/n,auc=auc)
with zipfile.ZipFile(sys.argv[1]) as z:
    p=pd.read_csv(z.open('PulmoIA_V4/predicciones_auditoria_rc2_privadas.csv'))
    r=pd.read_csv(z.open('PulmoIA_V4/metricas_auditoria_rc2.csv'))
rows=[]
for dom in ['Zambia','Kenia']:
    d=p[p.dominio.eq(dom)]; ref=r[r.dominio.eq(dom)].iloc[0]
    assert d.id_paciente.nunique()==len(d) and d.fold_rc1.nunique()==5
    tn,fp,fn,tp=map(int,confusion_matrix(d.etiqueta,d.prediccion_rc2,labels=[0,1]).ravel())
    auc=roc_auc_score(d.etiqueta,d.margen_rc2)
    assert [tn,fp,fn,tp]==[ref.TN,ref.FP,ref.FN,ref.TP] and abs(auc-ref.auc)<1e-10
    rows.append(row('RC2 '+dom,len(d),tn,fp,fn,tp,auc))
for model,tn,auc in [('Clínica',28,.5582),('Fusión A',37,.6039),('Fusión B',35,.6104),('Fusión C',38,.6076)]:
    rows.append(row(model,120,tn,98-tn,5,17,auc))
df=pd.DataFrame(rows); df.to_csv(out.parent/'metricas_agregadas.csv',index=False,float_format='%.10f')
print(df.to_string(index=False))
def save(fig,name):
    fig.tight_layout(pad=.9); fig.savefig(out/f'{name}.pdf',bbox_inches='tight',pad_inches=.08)
    with fitz.open(out/f'{name}.pdf') as pdf:
        page=pdf[0]; scale=4096/page.rect.width; page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False).save(out/f'{name}.png')
    plt.close(fig)
fig,ax=plt.subplots(figsize=(7.3,3.0)); x=np.arange(6)
keys=['accuracy','precision','recall','f1','balanced_accuracy','auc']
for i,(rec,c) in enumerate(zip(rows[:2],[blue,orange])):
    vals=[100*rec[k] for k in keys]; b=ax.bar(x+(i-.5)*.34,vals,.32,color=c,edgecolor='#555',linewidth=.5,label=rec['modelo']);ax.bar_label(b,labels=[f'{v:.1f}'.replace('.',',') for v in vals],padding=3,fontsize=8)
ax.set(xticks=x,xticklabels=['Exactitud','Precisión','Sensibilidad','F1','Exactitud\nbalanceada','AUC'],ylim=(0,114),ylabel='Porcentaje (%)');ax.grid(axis='y',color='#e5e5e5'); ax.legend(ncol=2,loc='upper center');save(fig,'metricas_rc2')
fig,ax=plt.subplots(figsize=(6.5,2.7));vals=[55.82,60.73,74.97]; b=ax.barh(['Clínica','Fusión','Audio'],vals,color=[green,orange,blue],edgecolor='#555',linewidth=.5,height=.58);ax.bar_label(b,labels=[f'{v:.2f}'.replace('.',',')+' %' for v in vals],padding=5);ax.set(xlim=(0,100),xlabel='AUC ROC (%)');ax.grid(axis='x',color='#e5e5e5'); ax.axvline(50,ls=':',color=gray,lw=1);save(fig,'aporte_modalidades')
