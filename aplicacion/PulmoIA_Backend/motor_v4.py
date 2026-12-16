"""Motor V4 congelado. Exclusivamente para investigacion y pruebas tecnicas."""
import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path
import joblib
import numpy as np
import sklearn

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / 'PulmoIA_V4_Candidato'
RUTA_MODELO = MODEL / 'modelo_pulmoia_v4_rc1.joblib'
VARIABLES = ['fiebre', 'sudoracion_nocturna', 'perdida_peso', 'tos_con_sangre', 'edad']


def check(cond, msg):
    if not cond:
        raise RuntimeError(msg)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


hashes = json.loads((MODEL / 'sha256.json').read_text(encoding='utf-8'))
check(RUTA_MODELO.name in hashes, 'Falta SHA256 del modelo')
for nombre, esperado in hashes.items():
    check(Path(nombre).name == nombre, 'Ruta inesperada en manifiesto SHA256')
    check(sha(MODEL / nombre) == esperado, 'Integridad incorrecta: ' + nombre)
CONFIG = json.loads((MODEL / 'configuracion.json').read_text(encoding='utf-8'))
# Cargar solo el respaldo local propio de confianza.
PAQUETE = joblib.load(RUTA_MODELO)
check(PAQUETE['version'] == CONFIG['version'] == '4.0.0-rc1', 'Version incorrecta')
check(PAQUETE['sklearn_version'] == sklearn.__version__, 'Se requiere scikit-learn ' + PAQUETE['sklearn_version'])
check(PAQUETE['numpy_version'] == np.__version__, 'Se requiere NumPy ' + PAQUETE['numpy_version'])
check(PAQUETE['dimension_audio'] == 512, 'Dimension incorrecta')
check(PAQUETE['normalizacion_hear'] == 'individual', 'Normalizacion incorrecta')
check(PAQUETE['peso_audio'] == .25 and PAQUETE['peso_clinica'] == .75, 'Pesos incorrectos')
check(PAQUETE['variables_clinicas'] == VARIABLES, 'Variables incorrectas')
check(np.asarray(PAQUETE['media_scores']).shape == (2,), 'Media incorrecta')
check(np.asarray(PAQUETE['escala_scores']).shape == (2,) and np.all(np.asarray(PAQUETE['escala_scores']) > 0), 'Escala incorrecta')
for clave in ('calibrador_fusion', 'calibrador_clinico'):
    np.testing.assert_array_equal(PAQUETE[clave].classes_, [0, 1])


def validar_audio(audio):
    a = np.atleast_2d(np.asarray(audio, dtype=np.float64))
    if a.ndim != 2 or a.shape[1] != 512 or not len(a) or not np.isfinite(a).all():
        raise ValueError('Se requieren embeddings de 512 valores finitos')
    return a


def validar_clinica(clinica):
    c = np.atleast_2d(np.asarray(clinica, dtype=np.float64))
    if c.ndim != 2 or c.shape[1] != 5 or not len(c) or np.isinf(c).any():
        raise ValueError('Se requieren cinco variables clinicas')
    s = c[:, :4]
    if not (np.isnan(s) | (s == 0) | (s == 1)).all():
        raise ValueError('Sintomas: 0, 1 o dato faltante')
    return c


def inferir(audio, clinica):
    a, c = validar_audio(audio), validar_clinica(clinica)
    if len(a) != len(c):
        raise ValueError('Numero de entradas incompatible')
    ma = PAQUETE['modelo_audio'].decision_function(a)
    mc = PAQUETE['modelo_clinica'].decision_function(c)
    z = (np.column_stack([ma, mc]) - PAQUETE['media_scores']) / PAQUETE['escala_scores']
    f = PAQUETE['peso_audio'] * z[:, 0] + PAQUETE['peso_clinica'] * z[:, 1]
    p = PAQUETE['calibrador_fusion'].predict_proba(f.reshape(-1, 1))[:, 1]
    pc = PAQUETE['calibrador_clinico'].predict_proba(z[:, 1].reshape(-1, 1))[:, 1]
    check(np.isfinite(p).all() and np.isfinite(pc).all(), 'Salida no finita')
    return dict(margen_audio=ma, margen_clinico=mc, fusion=f, probabilidad=p,
                prediccion=(f >= PAQUETE['umbral_fusion']).astype(int),
                probabilidad_clinica=pc,
                prediccion_clinica=(z[:, 1] >= PAQUETE['umbral_clinico']).astype(int))


