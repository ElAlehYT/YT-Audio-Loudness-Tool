"""
ElAleh YouTube Audio Analyzer
------------------------------
Interfaz gráfica (CustomTkinter + drag & drop) en tema oscuro,
con la paleta azul de la marca ElAleh (#1a4fff).
"""

import os
import re
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox
import webbrowser

import customtkinter as ctk
from tkinterdnd2 import DND_FILES, TkinterDnD

import audio_utils
import normalizer
import process_registry
import report

APP_VERSION = "1.0.0"

# ---------------------------------------------------------------------------
# Paleta de marca ElAleh
# ---------------------------------------------------------------------------
COLOR_BG = "#0d1117"
COLOR_PANEL = "#151b23"
COLOR_ACCENT = "#1a4fff"
COLOR_ACCENT_HOVER = "#3d68ff"
COLOR_TEXT = "#e6edf3"
COLOR_TEXT_MUTED = "#8b949e"
COLOR_OK = "#2ecc71"
COLOR_WARNING = "#f5b041"
COLOR_ERROR = "#e74c3c"
COLOR_BORDER = "#2a3441"

SUPPORTED_EXTENSIONS = (
    ".mp4", ".mov", ".mkv", ".avi", ".webm",
    ".mp3", ".wav", ".m4a", ".aac", ".flac",
)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class ElAlehAudioAnalyzerApp(ctk.CTk, TkinterDnD.DnDWrapper):
    """Ventana principal de la aplicación."""

    def __init__(self):
        super().__init__()
        self.TkdndVersion = TkinterDnD._require(self)

        self.title(
            f"ElAleh YouTube Audio Analyzer - v{APP_VERSION}"
        )
        self.geometry("880x640")
        self.minsize(760, 560)
        self.configure(fg_color=COLOR_BG)

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.files: list[str] = []
        self.results: list[dict] = []
        self.is_busy = False

        self._build_layout()
        self._check_ffmpeg()

    def _on_close(self):
        process_registry.kill_all()
        self.destroy()

    # ------------------------------------------------------------------
    # Construcción de la interfaz
    # ------------------------------------------------------------------
    def _build_layout(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._build_header()
        self._build_drop_zone()
        self._build_results_area()
        self._build_footer()

    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 10))
        header.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            header,
            text="ElAleh YouTube Audio Analyzer",
            font=ctk.CTkFont(
                family="Segoe UI",
                size=24,
                weight="bold",
            ),
            text_color=COLOR_TEXT,
        )
        title.grid(row=0, column=0, sticky="w")

        subtitle = ctk.CTkLabel(
            header,
            text="Análisis y normalización profesional para YouTube",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=COLOR_TEXT_MUTED,
        )
        subtitle.grid(row=1, column=0, sticky="w", pady=(2, 0))

        self.ffmpeg_status_label = ctk.CTkLabel(
            header, text="", font=ctk.CTkFont(size=11), text_color=COLOR_TEXT_MUTED
        )
        self.ffmpeg_status_label.grid(row=0, column=1, rowspan=2, sticky="e")

    def _build_drop_zone(self):
        outer = ctk.CTkFrame(self, fg_color="transparent")
        outer.grid(row=1, column=0, sticky="ew", padx=24, pady=8)
        outer.grid_columnconfigure(0, weight=1)

        self.drop_frame = ctk.CTkFrame(
            outer,
            fg_color=COLOR_PANEL,
            border_color=COLOR_ACCENT,
            border_width=2,
            corner_radius=12,
            height=110,
        )
        self.drop_frame.grid(row=0, column=0, sticky="ew")
        self.drop_frame.grid_propagate(False)
        self.drop_frame.grid_columnconfigure(0, weight=1)
        self.drop_frame.grid_rowconfigure(0, weight=1)

        self.drop_label = ctk.CTkLabel(
            self.drop_frame,
            text="⬇  Arrastra aquí tus vídeos o audios  ·  o haz clic para elegir archivos",
            font=ctk.CTkFont(size=13),
            text_color=COLOR_TEXT_MUTED,
        )
        self.drop_label.grid(row=0, column=0, sticky="nsew")

        # Drag & drop
        self.drop_frame.drop_target_register(DND_FILES)  # type: ignore[attr-defined]
        self.drop_frame.dnd_bind("<<Drop>>", self._on_drop)  # type: ignore[attr-defined]
        self.drop_frame.bind("<Button-1>", lambda e: self._browse_files())
        self.drop_label.bind("<Button-1>", lambda e: self._browse_files())

        # Barra de botones
        btn_row = ctk.CTkFrame(outer, fg_color="transparent")
        btn_row.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        for i in range(6):
            btn_row.grid_columnconfigure(i, weight=1 if i == 5 else 0)

        self.btn_add = ctk.CTkButton(
            btn_row, text="➕ Añadir archivos", command=self._browse_files,
            fg_color=COLOR_PANEL, hover_color=COLOR_BORDER, border_width=1,
            border_color=COLOR_BORDER, text_color=COLOR_TEXT, width=150,
        )
        self.btn_add.grid(row=0, column=0, padx=(0, 8))

        self.btn_clear = ctk.CTkButton(
            btn_row, text="🗑 Limpiar", command=self._clear_files,
            fg_color=COLOR_PANEL, hover_color=COLOR_BORDER, border_width=1,
            border_color=COLOR_BORDER, text_color=COLOR_TEXT, width=110,
        )
        self.btn_clear.grid(row=0, column=1, padx=8)

        self.btn_analyze = ctk.CTkButton(
            btn_row, text="📊 Analizar", command=self._start_analysis,
            fg_color=COLOR_ACCENT, hover_color=COLOR_ACCENT_HOVER, width=140,
        )
        self.btn_analyze.grid(row=0, column=2, padx=8)

        self.btn_normalize = ctk.CTkButton(
            btn_row, text="🎬 Normalizar", command=self._start_normalization,
            fg_color=COLOR_ACCENT, hover_color=COLOR_ACCENT_HOVER, width=140,
        )
        self.btn_normalize.grid(row=0, column=3, padx=8)

        self.btn_save_report = ctk.CTkButton(
            btn_row, text="📄 Guardar informe", command=self._save_report,
            fg_color="transparent", hover_color=COLOR_BORDER, border_width=1,
            border_color=COLOR_BORDER, text_color=COLOR_TEXT, width=150,
        )
        self.btn_save_report.grid(row=0, column=4, sticky="e")

        self.btn_about = ctk.CTkButton(
            btn_row,
            text="ℹ Acerca de",
            command=self._show_about,
            fg_color="transparent",
            hover_color=COLOR_BORDER,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT,
            width=120,
        )
        self.btn_about.grid(row=0, column=5, padx=(8, 0))

    def _build_results_area(self):
        container = ctk.CTkFrame(self, fg_color=COLOR_PANEL, corner_radius=12)
        container.grid(row=2, column=0, sticky="nsew", padx=24, pady=8)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(0, weight=1)

        self.results_box = ctk.CTkTextbox(
            container,
            fg_color=COLOR_PANEL,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(family="Consolas", size=12),
            corner_radius=12,
            wrap="word",
        )
        self.results_box.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.results_box.insert(
            "1.0",
            "Los resultados del análisis aparecerán aquí.\n"
            "Añade uno o varios archivos y pulsa \"Analizar\".\n",
        )
        self.results_box.configure(state="disabled")

        # Tags de color para los veredictos
        self.results_box.tag_config("ok", foreground=COLOR_OK)
        self.results_box.tag_config("warning", foreground=COLOR_WARNING)
        self.results_box.tag_config("error", foreground=COLOR_ERROR)
        self.results_box.tag_config("muted", foreground=COLOR_TEXT_MUTED)
        self.results_box.tag_config("title", foreground=COLOR_ACCENT)

    def _build_footer(self):
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", padx=24, pady=(4, 18))
        footer.grid_columnconfigure(0, weight=1)

        self.progress_bar = ctk.CTkProgressBar(
            footer, fg_color=COLOR_PANEL, progress_color=COLOR_ACCENT, height=10
        )
        self.progress_bar.grid(row=0, column=0, sticky="ew")
        self.progress_bar.set(0)

        self.status_label = ctk.CTkLabel(
            footer, text="Listo.", font=ctk.CTkFont(size=11), text_color=COLOR_TEXT_MUTED
        )
        self.status_label.grid(row=1, column=0, sticky="w", pady=(6, 0))

    # ------------------------------------------------------------------
    # Gestión de archivos
    # ------------------------------------------------------------------
    def _check_ffmpeg(self):
        if audio_utils.check_ffmpeg_installed():
            self.ffmpeg_status_label.configure(text="✅ ffmpeg detectado", text_color=COLOR_OK)
        else:
            self.ffmpeg_status_label.configure(
                text="⚠️ ffmpeg no encontrado en el PATH", text_color=COLOR_WARNING
            )
            messagebox.showwarning(
                "ffmpeg no encontrado",
                "No se ha detectado ffmpeg/ffprobe en el PATH del sistema.\n\n"
                "Descárgalo de https://ffmpeg.org/download.html y añade la carpeta "
                "'bin' a la variable de entorno PATH de Windows para poder "
                "analizar y normalizar archivos.",
            )

    def _on_drop(self, event):
        raw_paths = self.tk.splitlist(event.data)
        self._add_files(raw_paths)

    def _browse_files(self):
        paths = filedialog.askopenfilenames(
            title="Selecciona vídeos o audios",
            filetypes=[
                ("Vídeos y audios soportados", " ".join(f"*{ext}" for ext in SUPPORTED_EXTENSIONS)),
                ("Todos los archivos", "*.*"),
            ],
        )
        if paths:
            self._add_files(paths)

    def _add_files(self, paths):
        added = 0
        for p in paths:
            p = p.strip("{}")  # tkinterdnd2 puede envolver rutas con espacios en llaves
            if not os.path.isfile(p):
                continue
            ext = os.path.splitext(p)[1].lower()
            if ext not in SUPPORTED_EXTENSIONS:
                continue
            if p not in self.files:
                self.files.append(p)
                added += 1

        if added:
            names = "\n".join(f"  • {os.path.basename(f)}" for f in self.files)
            self.drop_label.configure(
                text=f"{len(self.files)} archivo(s) cargado(s):\n{names}"
                if len(self.files) <= 6
                else f"{len(self.files)} archivos cargados. Pulsa 'Analizar' cuando estés listo."
            )
            self.status_label.configure(text=f"{added} archivo(s) añadido(s).")
        elif paths:
            messagebox.showinfo(
                "Formato no soportado",
                "Alguno de los archivos no tiene un formato de vídeo/audio soportado.",
            )

    def _clear_files(self):
        self.files.clear()
        self.results.clear()
        self.drop_label.configure(
            text="⬇  Arrastra aquí tus vídeos o audios  ·  o haz clic para elegir archivos"
        )
        self._set_results_text("Los resultados del análisis aparecerán aquí.\n")
        self.progress_bar.set(0)
        self.status_label.configure(text="Listo.")

    # ------------------------------------------------------------------
    # Helpers de UI
    # ------------------------------------------------------------------
    def _set_results_text(self, text):
        self.results_box.configure(state="normal")
        self.results_box.delete("1.0", "end")
        self.results_box.insert("1.0", text)
        self.results_box.configure(state="disabled")

    def _append_result_block(self, result: dict):
        self.results_box.configure(state="normal")
        self.results_box.insert("end", f"\n{os.path.basename(result['filepath'])}\n", "title")
        self.results_box.insert("end", "─" * 50 + "\n", "muted")
        self.results_box.insert(
            "end",
            f"  Codec: {result['codec']}   ·   Bitrate: {result['bitrate']}   ·   "
            f"Muestreo: {result['sample_rate']}\n",
            "muted",
        )
        self.results_box.insert(
            "end",
            f"  LUFS integrado: {result['integrated_lufs']:.1f}   ·   "
            f"True Peak: {result['true_peak']:.1f} dBTP   ·   LRA: {result['lra']:.1f} LU\n",
            "muted",
        )
        self.results_box.insert("end", f"  {result['verdict_message']}\n", result["verdict_status"])
        self.results_box.configure(state="disabled")
        self.results_box.see("end")

    def _set_busy(self, busy: bool):
        self.is_busy = busy
        state = "disabled" if busy else "normal"
        for btn in (self.btn_add, self.btn_clear, self.btn_analyze, self.btn_normalize, self.btn_save_report):
            btn.configure(state=state)

    # ------------------------------------------------------------------
    # Análisis
    # ------------------------------------------------------------------
    def _start_analysis(self):
        if self.is_busy:
            return
        if not self.files:
            messagebox.showinfo("Sin archivos", "Añade al menos un archivo para analizar.")
            return
        if not audio_utils.check_ffmpeg_installed():
            messagebox.showerror("ffmpeg no encontrado", "Instala ffmpeg y añádelo al PATH antes de continuar.")
            return

        self.results.clear()
        self._set_results_text("")
        self._set_busy(True)
        threading.Thread(target=self._run_analysis_thread, daemon=True).start()

    def _run_analysis_thread(self):
        total = len(self.files)
        for i, filepath in enumerate(self.files, start=1):
            self._update_status(f"Analizando {os.path.basename(filepath)} ({i}/{total})...")
            duration = self._get_duration(filepath)
            progress_cb = self._make_progress_callback(duration, i, total)
            try:
                result = audio_utils.analyze_file(filepath, progress_callback=progress_cb)
                self.results.append(result)
                self.after(0, self._append_result_block, result)
            except audio_utils.AudioAnalysisError as e:
                self.after(0, self._append_error_block, filepath, str(e))
            self.after(0, lambda i=i, tot=total: self.progress_bar.set(i / tot))

        self._update_status(f"Análisis completo: {len(self.results)}/{total} archivo(s) procesados.")
        self.after(0, self._set_busy, False)

    def _append_error_block(self, filepath, message):
        self.results_box.configure(state="normal")
        self.results_box.insert("end", f"\n{os.path.basename(filepath)}\n", "title")
        self.results_box.insert("end", f"  ⚠ {message}\n", "warning")
        self.results_box.configure(state="disabled")
        self.results_box.see("end")

    # ------------------------------------------------------------------
    # Normalización
    # ------------------------------------------------------------------
    def _start_normalization(self):
        if self.is_busy:
            return
        if not self.files:
            messagebox.showinfo("Sin archivos", "Añade al menos un archivo para normalizar.")
            return
        if not audio_utils.check_ffmpeg_installed():
            messagebox.showerror("ffmpeg no encontrado", "Instala ffmpeg y añádelo al PATH antes de continuar.")
            return

        confirm = messagebox.askyesno(
            "Confirmar normalización",
            f"Se van a normalizar {len(self.files)} archivo(s) a -14 LUFS / -1 dBTP.\n"
            "Se generará una copia nueva con el sufijo '_normalizado' junto al original.\n\n"
            "¿Continuar?",
        )
        if not confirm:
            return

        self._set_busy(True)
        threading.Thread(target=self._run_normalization_thread, daemon=True).start()

    def _run_normalization_thread(self):
        start_time = time.perf_counter()
        total = len(self.files)
        generated = 0
        verified = 0
        for i, filepath in enumerate(self.files, start=1):
            # Analizar el archivo original para comparar después
            self._update_status(f"Analizando original {os.path.basename(filepath)} ({i}/{total})...")
            try:
                original_analysis = audio_utils.analyze_file(filepath)
            except audio_utils.AudioAnalysisError as e:
                self.after(0, self._append_error_block, filepath, str(e))
                self.after(0, lambda i=i, tot=total: self.progress_bar.set(i / tot))
                continue
            
            self._update_status(f"Normalizando {os.path.basename(filepath)} ({i}/{total})...")
            duration = self._get_duration(filepath)
            progress_cb = self._make_progress_callback(duration, i, total)

            def progress_line(line, fp=filepath):
                line = line.strip()

                if not line:
                    return

                if (
                    line.startswith("Paso")
                    or line.startswith("🎚️")
                    or line.startswith("✔")
                    or "Intento" in line
                    or "Reintentando" in line
                    or "🔎 Verificando resultado" in line
                ):
                    self._update_status(line)

            combined_cb = (
                lambda line, pc=progress_cb, pl=progress_line: (
                    pl(line), pc(line) if pc else None
                )
            )

            try:
                result = normalizer.normalize_file(
                    filepath,
                    progress_callback=combined_cb,
                )

                output_path = result["output_path"]

                generated += 1

                self._update_status(
                    f"🔎 Analizando {os.path.basename(output_path)}..."
                )
            except audio_utils.AudioAnalysisError as e:
                self.after(0, self._append_error_block, filepath, str(e))
                self.after(0, lambda i=i, tot=total: self.progress_bar.set(i / tot))
                continue

            # Re-analizar el archivo normalizado para verificar
            try:
                # Cambiar el texto ANTES de reiniciar la barra para la segunda medición
                self._update_status(
                    f"🔎 Analizando {os.path.basename(output_path)}..."
                )

                # Reiniciamos la barra para mostrar el progreso del análisis final
                self.after(0, lambda: self.progress_bar.set((i - 1) / total))

                verify_cb = self._make_progress_callback(
                    self._get_duration(output_path),
                    i,
                    total,
                )

                analysis = audio_utils.analyze_file(
                    output_path,
                    progress_callback=verify_cb,
                )

                if analysis["verdict_status"] == "ok":
                    verified += 1
                    self.after(
                        0,
                        lambda: self._append_normalized_block(
                            filepath, output_path, analysis, original_analysis
                        ),
                    )
                else:
                    self.after(
                        0,
                        self._append_error_block,
                        output_path,
                        analysis["verdict_message"],
                    )
            except audio_utils.AudioAnalysisError as e:
                self.after(
                    0,
                    self._append_error_block,
                    output_path,
                    str(e),
                )
            self.after(0, lambda i=i, tot=total: self.progress_bar.set(i / tot))

        elapsed = time.perf_counter() - start_time
        self._update_status(
            f"✅ Finalizado ({elapsed:.1f} segundos)"
        )
        self.after(0, self._set_busy, False)

    def _show_about(self):
        about = ctk.CTkToplevel(self)
        about.title("Acerca de")
        about.geometry("430x390")
        about.resizable(False, False)

        about.grab_set()

        ctk.CTkLabel(
            about,
            text="ElAleh YouTube Audio Analyzer",
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(pady=(20, 8))

        ctk.CTkLabel(
            about,
            text=f"Versión {APP_VERSION}",
            font=ctk.CTkFont(size=15)
        ).pack()

        ctk.CTkLabel(
            about,
            text=(
                "Analiza y normaliza audio para YouTube\n"
                "mediante FFmpeg Loudnorm (EBU R128)."
            ),
            justify="center"
        ).pack(pady=15)

        ctk.CTkLabel(
            about,
            text="Desarrollado por",
            font=ctk.CTkFont(size=13)
        ).pack()

        ctk.CTkLabel(
            about,
            text="ElAleh",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLOR_ACCENT
        ).pack(pady=(0,20))

        ctk.CTkButton(
            about,
            text="📺 YouTube",
            command=lambda: webbrowser.open("https://youtube.com/@elalehyt"),
            width=220
        ).pack(pady=5)

        ctk.CTkButton(
            about,
            text="🌐 Página web",
            command=lambda: webbrowser.open("https://website.beacons.ai/elaleh"),
            width=220
        ).pack(pady=5)

        ctk.CTkButton(
            about,
            text="🌲 Linktree",
            command=lambda: webbrowser.open("https://linktr.ee/ElAlehYT"),
            width=220
        ).pack(pady=5)

        ctk.CTkLabel(
            about,
            text="© 2026 ElAleh",
            text_color=COLOR_TEXT_MUTED
        ).pack(side="bottom", pady=15)

    def _append_normalized_block(
        self,
        original,
        output_path,
        analysis,
        original_analysis,
    ):
        self.results_box.configure(state="normal")

        status_ok = analysis["verdict_status"] == "ok"

        self.results_box.insert(
            "end",
            "\n"
            + "═" * 54
            + "\n",
            "muted",
        )

        self.results_box.insert(
            "end",
            f"📄 {os.path.basename(output_path)}\n\n",
            "title",
        )

        if status_ok:

            self.results_box.insert(
                "end",
                "✅ Archivo listo para YouTube\n\n",
                "ok",
            )

        else:

            self.results_box.insert(
                "end",
                "⚠ Archivo no listo para YouTube\n\n",
                "warning",
            )

        self.results_box.insert(
            "end",
            f"LUFS............. {analysis['integrated_lufs']:.1f} LUFS\n"
        )

        self.results_box.insert(
            "end",
            f"True Peak........ {analysis['true_peak']:.1f} dBTP\n"
        )

        self.results_box.insert(
            "end",
            f"LRA.............. {analysis['lra']:.1f} LU\n\n"
        )

        if status_ok:

            self.results_box.insert(
                "end",
                "Estado........... ✅ Dentro de los parámetros\n",
                "ok",
            )

        else:

            self.results_box.insert(
                "end",
                "Estado........... ❌ Fuera de los parámetros\n\n",
                "error",
            )

            motivos = []

            if not (-14.5 <= analysis["integrated_lufs"] <= -13.8):
                motivos.append("• LUFS fuera del rango permitido")

            if analysis["true_peak"] > 2.0:
                motivos.append("• True Peak superior a +2.0 dBTP")

            if motivos:

                self.results_box.insert(
                    "end",
                    "Motivos:\n\n",
                    "warning",
                )

                for motivo in motivos:
                    self.results_box.insert(
                        "end",
                        motivo + "\n",
                        "warning",
                    )

        self.results_box.insert(
            "end",
            "\n"
            + "═" * 54
            + "\n",
            "muted",
        )

        self.results_box.configure(state="disabled")
        self.results_box.see("end")

    # ------------------------------------------------------------------
    # Informe
    # ------------------------------------------------------------------
    def _save_report(self):
        if not self.results:
            messagebox.showinfo("Sin resultados", "Analiza algún archivo antes de guardar el informe.")
            return

        default_name = "elaleh_audio_report.txt"
        path = filedialog.asksaveasfilename(
            title="Guardar informe",
            defaultextension=".txt",
            initialfile=default_name,
            filetypes=[("Archivo de texto", "*.txt")],
        )
        if not path:
            return

        try:
            report.save_report(self.results, path)
            messagebox.showinfo("Informe guardado", f"Informe guardado en:\n{path}")
        except OSError as e:
            messagebox.showerror("Error al guardar", str(e))

    # ------------------------------------------------------------------
    # Utilidades de progreso
    # ------------------------------------------------------------------
    @staticmethod
    def _get_duration(filepath: str) -> float:
        """Devuelve la duración en segundos del archivo vía ffprobe."""
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            filepath,
        ]
        startupinfo = None
        creationflags = 0
        if sys.platform == "win32":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            creationflags = subprocess.CREATE_NO_WINDOW
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True,
                creationflags=creationflags, startupinfo=startupinfo,
            )
            if result.returncode == 0:
                return float(result.stdout.strip())
        except (ValueError, OSError):
            pass
        return 0.0

    def _make_progress_callback(self, duration: float, file_index: int, total: int):
        """Crea un callback que parsea `time=` de líneas ffmpeg y actualiza la barra."""
        if duration <= 0:
            return None  # sin duración → no se puede hacer progreso continuo
        def callback(line: str, dur=duration, idx=file_index, tot=total):
            match = re.search(r"time=(\d+):(\d+):(\d+)\.(\d+)", line)
            if match:
                h, m, s, c = map(int, match.groups())
                elapsed = h * 3600 + m * 60 + s + c / 100
                file_progress = min(elapsed / dur, 1.0)
                overall = (idx - 1 + file_progress) / tot
                self.after(0, lambda p=overall: self.progress_bar.set(p))
        return callback

    def _update_status(self, text):
        self.after(0, lambda: self.status_label.configure(text=text))

    def _update_progress(self, fraction):
        self.after(0, lambda: self.progress_bar.set(fraction))


def main():
    app = ElAlehAudioAnalyzerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
