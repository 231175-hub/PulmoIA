"""Genera figuras agregadas. Ejecutar: python generar_figuras.py /ruta/al/respaldo.zip
No extrae ni publica identificadores ni modifica modelos.
Las cifras marcadas manuscrito provienen de las tablas y texto del artículo académico previo.
"""
from pathlib import Path
import sys, zipfile
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import fitz
from sklearn.metrics import roc_curve, roc_auc_score
from matplotlib.ticker import MaxNLocator

out=Path(__file__).resolve().parent/'figuras'
out.mkdir(exist_ok=True)
BLUE,ORANGE,GREEN,GRAY='#4C72B0','#DD8452','#55A868','#6B7280'
plt.rcParams.update({'font.family':'serif','font.serif':['Liberation Serif','DejaVu Serif'],'font.size':11,'axes.labelsize':11,'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,'legend.fontsize':10,'axes.axisbelow':True,'pdf.fonttype':42,'savefig.facecolor':'white','axes.facecolor':'white','figure.facecolor':'white','axes.edgecolor':'#444444'})

def save(fig,name):
    fig.tight_layout(pad=0.9)
    fig.savefig(out/f'{name}.pdf',bbox_inches='tight',pad_inches=.08)
    with fitz.open(out/f'{name}.pdf') as pdf:
        page=pdf[0]
        scale=4096/page.rect.width
        page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False).save(out/f'{name}.png')
    plt.close(fig)

def grid(ax): ax.grid(axis='y',color='#e3e3e3',linewidth=.6)
def bars(ax,x,y,**kw):
    return ax.bar(x,y,edgecolor='#555555',linewidth=.55,**kw)
def labels(ax,b,fmt='%.0f',size=9): ax.bar_label(b,fmt=fmt,padding=3,fontsize=size+1)
def tag(ax,t): ax.text(.0,1.04,t,transform=ax.transAxes,weight='bold',va='bottom')
with zipfile.ZipFile(sys.argv[1]) as z:
    def read(n):return pd.read_csv(z.open('PulmoIA_V4/'+n))
    comp=read('comparacion_representaciones_v4.csv')
    met=read('metricas_individual_v4.csv')
    pred=read('predicciones_individual_privadas.csv')[['dominio','etiqueta','protocolo','peso_audio','score','prediccion']]
# Fuente: Tabla I; desarrollo validado contra las predicciones OOF.
fig,ax=plt.subplots(figsize=(6.1,2.45)); x=np.arange(3); neg=[125,28,98];pos=[33,70,22]
b=bars(ax,x-.19,neg,width=.36,color=BLUE,label='TB negativa');labels(ax,b)
b=bars(ax,x+.19,pos,width=.36,color=ORANGE,label='TB positiva');labels(ax,b)
ax.set(xticks=x,xticklabels=['Zambia\n(desarrollo)','Kenia\n(desarrollo)','Zambia\n(fuera de V4)'],ylabel='Participantes',ylim=(0,155));grid(ax);ax.legend(loc='upper center',ncol=2);save(fig,'cohortes_v4')
# Fuente: comparacion_representaciones_v4.csv, normalización individual (Tabla II).
fig,axs=plt.subplots(1,2,figsize=(6.5,2.6))
for ax,col,ylabel,t in zip(axs,['auc_individual','brier_individual'],['AUC macro','Brier macro'],['(a)','(b)']):
    for protocol,label,color,marker,ls in [('Multidominio_OOF','Validación OOF',BLUE,'o','-'),('Transferencia','Transferencia',ORANGE,'s','--')]:
        d=comp[comp.protocolo==protocol].sort_values('peso_audio');ax.plot(d.peso_audio*100,d[col],label=label,color=color,marker=marker,linestyle=ls,linewidth=1.5,markersize=4)
    ax.axvline(25,color=GRAY,linestyle=':',linewidth=.9);ax.set(xticks=[0,25,50,75,100],xlabel='Peso del audio (%)',ylabel=ylabel);grid(ax);tag(ax,t)
axs[0].set_ylim(.5,.9);axs[1].set_ylim(0,.42);axs[0].legend(loc='lower left');save(fig,'fusion_pesos_individual')
# Fuente: métricas individuales de transferencia. Tabla III y texto.
fig,ax=plt.subplots(figsize=(6.1,2.5)); x=np.arange(2)
for i,(w,l,c) in enumerate([(1,'Audio',BLUE),(0,'Clínica',GREEN),(.25,'Fusión 25/75',ORANGE)]):
    vals=[float(met[(met.protocolo=='Transferencia')&(met.dominio==dom)&np.isclose(met.peso_audio,w)].auc.iloc[0]) for dom in ['Kenia','Zambia']]
    b=bars(ax,x+(i-1)*.22,vals,width=.20,color=c,label=l);labels(ax,b,'%.3f',8)
ax.set(xticks=x,xticklabels=['Zambia → Kenia','Kenia → Zambia'],ylabel='AUC ROC',ylim=(0,1.05));grid(ax);ax.legend(ncol=3,loc='upper center');save(fig,'transferencia_v4')
# ROC OOF: reconstrucción a partir de las puntuaciones originales, no del modelo congelado.
fig,ax=plt.subplots(figsize=(4.6,3.35)); d=pred[(pred.protocolo=='Multidominio_OOF') & np.isclose(pred.peso_audio,.25)]
for dom,c,ls in [('Zambia',BLUE,'-'),('Kenia',ORANGE,'--')]:
    p=d[d.dominio==dom]; fpr,tpr,_=roc_curve(p.etiqueta,p.score);auc=roc_auc_score(p.etiqueta,p.score); ref=met[(met.protocolo=='Multidominio_OOF')&(met.dominio==dom)&np.isclose(met.peso_audio,.25)].auc.iloc[0];assert abs(auc-ref)<1e-10
    ax.plot(fpr,tpr,color=c,linestyle=ls,linewidth=1.7,label=f'{dom} (n={len(p)}; AUC={auc:.4f})')
ax.plot([0,1],[0,1],':',color=GRAY,label='Azar');ax.set(xlim=(0,1),ylim=(0,1.02),xlabel='Tasa de falsos positivos',ylabel='Tasa de verdaderos positivos');ax.grid(color='#e7e7e7',linewidth=.6);ax.legend(loc='lower right');save(fig,'roc_oof_fusion')
# Fuente: Tabla IV, cifras agregadas del manuscrito previo; no se dispone de predicciones reservadas en este ZIP.
fig,ax=plt.subplots(figsize=(6.1,2.55));x=np.arange(3)
for i,(vals,l,c) in enumerate([([.7319,.7709,.7463],'Audio',BLUE),([.6039,.6104,.6076],'Fusión',ORANGE),([.5582]*3,'Clínica',GREEN)]):
    b=bars(ax,x+(i-1)*.24,vals,width=.22,color=c,label=l);labels(ax,b,'%.3f',8)
ax.set(xticks=x,xticklabels=['Phone A','Phone B','Phone C'],ylabel='AUC ROC',ylim=(0,1.05));grid(ax);ax.legend(ncol=3,loc='upper center');save(fig,'auc_reservados')
fig,ax=plt.subplots(figsize=(6.1,2.5));x=np.arange(4)
for i,(vals,l,c) in enumerate([([77.27]*4,'Sensibilidad',BLUE),([28/98*100,37/98*100,35/98*100,38/98*100],'Especificidad',ORANGE)]):
    b=bars(ax,x+(i-.5)*.32,vals,width=.30,color=c,label=l);labels(ax,b,'%.1f',8)
ax.set(xticks=x,xticklabels=['Clínica','Fusión A','Fusión B','Fusión C'],ylabel='Porcentaje (%)',ylim=(0,105));grid(ax);ax.legend(ncol=2,loc='upper center');save(fig,'sens_esp_reservados')
# Matrices reconstruidas exactamente de los totales de clase y VP/VN, Tabla IV.
fig,axs=plt.subplots(1,4,figsize=(6.8,2.1),sharey=True)
for i,(ax,title,tn) in enumerate(zip(axs,['Clínica','Fusión A','Fusión B','Fusión C'],[28,37,35,38])):
    m=np.array([[tn,98-tn],[5,17]]);assert m.sum()==120
    ax.pcolormesh(np.arange(3)-.5,np.arange(3)-.5,m,cmap='Blues',vmin=0,vmax=70,shading='flat')
    ax.set(xlim=(-.5,1.5),ylim=(1.5,-.5),aspect='equal')
    for r in range(2):
        for c in range(2): ax.text(c,r,str(m[r,c]),ha='center',va='center',fontsize=12,color='white' if m[r,c]>42 else '#17283b')
    ax.set(xticks=[0,1],xticklabels=['TB−','TB+'],yticks=[0,1],yticklabels=['TB−','TB+'],title=title,xlabel='Predicción');ax.tick_params(length=0);ax.spines[['left','bottom']].set_visible(False)
axs[0].set_ylabel('Clase real');save(fig,'confusion_reservados')
# Fuente: Tabla V. Mostrar discordancias de forma explícita.
fig,axs=plt.subplots(1,2,figsize=(6.5,2.5));x=np.arange(3);pairs=['A–B','A–C','B–C'];b=bars(axs[0],x,np.array([118,119,117])/120*100,width=.56,color=BLUE);labels(axs[0],b,'%.2f',8);axs[0].set(xticks=x,xticklabels=pairs,ylim=(0,112),ylabel='Concordancia (%)');grid(axs[0]);tag(axs[0],'(a)')
for i,(v,l,c) in enumerate([([1.36,2.28,2.49],'Media',BLUE),([7.31,10.66,12.05],'Máxima',ORANGE)]):
    b=bars(axs[1],x+(i-.5)*.32,v,width=.30,color=c,label=l);labels(axs[1],b,'%.2f',8)
axs[1].set(xticks=x,xticklabels=pairs,ylim=(0,15),ylabel='Diferencia absoluta (pp)');grid(axs[1]);axs[1].legend(ncol=2,loc='upper left');tag(axs[1],'(b)');save(fig,'robustez_reservados')
# Fuente: sección 3.4 (60 participantes de prueba); calibrador acústico no integrado.
fig,ax=plt.subplots(figsize=(5.9,2.4));x=np.arange(3);b=bars(ax,x,[.1517,.1534,.1476],width=.53,color=BLUE,label='Calibrador acústico');labels(ax,b,'%.4f',9);ax.axhline(.1497,color=ORANGE,linestyle='--',linewidth=1.6,label='Referencia constante (0,1497)');ax.set(xticks=x,xticklabels=['Phone A','Phone B','Phone C'],ylabel='Brier Score',ylim=(0,.23));grid(ax);ax.legend(ncol=1,loc='upper center');save(fig,'brier_acustico')
