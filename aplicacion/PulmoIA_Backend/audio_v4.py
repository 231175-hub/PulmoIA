"""Acustica V4: pruebas tecnicas locales, no diagnostico."""
import argparse
import json
import hashlib
import zipfile
from pathlib import Path

import numpy as np
import motor_v4 as v4
import motor as legacy
from audio_experimental import inspeccionar_wav

ROOT = Path(__file__).resolve().parent
CODIGO = ROOT / 'cache' / 'audio_utils.py'
HASH = v4.PAQUETE['sha256_preprocesamiento']
_DEMO = None


def check(ok, mensaje):
    if not ok:
        raise RuntimeError(mensaje)


def preparar_codigo(ruta_r3):
    # Usar exactamente el codigo conservado durante el experimento V4.
    with zipfile.ZipFile(ruta_r3) as z:
        raw = z.read('PulmoIA_V4/Hear_Individual_Piloto/audio_utils.py')
    check(hashlib.sha256(raw).hexdigest() == HASH, 'Codigo HeAR de R3 no coincide')
    if not CODIGO.exists():
        CODIGO.parent.mkdir(parents=True, exist_ok=True)
        CODIGO.write_bytes(raw)
    check(hashlib.sha256(CODIGO.read_bytes()).hexdigest() == HASH,
          'Cache HeAR existente no coincide; no se sobrescribio')


def cargar_hear():
    check(legacy.CONFIG['revision_hear'] == v4.PAQUETE['revision_hear'], 'Revision HeAR distinta')
    check(legacy.CONFIG['modelo_hear'] == 'google/hear-pytorch', 'Encoder distinto')
    check(legacy.CONFIG['sha256_preprocesamiento_hear'] == HASH, 'Hash de HeAR distinto')
    check(CODIGO.is_file() and hashlib.sha256(CODIGO.read_bytes()).hexdigest() == HASH,
          'Preprocesamiento no verificado; no se descargara codigo')
    legacy.load_hear()
    check(not legacy._encoder.training, 'Encoder no congelado')
    check(not any(p.requires_grad for p in legacy._encoder.parameters()), 'Encoder no congelado')


def espectrogramas_individuales(entradas):
    import torch
    x = np.asarray(entradas, dtype=np.float32)
    if x.ndim != 2 or x.shape[1] != 32000 or len(x) == 0 or not np.isfinite(x).all():
        raise ValueError('Se requieren entradas HeAR de 32000 muestras finitas')
    cargar_hear()
    with legacy._lock, torch.inference_mode():
        t = torch.from_numpy(x)
        mel = torch.cat([legacy._preprocess(t[i:i+1].clone()) for i in range(len(t))], dim=0)
        check(tuple(mel.shape) == (len(t), 1, 192, 128), 'Espectrograma incorrecto')
        check(bool(torch.isfinite(mel).all()), 'Espectrograma no finito')
    return mel


def extraer_individual(entradas):
    import torch
    entradas = np.asarray(entradas, dtype=np.float32)
    if entradas.ndim != 2 or entradas.shape[1] != 32000 or len(entradas) == 0:
        raise ValueError('Dimensiones HeAR incorrectas')
    resultados = []
    for i in range(0, len(entradas), 8):
        mel = espectrogramas_individuales(entradas[i:i+8])
        with legacy._lock, torch.inference_mode():
            e = legacy._encoder(pixel_values=mel, return_dict=True).pooler_output.float().cpu().numpy()
        check(e.shape == (len(mel), 512) and np.isfinite(e).all(), 'Embedding incorrecto')
        resultados.append(e)
    return np.concatenate(resultados, axis=0)


def senal_sintetica(freq, amplitud):
    t = np.arange(44100, dtype=np.float32) / 44100
    x = (amplitud * np.sin(2*np.pi*freq*t) * np.exp(-12*(t-.5)**2)).astype(np.float32)
    return legacy.preparar_kenia(x)