def prueba_sintetica():
    r = inferir(np.random.default_rng(42).normal(size=(1, 512)), [[1, 0, 1, 0, 35]])
    return dict(estado='ok', version=PAQUETE['version'], tipo='entrada_sintetica',
                porcentaje_experimental=round(float(r['probabilidad'][0])*100, 4),
                porcentaje_control_clinico=round(float(r['probabilidad_clinica'][0])*100, 4),
                peso_audio=PAQUETE['peso_audio'], peso_clinica=PAQUETE['peso_clinica'],
                umbral_experimental_pct=round(PAQUETE['umbral_prob_fusion']*100, 4),
                corresponde_a_paciente_real=False, uso_clinico_validado=False)


def verificar_referencia(ruta_zip):
    inicial = sha(RUTA_MODELO)
    with zipfile.ZipFile(ruta_zip) as archivo:
        base = 'PulmoIA_V4/Evaluacion_Reservados/'
        referencia_modelo = archivo.read('PulmoIA_V4/PulmoIA_V4_Candidato/modelo_pulmoia_v4_rc1.joblib')
        check(hashlib.sha256(referencia_modelo).hexdigest() == inicial, 'Los modelos de ambos ZIP no coinciden')
        print('[OK] Modelo identico al de Kaggle')
        def cargar_npy(nombre):
            return np.load(io.BytesIO(archivo.read(base + nombre)), allow_pickle=False)
        def cargar_csv(nombre):
            return list(csv.DictReader(io.StringIO(archivo.read(base + nombre).decode('utf-8-sig'))))
        c = cargar_npy('X_clinica_reservados.npy')
        ref = cargar_csv('predicciones_reservados_privadas.csv')
        manifiesto = cargar_csv('manifiesto_reservados_privado.csv')
        check(c.shape == (120, 5) and len(ref) == len(manifiesto) == 120, 'Dimensiones incorrectas')
        for campo in ('barcode', 'etiqueta', 'particion'):
            check([r[campo] for r in ref] == [r[campo] for r in manifiesto], 'Alineacion incorrecta: ' + campo)
        check(len({r['barcode'] for r in ref}) == 120, 'Pacientes duplicados')
        print('[OK] Alineacion de pacientes verificada')
        def columna(nombre, tipo=float):
            return np.asarray([tipo(r[nombre]) for r in ref])
        errores = []
        total = 0
        for dispositivo in ('phone_a', 'phone_b', 'phone_c'):
            a = cargar_npy('X_hear_reservados_' + dispositivo + '.npy')
            check(a.shape == (120, 512), 'Dimension acustica incorrecta')
            r = inferir(a, c)
            p = columna('probabilidad_' + dispositivo)
            error = float(np.max(np.abs(p-r['probabilidad'])))
            np.testing.assert_allclose(p, r['probabilidad'], rtol=1e-6, atol=1e-7)
            np.testing.assert_array_equal(columna('prediccion_' + dispositivo, int), r['prediccion'])
            np.testing.assert_allclose(columna('score_audio_' + dispositivo), r['margen_audio'], rtol=1e-6, atol=1e-7)
            np.testing.assert_allclose(columna('probabilidad_clinica'), r['probabilidad_clinica'], rtol=1e-6, atol=1e-7)
            np.testing.assert_array_equal(columna('prediccion_clinica', int), r['prediccion_clinica'])
            errores.append(error)
            total += len(a)
            print('[OK]', dispositivo, '| Pacientes:', len(a), '| Error maximo:', error)
    check(total == 360 and sha(RUTA_MODELO) == inicial, 'Verificacion incompleta')
    return dict(pacientes=120, predicciones_reproducidas=total, error_maximo=max(errores), clasificaciones_identicas=True, modelo_modificado=False)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--referencia', required=True)
    args = parser.parse_args()
    print('PULMOIA V4 - MOTOR LOCAL WINDOWS')
    print('Version:', PAQUETE['version'])
    print('NumPy:', np.__version__, '| Scikit-learn:', sklearn.__version__, '| Joblib:', joblib.__version__)
    print('[OK] Integridad SHA256 y clasificador congelado')
    print(json.dumps(prueba_sintetica(), indent=2))
    resultado = verificar_referencia(Path(args.referencia))
    print('\nPULMOIA V4 - VERIFICACION LOCAL COMPLETADA')
    for clave, valor in resultado.items():
        print(clave, ':', valor)
    print('Listo para integrar API: Si')
    print('Uso clinico validado: No')
