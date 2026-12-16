# Aplicación experimental PulmoIA

Código recuperado de los respaldos y scripts originales. Modelo V4 4.0.0-rc1; interfaz Android 0.4.4. No se ejecutaron los instaladores ni se compiló un APK durante la organización. Los payloads de los archivos finales Android/API/audio se comprobaron contra sus hashes originales. Los archivos restantes proceden de los respaldos disponibles (véase el inventario de procedencia). No equivale a una copia directa de la instalación actual del autor.

## Backend Windows
- Python con entorno `.venv` dentro de `PulmoIA_Backend`. Usar `requirements.txt` original y las dependencias adicionales correspondientes a HeAR y a FastAPI (PyTorch CPU, python-multipart cuando sea requerido). Conservar versiones del entorno experimental; los notebooks contienen las dependencias de investigación.
- Restaurar los dos archivos de modelo autorizados en `PulmoIA_Backend/PulmoIA_V3_RC2/modelo_pulmoia_rc2.joblib` y `PulmoIA_Backend/PulmoIA_V4_Candidato/modelo_pulmoia_v4_rc1.joblib`, con sus archivos de configuración y hashes. La rama acústica V4 reutiliza `motor.py` de RC2 para HeAR. Los pesos de ambos clasificadores no se incluyen para no redistribuir representaciones derivadas de los pacientes. Deben obtenerse del respaldo propio, bajo las condiciones de acceso correspondientes. No cargar archivos joblib de fuentes no confiables.
- Obtener HeAR con la revisión y condiciones indicadas en `PulmoIA_Backend/cache/PROCEDENCIA.md`. El lanzador original espera el caché `D:\PulmoIA_Cache\hub`, en modo offline. Adaptar las rutas si el evaluador tiene otra instalación.
- Ejecutar `Iniciar_PulmoIA_V4.bat`; servidor local en `127.0.0.1:8001`. El backend no es una API clínica validada.

## Android
- Proyecto `PulmoIA_Android`: Java, HTML/CSS/JS y Gradle. JDK 21, SDK Android 35 y Gradle 8.11.1, según el entorno del proyecto. Configurar `JAVA_HOME`, Android SDK y ejecutar `Compilar_APK.ps1` en PowerShell. Se requiere el SDK y acceso a dependencias de compilación.
- El script `Conectar_Celular.ps1 -Instalar` instala el APK una vez compilado y usa ADB reverse (celular 8000 → PC 8001). Activar depuración USB/inalámbrica y autorizar el dispositivo. Ejecutar desde PowerShell en la raíz de esta carpeta.
- No se adjunta el APK: no estaba en los archivos recibidos. Puede añadirse la copia original instalada en Windows o compilarla con el entorno descrito.

## Alcance
El prototipo no funciona como modelo autónomo en el teléfono; necesita el servidor Windows. Es un trabajo académico experimental sin validación clínica. No diagnostica tuberculosis ni sustituye atención sanitaria.