def prueba_hear():
    global _DEMO
    if _DEMO is not None:
        return dict(_DEMO)
    import torch
    a = senal_sintetica(440, .2)
    b = senal_sintetica(880, .08)
    c = senal_sintetica(220, .7)
    lote1, lote2 = np.stack([a,b]), np.stack([a,c])
    s1, s2 = espectrogramas_individuales(lote1), espectrogramas_individuales(lote2)
    delta_mel = float(torch.max(torch.abs(s1[0] - s2[0])))
    e1, e2 = extraer_individual(lote1), extraer_individual(lote2)
    delta_emb = float(np.max(np.abs(e1[0] - e2[0])))
    e_solo = extraer_individual(a[None, :])[0]
    delta_solo = float(np.max(np.abs(e1[0] - e_solo)))
    check(delta_mel <= 1e-6 and max(delta_emb, delta_solo) <= 1e-3,
          'No se verifico la independencia del lote')
    # Datos fijos de demostracion, no entrada de usuario ni tos real.
    r = v4.inferir(e_solo, [[1,0,1,0,35]])
    _DEMO = dict(estado='ok', version=v4.PAQUETE['version'],
        tipo='senal_y_clinica_sinteticas', dimension_embedding=512,
        normalizacion='individual', independencia_lote_verificada=True,
        diferencia_espectrograma=delta_mel, diferencia_embedding=delta_emb,
        diferencia_embedding_aislado=delta_solo,
        porcentaje_experimental=round(float(r['probabilidad'][0])*100,4),
        porcentaje_control_clinico=round(float(r['probabilidad_clinica'][0])*100,4),
        peso_audio=.25, peso_clinica=.75,
        umbral_experimental_pct=round(v4.PAQUETE['umbral_prob_fusion']*100,4),
        corresponde_a_paciente_real=False, audio_arbitrario_validado=False,
        uso_clinico_validado=False,
        aviso='Demostracion sintetica. No es riesgo clinico ni diagnostico.')
    return dict(_DEMO)


def _extraer_grabacion(raw):
    dur, fragments, calidad, ventanas = inspeccionar_wav(raw)
    # Ventanas energeticas: no constituyen un detector de tos validado.
    e = extraer_individual(np.stack([legacy.preparar_kenia(x) for x in fragments]))
    z = np.median(e, axis=0)
    check(z.shape == (512,) and np.isfinite(z).all(), 'Embedding incorrecto')
    return z, dur, fragments, calidad, ventanas


def analizar_tecnico(raw):
    z, dur, fragments, calidad, ventanas = _extraer_grabacion(raw)
    # Prueba tecnica sin clasificador.
    return dict(estado='ok', version=v4.PAQUETE['version'], tipo='prueba_tecnica_audio',
        duracion_s=dur, fragmentos=len(fragments), dimension_embedding=512,
        clasificador_ejecutado=False, calidad=calidad, ventanas=ventanas,
        normalizacion='individual', audio_arbitrario_validado=False,
        uso_clinico_validado=False,
        aviso='Grabacion procesada tecnicamente. No es una evaluacion de tuberculosis.')


def validar_datos_experimentales(datos):
    # Orden exacto del entrenamiento: fiebre, sudoracion, peso, sangre, edad.
    if not isinstance(datos, list) or len(datos) != 5:
        raise ValueError('Se necesitan cinco variables')
    for x in datos[:4]:
        if x is not None and (type(x) is not int or x not in (0, 1)):
            raise ValueError('Sintoma invalido')
    edad = datos[4]
    if type(edad) is not int or not 18 <= edad <= 120:
        raise ValueError('Solo adultos de 18 a 120 anios')
    return np.asarray([np.nan if x is None else x for x in datos], dtype=np.float64)


def evaluar_experimental(raw, clinica):
    # Inferencia de investigacion. La salida NO es riesgo individual validado.
    z, dur, fragments, calidad, ventanas = _extraer_grabacion(raw)
    r = v4.inferir(z, clinica)
    p = float(r['probabilidad'][0])
    check(np.isfinite(p) and 0 <= p <= 1, 'Salida no valida')
    return dict(estado='ok', version=v4.PAQUETE['version'],
        tipo='evaluacion_experimental_integrada',
        puntuacion_experimental_pct=round(p*100, 4),
        usa_audio=True, usa_clinica=True, clasificador_ejecutado=True,
        duracion_s=dur, fragmentos=len(fragments), dimension_embedding=512,
        calidad=calidad, ventanas=ventanas, normalizacion='individual',
        audio_arbitrario_validado=False, uso_clinico_validado=False,
        aviso='Puntuacion matematica experimental. No representa riesgo clinico ni diagnostico.')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--referencia', required=True)
    args = p.parse_args()
    preparar_codigo(Path(args.referencia))
    print('[OK] Codigo HeAR verificado contra R3', flush=True)
    print(json.dumps(prueba_hear(), indent=2), flush=True)
