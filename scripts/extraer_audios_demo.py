# PulmoIA: exportación local de fragmentos de referencia (Zambia).
# Ejecutar en Kaggle privado con PulmoIA_02_Preprocesamiento como Add Input.
# Antes de cambiar a True, comprueba que los permisos de reutilización
# autorizan esta extracción y reproducción ante el público de la exposición.
PERMISOS_CONFIRMADOS = False

from pathlib import Path
import numpy as np
import pandas as pd
import soundfile as sf

if not PERMISOS_CONFIRMADOS:
    raise RuntimeError('Confirma los permisos de uso y reproducción antes de exportar audio de participantes.')

# Localizar únicamente el manifiesto original de Zambia.
manifest = [p for p in Path('/kaggle/input').rglob('manifiesto.csv')
            if p.parent.name == 'Zambia_v1']
assert len(manifest) == 1, 'Agrega PulmoIA_02_Preprocesamiento como Input y vuelve a ejecutar.'
root = manifest[0].parent
df = pd.read_csv(manifest[0], dtype='string')
required = {'barcode', 'dispositivo', 'particion', 'ground_truth_tb', 'archivo_procesado'}
assert required.issubset(df.columns), f'Columnas faltantes: {sorted(required - set(df.columns))}'

# Asegurar etiquetas conocidas y elegir únicamente partición de prueba original.
# Esta partición fue utilizada en etapas previas; no es una prueba clínica nueva.
part = df['particion'].str.strip().str.lower()
lab = df['ground_truth_tb'].str.strip().str.lower()
phone = df['dispositivo'].str.strip().str.lower()
subset = df.loc[part.isin(['test', 'prueba']) & phone.eq('phone a') & lab.isin(['pos', 'neg'])].copy()
assert len(subset) > 0, 'No se encontró prueba/Phone A. Revisa los valores de particion y dispositivo.'
assert subset['barcode'].notna().all()
assert not subset.groupby('barcode')['ground_truth_tb'].nunique().gt(1).any()

# Los nombres de archivo se usan internamente, nunca se imprimen ni exportan.
by_name = {}
for path in root.rglob('*.npz'):
    by_name.setdefault(path.name, []).append(path)

output = Path('/kaggle/working/PulmoIA_Audios_Demo_PRIVADO')
output.mkdir(parents=True, exist_ok=True)
summary = []
for label, name in [('pos', 'TB_positiva_referencia'), ('neg', 'TB_negativa_referencia')]:
    group = subset[subset['ground_truth_tb'].str.strip().str.lower().eq(label)].drop_duplicates('barcode')
    # Selección reproducible por etiqueta, NO según si el modelo acierta.
    group = group.sample(frac=1, random_state=42)
    found = False
    for _, row in group.iterrows():
        raw = str(row['archivo_procesado']).replace('\\', '/')
        paths = by_name.get(Path(raw).name, [])
        if len(paths) != 1:
            continue
        with np.load(paths[0], allow_pickle=False) as z:
            aud = z['audios']
            rate = int(z['frecuencia'].item())
        assert rate == 48000 and aud.ndim == 3 and aud.shape[1:] == (64800, 2), 'Formato inesperado.'
        # Exportar hasta tres fragmentos válidos, sin unir pacientes ni normalizar.
        valid = [x for x in aud if np.isfinite(x).all() and np.any(x != 0) and np.max(np.abs(x)) <= 1.0]
        if not valid:
            continue
        for n, clip in enumerate(valid[:3], 1):
            path = output / f'{name}_{n:02d}.wav'
            sf.write(path, clip, rate, subtype='FLOAT')  # conserva los valores de punto flotante
            summary.append({'archivo':path.name, 'etiqueta_referencia':label, 'particion':'prueba_original', 'dispositivo':'Phone A', 'duracion_s':1.35, 'sr':rate})
        found = True
        break
    assert found, f'No se pudo extraer audio válido de la clase {label}.'

pd.DataFrame(summary).to_csv(output / 'etiquetas_demo.csv', index=False)
print(pd.DataFrame(summary).to_string(index=False))
print('\nArchivos guardados en:', output)
print('Revisa que no contengan voz u otros datos identificables antes de reproducirlos.')
print('No publiques los archivos, no guardes una versión pública del notebook.')
print('No se entrenó ni ejecutó ningún modelo. Etiquetas de referencia, no predicciones.')
