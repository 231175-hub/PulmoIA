# PulmoIA | Robustez multidispositivo en inteligencia artificial acústica

**Autor:** Maykol David Espinoza Kquerare · Universidad Nacional Micaela Bastidas de Apurímac (UNAMBA), Perú.

Investigación académica de clasificación experimental de tuberculosis mediante sonidos de tos y variables clínicas. El propósito es estudiar si las predicciones se mantienen al cambiar de dispositivo y cómo generalizan a otras poblaciones. No es una herramienta diagnóstica validada.

> Estado: publicación académica inicial. Incluye 15 notebooks V1–V3, código de inferencia y Android recuperado, resultados agregados, scripts y manuscrito. Faltan el código original de entrenamiento/evaluación V4 y los pesos autorizados de RC2 y V4-RC1. No se ha ejecutado la aplicación ni reentrenado el modelo en esta revisión.

## Arquitectura

Audio → preprocesamiento individual → HeAR congelado (512 características) → agregación → PCA (32 componentes) y escalado → SVM RBF. Rama clínica: edad y cuatro síntomas → regresión logística. Fusión tardía 25 % audio / 75 % clínica, con calibración y umbral congelados.

![Arquitectura](scripts/figuras/arquitectura.png)

## Resultados principales

| Evaluación | AUC | Accuracy |
|---|---:|---:|
| RC2 histórico, Zambia (158 participantes) | 0,8286 | 79,11 % |
| RC2 histórico, Kenia (98 participantes) | 0,8168 | 75,51 % |
| V4-RC1, audio (120 participantes, media 3 teléfonos) | 0,7497 | — |
| V4-RC1, clínica | 0,5582 | 37,50 % |
| V4-RC1, fusión (media 3 teléfonos) | 0,6073 | 43,33–45,83 % por teléfono |

La concordancia de clasificación multimodal frente al teléfono A fue 237/240 (98,75 %); **no es exactitud diagnóstica**. La modalidad acústica obtuvo +19,15 puntos porcentuales de AUC frente a la clínica en los mismos participantes. RC2 obtuvo cifras históricas superiores a algunas referencias de HeAR y CLAP, bajo protocolos distintos; no implica superioridad demostrada. La fusión final tiene especificidad baja. Las particiones reservadas no participaron en el entrenamiento directo de V4, pero se utilizaron en versiones anteriores. Véanse `resultados/metricas_agregadas.csv` y la [ficha del modelo](docs/MODEL_CARD.md).

![Métricas RC2](scripts/figuras/metricas_rc2.png)

## Código y manuscrito

- [Notebooks V1–V3](notebooks/ORDEN_DE_LECTURA.md).
- [Aplicación Windows/Android](aplicacion/LEEME_EJECUCION.md).
- [Artículo académico](articulo/PulmoIA_Articulo_Riqchary.pdf).

## Reproducibilidad

- [Guía paso a paso](docs/REPRODUCIBILIDAD.md): verificación de métricas, reconstrucción de figuras y pasos pendientes para replicar entrenamiento e inferencia.
- [Fuentes de datos y condiciones de uso](docs/DATASETS.md).
- [Lista de comprobación antes de publicar](docs/PUBLICACION.md).
- [Citación](CITATION.cff).

Prueba rápida con Python 3.13 (no requiere datos clínicos individuales):

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements-reproduccion.txt
python scripts/verificar_metricas.py
python scripts/comparacion_bibliografica.py
```

Los pesos HeAR y los pesos del candidato no se redistribuyen aquí. No se ha concedido una licencia de reutilización del código propio todavía; véase `docs/PUBLICACION.md`. El manuscrito académico no es una publicación aceptada por Riqchary.
