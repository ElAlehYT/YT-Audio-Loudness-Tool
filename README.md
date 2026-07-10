# YT-Audio-Loudness-Tool

<p>
  <img src="https://img.shields.io/github/downloads/ElAlehYT/YT-Audio-Loudness-Tool/total?label=Downloads&color=blue" alt="Downloads">
  <img src="https://img.shields.io/github/v/release/ElAlehYT/YT-Audio-Loudness-Tool?label=latest%20release&color=blue" alt="latest release">
  <img src="https://img.shields.io/github/stars/ElAlehYT/YT-Audio-Loudness-Tool?style=social" alt="Stars">
  <img src="https://img.shields.io/badge/Python-3.x-blue" alt="Python 3.x">
  <img src="https://img.shields.io/badge/Platform-Windows-lightgrey" alt="Platform Windows">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License">
</p>

Navegation 🌐 [English](#gb-english) | [Español](#es-español)

---

## 🇪🇸 Español

Analizador de loudness para vídeos y audios, pensado para comprobar si tu 
contenido cumple con el estándar de normalización de volumen de YouTube 
(-14 LUFS). Mide LUFS integrados, True Peak y LRA usando `ffmpeg`/`ffprobe`, 
te da un veredicto claro de si tu audio pasa o no los requisitos, y puede 
normalizar el archivo automáticamente en dos pasadas (EBU R128) para 
dejarlo listo para subir.

> ⚠️ **Windows Defender puede mostrar un aviso** diciendo "Windows protegió 
> tu PC" al abrir el `.exe`, ya que no está firmado digitalmente. Simplemente 
> haz clic en **Más información → Ejecutar de todas formas**. Esto es normal 
> en apps de código privado/indie sin certificado de firma. Puedes comprobar 
> el análisis del archivo en VirusTotal y verificar el hash SHA256 incluido 
> en cada release. Es posible que algunos motores de VirusTotal marquen el 
> `.exe` como falso positivo; esto se debe simplemente a la falta de un 
> certificado de firma de código (los certificados rondan los 10$/mes) y 
> no a que el archivo contenga nada malicioso.

> 🔒 **Sobre el código fuente**: este repositorio incluye únicamente el 
> código de la interfaz gráfica (`gui.py`), el punto de entrada (`main.py`) 
> y el registro de procesos (`process_registry.py`) a modo de muestra. La 
> lógica de análisis y normalización de audio (medición de LUFS, algoritmo de 
> normalización en dos pasadas, etc.) es privada y no se publica, ya que es 
> el resultado de bastante tiempo de desarrollo y pruebas propias.

### ✨ Funciones

- **Análisis de loudness**: mide LUFS integrados, True Peak y LRA de cualquier vídeo o audio.
- **Veredicto YouTube**: te dice al instante si tu archivo cumple el rango permitido (-14.5 a -13.8 LUFS, True Peak máx. +2.0 dBTP).
- **Normalización en dos pasadas**: ajusta automáticamente el audio a -14 LUFS / -1 dBTP siguiendo el estándar EBU R128, sin recodificar el vídeo (`-c:v copy`).
- **Informe descargable**: genera un `.txt` con los resultados de todos los archivos analizados.
- **Multiarchivo**: analiza varios archivos en una sola pasada.
- **Sin conexión a internet**: todo el análisis se hace en local con `ffmpeg`, no se envían datos a ningún servidor.

### 📥 Instalación

#### Windows

- **Método tradicional**

  Descarga [FFmpeg](https://ffmpeg.org/download.html) desde su página oficial. Extrae el archivo en `c:/` y copia la carpeta `bin` (donde se encuentra el archivo `ffmpeg.exe`). Abre el Panel de Control → Sistema y Seguridad → Sistema → Configuración avanzada del sistema → Variables de entorno. En Variables del sistema, selecciona `Path` y haz clic en Editar. Haz clic en Nuevo y pega la ruta completa de la carpeta `bin` donde se encuentra `ffmpeg.exe` (por ejemplo, `C:\ffmpeg\bin`). Haz clic en Aceptar para guardar los cambios.

- **Video Tutorial**: puedes ver [este video tutorial](https://www.youtube.com/watch?v=RR1LA7FUE4g&t=1s) si el *método tradicional* no te ha quedado claro.

- **VÍA RÁPIDA**: este comando debe ejecutarse en PowerShell, descargará ffmpeg y lo agregará al path.

  (Se necesita Winget, que generalmente viene instalado por defecto en Windows.)

  ```powershell
  winget install Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
  ```

- **Comprobar la instalación**: para verificar que `ffmpeg` quedó correctamente instalado y accesible desde el path (por cualquiera de los dos métodos anteriores), abre una nueva terminal (PowerShell o CMD) y ejecuta:

  ```powershell
  ffmpeg -version
  ```

  Si ves la información de la versión, ya está listo. Si te da un error de "no se reconoce como comando", cierra y vuelve a abrir la terminal (o reinicia el PC) para que se actualice el path, o revisa que la ruta a la carpeta `bin` se haya añadido correctamente.

Una vez instalado `ffmpeg`, descarga el `.exe` de la [última release](../../releases/latest) (contiene absolutamente todo lo necesario) y ejecuta `YT Audio Loudness Tool.exe`.

### 🙌 Créditos

Si utilizas este proyecto, por favor incluye el crédito a: ElAlehYT (GitHub): https://github.com/ElAlehYT

### 🛠️ Tecnologías utilizadas

- [ffmpeg](https://ffmpeg.org/)
- [PyInstaller](https://pyinstaller.org/)

---

## <a name="gb-english"></a>🇬🇧 English

Loudness analyzer for videos and audio files, built to check whether your 
content complies with YouTube's volume normalization standard (-14 LUFS). 
It measures integrated LUFS, True Peak and LRA using `ffmpeg`/`ffprobe`, 
gives you a clear pass/fail verdict, and can automatically normalize the 
file in two passes (EBU R128) so it's ready to upload.

> ⚠️ **Windows Defender may show a popup** saying "Windows protected your PC" 
> when opening the `.exe`, since it isn't digitally signed. Just click 
> **More info → Run anyway**. This is normal for closed-source/indie apps 
> without a signing certificate. You can check the file analysis on 
> VirusTotal and verify the SHA256 hash included with every release. Some 
> VirusTotal engines may flag the `.exe` as a false positive; this is simply 
> due to the lack of a code-signing certificate (certificates run about 
> $10/month) and not because the file contains anything malicious.

> 🔒 **About the source code**: this repository only includes the graphical 
> interface code (`gui.py`), the entry point (`main.py`) and the process 
> registry (`process_registry.py`) as samples. The audio analysis and 
> normalization logic (LUFS measurement, two-pass normalization algorithm, 
> etc.) is kept private, as it's the result of significant development and 
> testing time on my end.

### ✨ Features

- **Loudness analysis**: measures integrated LUFS, True Peak and LRA of any video or audio file.
- **YouTube verdict**: instantly tells you whether your file passes the allowed range (-14.5 to -13.8 LUFS, max True Peak +2.0 dBTP).
- **Two-pass normalization**: automatically adjusts audio to -14 LUFS / -1 dBTP following the EBU R128 standard, without re-encoding video (`-c:v copy`).
- **Downloadable report**: generates a `.txt` file with the results of all analyzed files.
- **Multi-file**: analyze several files in a single pass.
- **No internet connection**: all analysis happens locally with `ffmpeg`, no data is sent to any server.

### 📥 Installation

#### Windows

- **Traditional way**

  Download [FFmpeg](https://ffmpeg.org/download.html) from its official website. Extract the file in `c:/` and copy the `bin` folder (where the `ffmpeg.exe` file is located). Open Control Panel → System and Security → System → Advanced System Settings → Environment Variables. In System Variables, select `Path` and click Edit. Click New and paste the full path of the `bin` folder where `ffmpeg.exe` is located (e.g. `C:\ffmpeg\bin`). Click OK to save the changes.

- **FAST WAY**: this command has to be executed in admin PowerShell, this will download ffmpeg and add it to path.

  (Winget is required and is usually installed by default on Windows.)

  ```powershell
  winget install Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
  ```

- **Verify the installation**: to check that `ffmpeg` was correctly installed and is accessible from the path (via either method above), open a new terminal (PowerShell or CMD) and run:

  ```powershell
  ffmpeg -version
  ```

  If you see the version info, you're all set. If you get a "not recognized as a command" error, close and reopen the terminal (or restart your PC) so the path updates, or double-check that the `bin` folder path was added correctly.

Once `ffmpeg` is installed, download the `.exe` from the [latest release](../../releases/latest) (it contains absolutely everything you need) and run `YT Audio Loudness Tool.exe`.

### 🙌 Credits

If you use this project, please credit: ElAlehYT (GitHub): https://github.com/ElAlehYT

### 🛠️ Technologies used

- [ffmpeg](https://ffmpeg.org/)
- [PyInstaller](https://pyinstaller.org/)
