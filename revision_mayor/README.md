# PulmoIA — revisión mayor

Evaluación retrospectiva de 120 participantes (22 positivos y 98 negativos), excluidos del entrenamiento directo del candidato V4-RC1. Las particiones se utilizaron en versiones anteriores: no constituye validación externa independiente.

| Modalidad | AUC macro | IC 95 % |
|---|---:|---:|
| Clínica compartida | 0.5582 | 0.4339–0.6832 |
| Audio | 0.7497 | 0.6478–0.8369 |
| Fusión 25 % audio / 75 % clínica | 0.6073 | 0.4799–0.7335 |

Bootstrap estratificado por participante, 5000 réplicas. Diferencia pareada fusión menos audio: −0.1424 (IC 95 % −0.2970 a 0.0043). Sensibilidad de fusión: 77.27 %; especificidad macro: 37.41 %. Concordancia frente al teléfono A: 98.75 %, no exactitud diagnóstica ni evidencia de invariancia acústica. La rama clínica es compartida por construcción.

## Ablación exploratoria

| Peso audio | AUC macro |
|---:|---:|
| 0 % | 0.5582 |
| 10 % | 0.5833 |
| 25 % | 0.6073 |
| 50 % | 0.6541 |
| 75 % | 0.7277 |
| 100 % | 0.7497 |

No se modificó el candidato congelado ni se seleccionó un nuevo modelo. Los intervalos son exploratorios, sin ajuste por multiplicidad.

## Datos y ética

- Zambia: https://www.kaggle.com/datasets/googlehealthai/google-health-ai (ODbL 1.0 reportada, asociación pendiente de comprobación documental).
- Kenia: https://doi.org/10.5281/zenodo.10431329 (CC BY 4.0 reportada, asociación pendiente de comprobación documental).
- HeAR: https://huggingface.co/google/hear-pytorch; código de terceros Apache 2.0, pesos sujetos a sus condiciones de acceso.

No se redistribuyen audios, registros individuales ni pesos privados. La determinación ética institucional del análisis secundario permanece pendiente. Prototipo académico, no validado para uso clínico.

La publicación inicial se conserva como historial. El código original de entrenamiento V4 y los pesos autorizados siguen siendo requisitos pendientes para una reproducción integral.
