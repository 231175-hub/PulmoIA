# Guía de reproducción

## Nivel 1 — Comprobación disponible sin datos individuales

Clonar el repositorio:

```bash
git clone https://github.com/231175-hub/PulmoIA.git
cd PulmoIA
python scripts/verificar_metricas.py
```

El script utiliza solamente la biblioteca estándar de Python. Verifica las métricas derivadas de matrices de confusión. No recalcula AUC sin puntuaciones individuales.

## Nivel 2 — Reproducción de experimentos históricos (pendiente de carga de archivos)

El paquete local contiene 15 notebooks V1–V3. Las etapas V1 son exploración, preprocesamiento, entrenamiento, evaluación, exploración TBscreen, preprocesamiento TBscreen, evaluación externa y prototipo. V2 comprende auditoría, transfer learning, ampliación, HeAR, evaluación final y evaluación externa. V3 incluye entrenamiento multidominio. Restaurar los inputs y outputs de cada etapa en Kaggle, con permisos y dependencias originales. No cambiar las particiones ni utilizar etiquetas de prueba para ajustar hiperparámetros.

## Nivel 3 — Reproducir V4-RC1 (parcial)

Encoder google/hear-pytorch congelado, revisión f791cd42437c3e268c8ac84707e3508900f65f1a; normalización individual, PCA32, SVM RBF, regresión logística clínica y fusión tardía. El código completo de entrenamiento V4 y los pesos autorizados todavía no están disponibles públicamente. La evaluación posterior comprende 120 participantes, reservados del entrenamiento directo V4, pero utilizados en versiones anteriores. No constituye una validación totalmente independiente.

## Nivel 4 — Aplicación (pendiente de carga del código fuente)

El prototipo utiliza Windows con backend Python y Android con WebView; ADB reverse en los puertos 8000 y 8001. JDK 21 y Gradle 8.11.1. Requiere pesos autorizados RC2 y V4-RC1, verificados por hash, y acceso autorizado a HeAR. No cargar archivos joblib de origen no confiable. No se redistribuyen respaldos privados.

## Estado

Las métricas agregadas se pueden comprobar; no se ha completado la reproducción integral desde cero. No se incluyen datos clínicos individuales, grabaciones ni pesos de redistribución pendiente. Uso exclusivamente de investigación, no diagnóstico.
