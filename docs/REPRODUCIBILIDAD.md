# Guía de reproducción

## Nivel 1 — Comprobar los resultados agregados (disponible)

Instalar `requirements-reproduccion.txt`. Ejecutar `python scripts/verificar_metricas.py`. Comprueba las matrices y sus métricas, no recalcula el AUC sin puntuaciones individuales. Ejecutar `python scripts/comparacion_bibliografica.py` para reconstruir la comparación descriptiva publicada en el borrador.

## Nivel 2 — Recalcular métricas históricas y figuras con respaldo autorizado

Conservar el ZIP privado original fuera del repositorio. El archivo de referencia inspeccionado contiene la carpeta `PulmoIA_V4/` y 51 archivos. Ejecutar desde la raíz:

```bash
python scripts/verificar_respaldo.py /ruta/al/respaldo.zip
python scripts/metricas_clasificacion.py /ruta/al/respaldo.zip
python scripts/generar_figuras.py /ruta/al/respaldo.zip
```

En Windows utilizar la ruta real entre comillas. Los scripts escriben gráficos en `scripts/figuras/` y métricas agregadas en `scripts/`. La comprobación SHA-256 no deserializa el modelo. RC2 y la ROC OOF se recalculan con predicciones guardadas. Las métricas de V4-RC1 sobre los 120 participantes se reconstruyen a partir de conteos agregados del manuscrito; el respaldo inspeccionado no contiene las predicciones individuales reservadas. No subir el ZIP ni las tablas individuales.

## Nivel 3 — Reproducir entrenamiento desde Kaggle (parcial: V1–V3 disponibles)

Usar los datasets autorizados y los 15 notebooks recuperados, con sus versiones y dependencias originales. Orden: `notebooks/ORDEN_DE_LECTURA.md`. Restaurar los inputs/outputs de cada etapa según los notebooks, semilla y particiones originales. Verificar separación por participante, no por fragmento. No cambiar particiones, umbrales ni pesos para maximizar resultados de evaluación. Conservar el encoder `google/hear-pytorch` en la revisión `f791cd42437c3e268c8ac84707e3508900f65f1a`; comprobar la configuración y el SHA-256 de preprocesamiento antes de ejecutar. El esquema V4 es HeAR congelado, normalización individual, PCA32, SVM RBF, regresión logística clínica y fusión tardía. Los parámetros finales se documentan en `config/configuracion.json`. No se dispone todavía del notebook/código completo que crea el candidato congelado ni de todos los artefactos intermedios: no se garantiza reproducción completa a partir de este paquete.

## Nivel 4 — Inferencia local y Android (código disponible; pesos pendientes)

El código se encuentra en `aplicacion/PulmoIA_Backend` y `aplicacion/PulmoIA_Android`. Seguir `aplicacion/LEEME_EJECUCION.md`. Restaurar ambos modelos autorizados de RC2 y V4-RC1: el motor acústico reutiliza RC2. Windows + Python, dependencias del backend original, JDK 21, Gradle 8.11.1, ADB. La aplicación usa el backend local del PC, no un modelo embebido en el APK; puertos 8000 y 8001 mediante ADB reverse. Usar los scripts de inicio originales después de revisarlos. Restaurar únicamente un modelo autorizado y verificar su hash; nunca cargar joblib de una fuente no confiable. Comparar las salidas con el respaldo posterior de los 120 participantes (`predicciones_reservados_privadas.csv`) si se dispone de acceso autorizado. Documentar diferencias numéricas, métricas, entorno y revisión. No ajustar umbrales en evaluación.

El extractor de clips `scripts/extraer_audios_demo.py` está bloqueado por defecto hasta confirmar permisos de uso; solo opera localmente en Kaggle privado. No subir WAV ni outputs. Los ejemplos no son diagnósticos.

## Entorno de análisis

`requirements-reproduccion.txt` documenta las versiones comprobadas en este entorno para análisis/figuras. No es un entorno bloqueado de entrenamiento ni del backend. Las dependencias y versiones históricas de los notebooks deben recuperarse de los originales.

## Estado de la revisión

Se validó el esquema de 15 notebooks (129 celdas de código no vacías, sin salidas almacenadas), y la sintaxis de los siete archivos Python de aplicación. No se ejecutaron notebooks ni inferencia ni se compiló Android. El respaldo V4 anterior contiene el peso congelado con SHA-256 coincidente, pero no el notebook V4 ni las referencias de los 120 participantes. Los pasos que dependen de esos archivos siguen pendientes.
