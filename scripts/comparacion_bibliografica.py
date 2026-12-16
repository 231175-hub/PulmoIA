"""Figura agregada; no requiere registros individuales. Fuentes: Baur 2024, tabla C1;
Sharma 2024, tabla 2; Jaganath 2025; Zimmer 2026; auditoría RC2 y tabla IV de PulmoIA.
"""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import fitz
out=Path(__file__).parent/'figuras'
plt.rcParams.update({'font.family':'serif','font.serif':['Liberation Serif','DejaVu Serif'],'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,'pdf.fonttype':42,'axes.axisbelow':True,'savefig.facecolor':'white'})
fig, (a,b)=plt.subplots(2,1,figsize=(7,6.2),gridspec_kw={'height_ratios':[1,1.55]})
models=['TRILL','FRILL','BigSSL-CAP12','HeAR','CLAP']
values=np.array([[.652,.648,.659,.739,.740],[.637,.631,.680,.720,.745],[.675,.581,.687,.734,.794]])
colors=['#4C72B0','#DD8452','#55A868']; x=np.arange(5)
for i,(v,c,l) in enumerate(zip(values,colors,['Pixel 3a','Galaxy A12','Galaxy A22'])):
 a.bar(x+(i-1)*.24,v,.23,color=c,label=l,edgecolor='#555555',linewidth=.4)
a.set(xticks=x,xticklabels=models,ylim=(0,1),ylabel='AUC ROC (%)'); a.yaxis.set_major_formatter(PercentFormatter(1, decimals=0)); a.legend(ncol=3,loc='upper center',fontsize=9); a.grid(axis='y',alpha=.22); a.set_title('(a) Baur et al. (2024): evaluación CIDRZ por dispositivo',loc='left',fontsize=11,fontweight='bold')
labels=['TBscreen (T1, smartphone)','CODA (audio, mejor)','CODA (multimodal, mejor)','CODA en Perú (mejor)','PulmoIA RC2 (Zambia)','PulmoIA RC2 (Kenia)','V4-RC1 (audio, promedio)','V4-RC1 (fusión, promedio)']
vals=[.83,.743,.832,.615,.8286060606,.8168367347,.7497,.6073]
y=np.arange(len(labels)); colors2=['#4C72B0']*4+['#DD8452']*2+['#55A868']*2
bars=b.barh(y,vals,color=colors2,height=.62,edgecolor='#555555',linewidth=.4)
for yi,v in zip(y,vals): b.text(v+.012,yi,(f'{100*v:.2f}'.replace('.',',')+' %'),va='center',fontsize=9)
b.set(yticks=y,yticklabels=labels,xlim=(0,1),xlabel='AUC ROC (%)'); b.xaxis.set_major_formatter(PercentFormatter(1, decimals=0)); b.invert_yaxis();b.grid(axis='x',alpha=.22);b.set_title('(b) Protocolos publicados e históricos de PulmoIA',loc='left',fontsize=11,fontweight='bold')
fig.tight_layout(pad=1.1)
path=out/'comparacion_bibliografica.pdf';fig.savefig(path,bbox_inches='tight',pad_inches=.08);plt.close(fig)
with fitz.open(path) as doc:
 p=doc[0];scale=4096/p.rect.width;p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False).save(out/'comparacion_bibliografica.png')
