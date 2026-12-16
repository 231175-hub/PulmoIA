# Notebooks originales de investigación

Las copias de entrega conservan el código y el texto fuente de las celdas. Se retiraron las salidas almacenadas, los contadores de ejecución y los metadatos de ejecución/estado de widgets para disminuir la exposición de datos de participantes. Se conservó la configuración Kaggle, incluidos los identificadores de dependencias originales. No se reejecutaron ni reentrenaron modelos.

## V1 — Desarrollo inicial (8 notebooks)
01 Exploración y auditoría de Zambia; 02 preprocesamiento; 03 entrenamiento de modelos de referencia y CNN; 04 evaluación; 05 exploración de TBscreen; 06 preprocesamiento TBscreen; 07 evaluación externa; 08 prototipo de inferencia.

## V2 — Mejora metodológica (6 notebooks)
01 Auditoría de datos; 02 transfer learning; 03 ampliación de datos; 04 extracción HeAR; 05 evaluación final; 06 evaluación externa.

## V3 — Aprendizaje multidominio (1 notebook)
01 Entrenamiento multidominio, validación anidada y robustez, entre otros experimentos históricos.

## V4 — Pendiente de adjuntar notebook original
El ZIP de resultados V4 recibido no contiene ningún notebook ni código completo de entrenamiento V4. Se incluyen las métricas agregadas que sí estaban disponibles y el código de inferencia V4 recuperado de los scripts originales. No se presenta ese código de inferencia como sustituto del entrenamiento. Si se recupera el notebook de Kaggle V4, debe añadirse tras revisar sus salidas y credenciales.

## Uso
Abrir en Jupyter o importar a Kaggle. Para ejecutar, restaurar datasets y dependencias de etapas previas usando las rutas de los notebooks; ajustar el entorno y los permisos. En las etapas HeAR se usa el secreto `HF_TOKEN` de Kaggle; cada evaluador autorizado debe configurar el suyo. Los notebooks corresponden a distintas versiones y no son todos parte del modelo final.
