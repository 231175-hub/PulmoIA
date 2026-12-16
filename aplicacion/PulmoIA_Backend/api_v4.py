"""API loopback de demostracion academica. No es un servicio clinico."""
from fastapi import FastAPI, HTTPException, Request
import traceback
import motor_v4 as v4
from audio_v4 import prueba_hear, analizar_tecnico
from audio_experimental import MAX_BYTES

app = FastAPI(title='PulmoIA V4 - Demostracion academica',
              version=v4.PAQUETE['version'],
              description='Evaluacion experimental con audio y sintomas. No es un servicio clinico.')

@app.get('/estado')
async def estado():
    return dict(estado='ok', version=v4.PAQUETE['version'],
                modo='academico_experimental', normalizacion='individual', evaluacion_integrada=True,
                audio_arbitrario_validado=False, uso_clinico_validado=False)

@app.get('/prueba-clasificador')
async def prueba_clasificador():
    return v4.prueba_sintetica()

@app.get('/demo')
@app.post('/prueba-hear')
async def demo():
    try:
        return prueba_hear()
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(503, detail='Error tecnico HeAR: '+type(e).__name__) from e

@app.post('/analizar-wav')
async def analizar_wav(request: Request):
    if request.headers.get('content-type','').split(';')[0].strip().lower() != 'audio/wav':
        raise HTTPException(415, detail='Se requiere audio/wav')
    body = bytearray()
    async for chunk in request.stream():
        if len(body)+len(chunk) > MAX_BYTES:
            raise HTTPException(413, detail='WAV demasiado grande')
        body.extend(chunk)
    try:
        return analizar_tecnico(bytes(body))
    except ValueError as e:
        raise HTTPException(422, detail=str(e)) from e
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(503, detail='Error tecnico: '+type(e).__name__) from e


@app.post('/evaluacion-experimental')
async def evaluacion_experimental(request: Request):
    from audio_v4 import evaluar_experimental
    import json
    if request.headers.get('content-type','').split(';')[0].strip().lower() != 'audio/wav':
        raise HTTPException(415, detail='Se requiere audio/wav')
    if request.headers.get('x-pulmoia-consentimiento') != 'investigacion-v1':
        raise HTTPException(422, detail='Se requiere autorizacion experimental')
    try:
        datos = json.loads(request.headers.get('x-pulmoia-clinica', 'null'))
        from audio_v4 import validar_datos_experimentales
        clinica = validar_datos_experimentales(datos)
    except (ValueError, TypeError, OverflowError) as e:
        raise HTTPException(422, detail='Edad o sintomas invalidos') from e
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, detail='WAV demasiado grande')
        body.extend(chunk)
    try:
        return evaluar_experimental(bytes(body), clinica)
    except ValueError as e:
        raise HTTPException(422, detail=str(e)) from e
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(503, detail='Error tecnico: '+type(e).__name__) from e
