"""Academic audio processing; energy-based windows, not validated cough detection."""
import io
import math
import wave
import numpy as np
from scipy.signal import resample_poly

MAX_BYTES = 12_000_000


def inspeccionar_wav(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError('WAV demasiado grande')
    try:
        with wave.open(io.BytesIO(raw), 'rb') as w:
            sr, ch, width, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
            if width != 2 or ch not in (1, 2) or not 8000 <= sr <= 96000 or not sr <= n <= sr * 60:
                raise ValueError('Se requiere WAV PCM16, mono/estereo, de 1 a 60 segundos')
            data = w.readframes(n)
    except (wave.Error, EOFError) as e:
        raise ValueError('WAV PCM16 no valido') from e
    if len(data) != n * ch * 2:
        raise ValueError('WAV incompleto')
    pcm = np.frombuffer(data, dtype='<i2').reshape(-1, ch).astype(np.float32) / 32768
    x = pcm.mean(axis=1)
    rms = float(np.sqrt(np.mean(x*x)))
    if rms < .0005:
        raise ValueError('Audio casi silencioso; graba nuevamente')
    calidad = dict(frecuencia_hz=sr, canales=ch, rms_dbfs=20*math.log10(rms),
                   saturacion_pct=float(100*np.mean(np.abs(pcm)>=.999)))
    g = math.gcd(sr, 44100)
    x = resample_poly(x, 44100//g, sr//g).astype(np.float32)
    # Preserve the tested window selection and single-fragment inference.
    starts = list(range(0, len(x)-44100+1, 22050))
    if starts[-1] != len(x)-44100:
        starts.append(len(x)-44100)
    ranked = sorted(starts, key=lambda s: float(np.mean(x[s:s+44100]**2)), reverse=True)
    chosen = []
    for s in ranked:
        if float(np.sqrt(np.mean(x[s:s+44100]**2))) < .003:
            break
        if all(abs(s-j)>=44100 for j in chosen):
            chosen.append(s)
        if len(chosen)==3:
            break
    if not chosen:
        raise ValueError('No hay ventanas con energia suficiente para la prueba')
    chosen.sort()
    windows = [dict(inicio_s=s/44100, fin_s=(s+44100)/44100) for s in chosen]
    return n/sr, [x[s:s+44100] for s in chosen], calidad, windows


def analizar(raw):
    import motor
    dur, fragments, quality, windows = inspeccionar_wav(raw)
    z = np.median(np.stack([motor.extraer([motor.preparar_kenia(x)])[0] for x in fragments]), axis=0)
    margins = {d: motor.score(z, d) for d in ('Zambia', 'Kenia')}
    if z.shape!=(512,) or not np.isfinite(z).all() or not np.isfinite(list(margins.values())).all():
        raise RuntimeError('Salida del motor no valida')
    return dict(estado='ok', version=motor.CONFIG['version'], revision_interfaz='1.0-academica',
                duracion_s=dur, fragmentos=len(fragments), dimension_embedding=512,
                clasificador_ejecutado=True, calidad=quality, ventanas=windows,
                margenes_tecnicos=margins, uso_clinico_validado=False,
                audio_arbitrario_validado=False)
