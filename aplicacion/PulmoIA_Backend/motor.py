"""Motor privado de investigación. No es un dispositivo diagnóstico."""
import hashlib
import importlib.util
import json
import threading
from pathlib import Path
from urllib.request import urlopen
import joblib
import numpy as np
import sklearn
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / 'PulmoIA_V3_RC2'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def check(condition, message):
    if not condition:
        raise RuntimeError(message)

hashes = json.loads((MODEL/'sha256.json').read_text(encoding='utf-8'))
for name, expected in hashes.items():
    check(sha(MODEL/name)==expected, f'Integridad incorrecta: {name}')
CONFIG = json.loads((MODEL/'configuracion.json').read_text(encoding='utf-8'))
check(sklearn.__version__==CONFIG['sklearn'], 'Usa scikit-learn '+CONFIG['sklearn'])
check(np.__version__==CONFIG['numpy'], 'Usa numpy '+CONFIG['numpy'])
check(joblib.__version__==CONFIG['joblib'], 'Usa joblib '+CONFIG['joblib'])
# Solo el archivo de confianza incluido, comprobado por SHA-256.
PAQUETE = joblib.load(MODEL/'modelo_pulmoia_rc2.joblib')
check(PAQUETE['version']==CONFIG['version'], 'Version incorrecta')
check(PAQUETE['dimension_entrada']==512 and PAQUETE['pca'].n_components_==32, 'Dimensiones incorrectas')

def score(embedding, dominio):
    if dominio not in ('Zambia','Kenia'):
        raise ValueError('Dominio de referencia no admitido')
    z=np.asarray(embedding,dtype=np.float64).reshape(1,-1)
    if z.shape!=(1,512) or not np.isfinite(z).all():
        raise ValueError('Embedding incorrecto')
    e=PAQUETE['estadisticas_dominios'][dominio]
    z=(z-e['media'])/e['escala']
    z=PAQUETE['pca'].transform(z)
    z=PAQUETE['scaler'].transform(z)
    return float(PAQUETE['modelo'].decision_function(z)[0])

_lock=threading.RLock()
_encoder=None
_preprocess=None

def load_hear():
    global _encoder,_preprocess
    with _lock:
        if _encoder is not None:
            return
        import torch
        from transformers import AutoModel
        torch.set_num_threads(2)
        cache=ROOT/'cache'
        cache.mkdir(exist_ok=True)
        path=cache/'audio_utils.py'
        if not path.exists():
            rev=CONFIG['revision_codigo_hear']
            url=f'https://raw.githubusercontent.com/Google-Health/hear/{rev}/python/data_processing/audio_utils.py'
            with urlopen(url,timeout=60) as r:
                raw=r.read(1024*1024+1)
            check(len(raw)<1024*1024, 'Codigo inesperadamente grande')
            check(hashlib.sha256(raw).hexdigest()==CONFIG['sha256_preprocesamiento_hear'],'SHA-256 incorrecto de HeAR')
            path.write_bytes(raw)
        check(sha(path)==CONFIG['sha256_preprocesamiento_hear'],'SHA-256 incorrecto de HeAR')
        spec=importlib.util.spec_from_file_location('hear_audio_utils',path)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        print('Cargando HeAR original en CPU...',flush=True)
        encoder,info=AutoModel.from_pretrained(CONFIG['modelo_hear'],revision=CONFIG['revision_hear'],trust_remote_code=False,use_safetensors=False,weights_only=True,output_loading_info=True)
        for k in ('missing_keys','unexpected_keys','mismatched_keys','error_msgs'):
            check(not info.get(k,[]),f'Error de carga de HeAR: {k}')
        encoder=encoder.to(device='cpu',dtype=torch.float32).eval()
        encoder.requires_grad_(False)
        check(sum(p.numel() for p in encoder.parameters())==303199744,'Numero de parametros inesperado')
        _preprocess=module.preprocess_audio
        _encoder=encoder

def preparar_48k(x):
    x=np.asarray(x,dtype=np.float32)
    if x.shape!=(64800,) or not np.isfinite(x).all() or not np.any(x):
        raise ValueError('Fragmento 48 kHz incorrecto o silencioso')
    x=resample_poly(x,1,3).astype(np.float32)
    return np.pad(x,(0,10400)).astype(np.float32)

def preparar_kenia(x):
    x=np.asarray(x,dtype=np.float32)
    if x.shape!=(44100,) or not np.isfinite(x).all() or not np.any(x):
        raise ValueError('Fragmento mono de 1 segundo a 44100 Hz requerido')
    x=resample_poly(x,160,147).astype(np.float32)
    return preparar_48k(np.pad(x,(8400,8400)))

def extraer(entradas):
    import torch
    entradas=np.asarray(entradas,dtype=np.float32)
    if entradas.ndim!=2 or entradas.shape[1]!=32000 or not len(entradas) or not np.isfinite(entradas).all():
        raise ValueError('Entrada HeAR incorrecta')
    load_hear()
    out=[]
    with _lock,torch.inference_mode():
        for i in range(0,len(entradas),8):
            batch=torch.from_numpy(entradas[i:i+8])
            mel=_preprocess(batch)
            check(tuple(mel.shape)==(len(batch),1,192,128),'Espectrograma incorrecto')
            check(bool(torch.isfinite(mel).all()),'Espectrograma no finito')
            emb=_encoder(pixel_values=mel,return_dict=True).pooler_output.float().cpu().numpy()
            check(emb.shape==(len(batch),512) and np.isfinite(emb).all(),'Embedding incorrecto')
            out.append(emb)
    return np.concatenate(out)

def prueba_clasificador():
    z=np.zeros(512,dtype=np.float32)
    return {'estado':'ok','version':CONFIG['version'],'tipo':'vector sintetico; no es audio ni paciente','margenes_tecnicos':{d:score(z,d) for d in ('Zambia','Kenia')}}

def prueba_hear():
    # Señal artificial; no contiene voz, tos ni datos de pacientes.
    t=np.arange(44100,dtype=np.float32)/44100
    x=(0.2*np.sin(2*np.pi*440*t)*np.exp(-12*(t-.5)**2)).astype(np.float32)
    z=extraer([preparar_kenia(x)])[0]
    return {'estado':'ok','version':CONFIG['version'],'tipo':'senal sintetica; formato de referencia Kenia','dimension_embedding':int(z.size),'margen_tecnico':score(z,'Kenia'),'validacion_clinica':False,'audio_nuevo_validado':False}

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--hear',action='store_true')
    args=parser.parse_args()
    print(json.dumps(prueba_clasificador(),indent=2))
    if args.hear:
        print(json.dumps(prueba_hear(),indent=2))
