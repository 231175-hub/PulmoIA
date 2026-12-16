"""API privada, exclusivamente para pruebas tecnicas no clinicas."""
from fastapi import FastAPI, HTTPException, Request
from motor import CONFIG, prueba_clasificador, prueba_hear
from audio_experimental import analizar, MAX_BYTES
import traceback
app=FastAPI(title='PulmoIA - Backend academico',version=CONFIG['version'],description='Pruebas tecnicas no clinicas.')
@app.get('/estado')
async def estado():
    return {'estado':'ok','version':CONFIG['version'],'clasificador':'verificado al iniciar','audio_arbitrario_validado':False,'uso_clinico_validado':False}
@app.get('/prueba-clasificador')
async def test_classifier():
    return prueba_clasificador()
@app.post('/prueba-hear')
async def test_encoder():
    # Execute on the server thread, like the successful startup self-test.
    try: return prueba_hear()
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(503,detail=f'Error tecnico HeAR: {type(e).__name__}') from e
@app.post('/analizar-wav')
async def test_audio(request: Request):
    if request.headers.get('content-type','').split(';')[0].strip().lower()!='audio/wav':
        raise HTTPException(415,detail='Se requiere audio/wav')
    body=bytearray()
    async for chunk in request.stream():
        if len(body)+len(chunk)>MAX_BYTES: raise HTTPException(413,detail='WAV demasiado grande')
        body.extend(chunk)
    try:
        return analizar(bytes(body))
    except ValueError as e:
        raise HTTPException(422,detail=str(e)) from e
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(503,detail=f'Error tecnico: {type(e).__name__}') from e
