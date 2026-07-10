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

from translations import tr, LANG, TEXT, set_lang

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
            f"{tr('app_title')} - v{APP_VERSION}"
        )
        self.geometry("1080x760")
        self.minsize(900, 650)
        self.configure(fg_color=COLOR_BG)

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.files: list[str] = []
        self.results: list[dict] = []
        self.is_busy = False
        self.current_lang = LANG

        self._build_layout()
        self._refresh_language()
        self._check_ffmpeg()

    def _on_close(self):
        process_registry.kill_all()
        self.destroy()

    def _refresh_language(self):
        """Actualiza únicamente los textos visibles sin reconstruir la interfaz."""

        set_lang(self.current_lang)

        self.title(f"{tr('app_title')} - v{APP_VERSION}")

        # Cabecera
        self.header_title.configure(text=tr("app_title"))
        self.header_subtitle.configure(text=tr("subtitle"))

        # Botones
        self.btn_add.configure(text=tr("add"))
        self.btn_clear.configure(text=tr("clear"))
        self.btn_analyze.configure(text=tr("analyze"))
        self.btn_normalize.configure(text=tr("normalize"))
        self.btn_save_report.configure(text=tr("save_report"))
        self.btn_about.configure(text=tr("about"))

        # Solo cambiar el texto de la zona de archivos si NO hay ninguno cargado
        if not self.files:
            self.drop_label.configure(text=tr("drop"))

        # Volver a traducir el estado de FFmpeg
        self._check_ffmpeg()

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

        self.header_title = ctk.CTkLabel(
            header,
            text=tr("app_title"),
            font=ctk.CTkFont(
                family="Segoe UI",
                size=24,
                weight="bold",
            ),
            text_color=COLOR_TEXT,
        )
        self.header_title.grid(row=0, column=0, sticky="w")

        self.header_subtitle = ctk.CTkLabel(
            header,
            text=tr("subtitle"),
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=COLOR_TEXT_MUTED,
        )
        self.header_subtitle.grid(row=1, column=0, sticky="w", pady=(2, 0))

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
            text=tr("drop"),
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
        for i in range(7):
            btn_row.grid_columnconfigure(i, weight=1 if i == 6 else 0)

        self.btn_add = ctk.CTkButton(
            btn_row, text=tr("add"), command=self._browse_files,
            fg_color=COLOR_PANEL, hover_color=COLOR_BORDER, border_width=1,
            border_color=COLOR_BORDER, text_color=COLOR_TEXT, width=150,
        )
        self.btn_add.grid(row=0, column=0, padx=(0, 8))

        self.btn_clear = ctk.CTkButton(
            btn_row, text=tr("clear"), command=self._clear_files,
            fg_color=COLOR_PANEL, hover_color=COLOR_BORDER, border_width=1,
            border_color=COLOR_BORDER, text_color=COLOR_TEXT, width=110,
        )
        self.btn_clear.grid(row=0, column=1, padx=8)

        self.btn_analyze = ctk.CTkButton(
            btn_row, text=tr("analyze"), command=self._start_analysis,
            fg_color=COLOR_ACCENT, hover_color=COLOR_ACCENT_HOVER, width=140,
        )
        self.btn_analyze.grid(row=0, column=2, padx=8)

        self.btn_normalize = ctk.CTkButton(
            btn_row, text=tr("normalize"), command=self._start_normalization,
            fg_color=COLOR_ACCENT, hover_color=COLOR_ACCENT_HOVER, width=140,
        )
        self.btn_normalize.grid(row=0, column=3, padx=8)

        self.btn_save_report = ctk.CTkButton(
            btn_row, text=tr("save_report"), command=self._save_report,
            fg_color="transparent", hover_color=COLOR_BORDER, border_width=1,
            border_color=COLOR_BORDER, text_color=COLOR_TEXT, width=150,
        )
        self.btn_save_report.grid(row=0, column=4, sticky="e")

        self.btn_about = ctk.CTkButton(
            btn_row,
            text=tr("about"),
            command=self._show_about,
            fg_color="transparent",
            hover_color=COLOR_BORDER,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT,
            width=120,
        )
        self.btn_about.grid(row=0, column=5, padx=(8, 0))

        self.btn_lang = ctk.CTkButton(
            btn_row,
            text="🌐 ES / EN",
            command=self._toggle_language,
            fg_color="transparent",
            hover_color=COLOR_BORDER,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT,
            width=95,
        )
        self.btn_lang.grid(row=0, column=6, padx=(8, 0))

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
            tr("results_placeholder") + "\n",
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
            footer, text=tr("ready"), font=ctk.CTkFont(size=11), text_color=COLOR_TEXT_MUTED
        )
        self.status_label.grid(row=1, column=0, sticky="w", pady=(6, 0))

    # ------------------------------------------------------------------
    # Gestión de archivos
    # ------------------------------------------------------------------
    def _check_ffmpeg(self):
        if audio_utils.check_ffmpeg_installed():
            self.ffmpeg_status_label.configure(text=f"✅ {tr('ffmpeg_detected')}", text_color=COLOR_OK)
        else:
            self.ffmpeg_status_label.configure(
                text=f"⚠️ {tr('ffmpeg_not_found')}", text_color=COLOR_WARNING
            )
            messagebox.showwarning(
                tr("ffmpeg_not_found_title"),
                tr("ffmpeg_not_found_msg"),
            )

    def _on_drop(self, event):
        raw_paths = self.tk.splitlist(event.data)
        self._add_files(raw_paths)

    def _browse_files(self):
        paths = filedialog.askopenfilenames(
            title=tr("select_files"),
            filetypes=[
                (tr("supported_files"), " ".join(f"*{ext}" for ext in SUPPORTED_EXTENSIONS)),
                (tr("all_files"), "*.*"),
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
            if len(self.files) <= 6:
                text = tr("files_loaded").format(count=len(self.files), names=names)
            else:
                text = tr("files_loaded_many").format(count=len(self.files))
            self.drop_label.configure(text=text)
            self.status_label.configure(text=tr("files_added").format(count=added))
        elif paths:
            messagebox.showinfo(
                tr("unsupported_format_title"),
                tr("unsupported_format_msg"),
            )

    def _clear_files(self):
        self.files.clear()
        self.results.clear()
        self.drop_label.configure(
            text=tr("drop")
        )
        self._set_results_text(tr("results_placeholder") + "\n")
        self.progress_bar.set(0)
        self.status_label.configure(text=tr("ready"))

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
            f"  {tr('codec')}: {result['codec']}   ·   {tr('bitrate')}: {result['bitrate']}   ·   "
            f"{tr('sample_rate')}: {result['sample_rate']}\n",
            "muted",
        )
        self.results_box.insert(
            "end",
            f"  {tr('integrated_lufs')}: {result['integrated_lufs']:.1f}   ·   "
            f"{tr('true_peak')}: {result['true_peak']:.1f} dBTP   ·   {tr('lra')}: {result['lra']:.1f} {tr('lu')}\n",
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
            messagebox.showinfo(tr("no_files_title"), tr("no_files_analyze"))
            return
        if not audio_utils.check_ffmpeg_installed():
            messagebox.showerror(tr("ffmpeg_not_found_title"), tr("ffmpeg_not_found_msg"))
            return

        self.results.clear()
        self._set_results_text("")
        self._set_busy(True)
        threading.Thread(target=self._run_analysis_thread, daemon=True).start()

    def _run_analysis_thread(self):
        total = len(self.files)
        for i, filepath in enumerate(self.files, start=1):
            self._update_status(tr("analyzing").format(filename=os.path.basename(filepath), current=i, total=total))
            duration = self._get_duration(filepath)
            progress_cb = self._make_progress_callback(duration, i, total)
            try:
                result = audio_utils.analyze_file(filepath, progress_callback=progress_cb)
                self.results.append(result)
                self.after(0, self._append_result_block, result)
            except audio_utils.AudioAnalysisError as e:
                self.after(0, self._append_error_block, filepath, str(e))
            self.after(0, lambda i=i, tot=total: self.progress_bar.set(i / tot))

        self._update_status(tr("analysis_complete").format(completed=len(self.results), total=total))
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
            messagebox.showinfo(tr("no_files_title"), tr("no_files_normalize"))
            return
        if not audio_utils.check_ffmpeg_installed():
            messagebox.showerror(tr("ffmpeg_not_found_title"), tr("ffmpeg_not_found_msg"))
            return

        confirm = messagebox.askyesno(
            tr("confirm_normalize_title"),
            tr("confirm_normalize_msg").format(count=len(self.files)),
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
            self._update_status(tr("analyzing_original").format(filename=os.path.basename(filepath), current=i, total=total))
            try:
                original_analysis = audio_utils.analyze_file(filepath)
            except audio_utils.AudioAnalysisError as e:
                self.after(0, self._append_error_block, filepath, str(e))
                self.after(0, lambda i=i, tot=total: self.progress_bar.set(i / tot))
                continue
            
            self._update_status(tr("normalizing").format(filename=os.path.basename(filepath), current=i, total=total))
            duration = self._get_duration(filepath)
            progress_cb = self._make_progress_callback(duration, i, total)

            def progress_line(line, fp=filepath):
                line = line.strip()

                if not line:
                    return

                if (
                    line.startswith(tr("step"))
                    or line.startswith("🎚️")
                    or line.startswith("✔")
                    or tr("attempt") in line
                    or tr("retrying") in line
                    or "🔎" in line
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
                    tr("verifying").format(filename=os.path.basename(output_path))
                )
            except audio_utils.AudioAnalysisError as e:
                self.after(0, self._append_error_block, filepath, str(e))
                self.after(0, lambda i=i, tot=total: self.progress_bar.set(i / tot))
                continue

            # Re-analizar el archivo normalizado para verificar
            try:
                # Cambiar el texto ANTES de reiniciar la barra para la segunda medición
                self._update_status(
                    tr("analyzing_file").format(
                        filename=os.path.basename(output_path)
                    )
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
            tr("finished").format(seconds=f"{elapsed:.1f}")
        )
        self.after(0, self._set_busy, False)

    def _show_about(self):
        about = ctk.CTkToplevel(self)
        about.title(tr("about_title"))
        about.geometry("430x390")
        about.resizable(False, False)

        about.grab_set()

        ctk.CTkLabel(
            about,
            text=tr("app_title"),
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(pady=(20, 8))

        ctk.CTkLabel(
            about,
            text=f"{tr('version')} {APP_VERSION}",
            font=ctk.CTkFont(size=15)
        ).pack()

        ctk.CTkLabel(
            about,
            text=tr("about_description"),
            justify="center"
        ).pack(pady=15)

        ctk.CTkLabel(
            about,
            text=tr("developed_by"),
            font=ctk.CTkFont(size=13)
        ).pack()

        ctk.CTkLabel(
            about,
            text=tr("brand_name"),
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLOR_ACCENT
        ).pack(pady=(0,20))

        ctk.CTkButton(
            about,
            text=tr("youtube"),
            command=lambda: webbrowser.open("https://youtube.com/@elalehyt"),
            width=220
        ).pack(pady=5)

        ctk.CTkButton(
            about,
            text=tr("website"),
            command=lambda: webbrowser.open("https://website.beacons.ai/elaleh"),
            width=220
        ).pack(pady=5)

        ctk.CTkButton(
            about,
            text=tr("linktree"),
            command=lambda: webbrowser.open("https://linktr.ee/ElAlehYT"),
            width=220
        ).pack(pady=5)

        ctk.CTkLabel(
            about,
            text=tr("copyright"),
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
                tr("file_ready_youtube"),
                "ok",
            )

        else:

            self.results_box.insert(
                "end",
                tr("file_not_ready_youtube"),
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
                tr("status_ok"),
                "ok",
            )

        else:

            self.results_box.insert(
                "end",
                tr("status_error"),
                "error",
            )

            motivos = []

            if not (-14.5 <= analysis["integrated_lufs"] <= -13.8):
                motivos.append(tr("lufs_out_of_range"))

            if analysis["true_peak"] > 2.0:
                motivos.append(tr("true_peak_too_high"))

            if motivos:

                self.results_box.insert(
                    "end",
                    tr("reasons"),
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
            messagebox.showinfo(tr("no_results_title"), tr("no_results_msg"))
            return

        default_name = "elaleh_audio_report.txt"
        path = filedialog.asksaveasfilename(
            title=tr("save_report_title"),
            defaultextension=".txt",
            initialfile=default_name,
            filetypes=[(tr("text_file"), "*.txt")],
        )
        if not path:
            return

        try:
            report.save_report(self.results, path)
            messagebox.showinfo(tr("report_saved_title"), tr("report_saved_msg").format(path=path))
        except OSError as e:
            messagebox.showerror(tr("save_error_title"), str(e))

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

    def _toggle_language(self):
        """Alterna entre español e inglés."""
        self.current_lang = "en" if self.current_lang == "es" else "es"
        set_lang(self.current_lang)
        self._refresh_language()


def main():
    app = ElAlehAudioAnalyzerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
