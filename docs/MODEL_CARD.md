# Ficha de modelo — V4-RC1

- Tarea: clasificación binaria experimental de TB mediante tos y síntomas, investigación retrospectiva.
- Encoder congelado HeAR, entrada remuestreada a 16 kHz, 32 000 muestras; agregación por participante, PCA32 y SVM RBF. Rama clínica: fiebre, sudoración nocturna, pérdida de peso, hemoptisis y edad. Fusión audio/clínica 0,25/0,75. Configuración exacta en `config/configuracion.json`.
- Desarrollo: 256 participantes (153 negativos, 103 positivos). Evaluación posterior: 120 personas de Zambia (98 negativos, 22 positivos); tres teléfonos, 360 salidas, no 360 personas. RC2 es histórico, distinto de V4-RC1.
- AUC medio audio 0,7497, fusión 0,6073 y clínica 0,5582. Sensibilidad de fusión 77,27 %, especificidad 35,71–38,78 %. Concordancia frente al teléfono A: 98,75 %. Calibración acústica adicional no superó consistentemente una referencia constante.
- Limitaciones: desbalance, cohortes de dos países, generalización no demostrada a dispositivos arbitrarios, evaluación posterior no completamente independiente del historial de desarrollo, baja especificidad de la fusión. No uso clínico ni estimación de riesgo individual.
- Pesos no incluidos. Revisar licencias, privacidad (los SVM pueden retener vectores de soporte derivados de personas) y permisos antes de cualquier redistribución.
