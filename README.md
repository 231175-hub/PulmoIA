# PulmoIA | Robustez multidispositivo en inteligencia artificial acústica

**Autor:** Maykol David Espinoza Kquerare · Universidad Nacional Micaela Bastidas de Apurímac (UNAMBA), Perú.

Investigación académica de clasificación experimental de tuberculosis mediante sonidos de tos y variables clínicas. El propósito es estudiar si las predicciones se mantienen al cambiar de dispositivo y cómo generalizan a otras poblaciones. No es una herramienta diagnóstica validada.

> Estado: publicación inicial en curso. El paquete de entrega contiene 15 notebooks V1–V3, código de inferencia y Android, resultados agregados y manuscrito académico. La incorporación de esos archivos al repositorio y la recuperación del código completo de entrenamiento V4 siguen pendientes. No se redistribuyen datos individuales ni pesos sujetos a autorización.

## Arquitectura

Audio → preprocesamiento individual → HeAR congelado (512 características) → agregación → PCA (32 componentes) y escalado → SVM RBF. Rama clínica: edad y cuatro síntomas → regresión logística. Fusión tardía 25 % audio / 75 % clínica, con calibración y umbral congelados.

## Resultados principales

| Evaluación | AUC | Accuracy |
|---|---:|---:|
| RC2 histórico, Zambia (158 participantes) | 0,8286 | 79,11 % |
| RC2 histórico, Kenia (98 participantes) | 0,8168 | 75,51 % |
| V4-RC1, audio (120 participantes, media de 3 teléfonos) | 0,7497 | — |
| V4-RC1, clínica | 0,5582 | 37,50 % |
| V4-RC1, fusión (media de 3 teléfonos) | 0,6073 | 43,33–45,83 % por teléfono |

La concordancia de clasificación multimodal frente al teléfono A fue 237/240 (98,75 %); **no es exactitud diagnóstica**. La modalidad acústica obtuvo +19,15 puntos porcentuales de AUC frente a la clínica en los mismos participantes. RC2 obtuvo cifras históricas superiores a algunas referencias de HeAR y CLAP, bajo protocolos distintos; no implica superioridad demostrada. La fusión final tiene especificidad baja. Las particiones reservadas no participaron en el entrenamiento directo de V4, pero se utilizaron en versiones anteriores.

## Fuentes de datos

- [Google + CIDRZ Health AI Evaluation (Zambia)](https://www.kaggle.com/datasets/googlehealthai/google-health-ai).
- [TBscreen (Kenia)](https://doi.org/10.5281/zenodo.10431329).
- [HeAR: extractor preentrenado](https://huggingface.co/google/hear-pytorch) (no es un dataset).

## Uso y citación

Proyecto académico experimental. Los datos, pesos y derivados están sujetos a sus respectivas condiciones de uso. No se ha concedido todavía una licencia de reutilización del código propio. El manuscrito es un borrador académico, no una publicación aceptada por Riqchary.
