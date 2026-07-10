"""
ElAleh YouTube Audio Analyzer
------------------------------
Registro global de procesos FFmpeg/FFprobe.

Permite registrar todos los procesos lanzados durante el análisis y la
normalización para poder cancelarlos correctamente cuando el usuario
cierra la aplicación.

Así evitamos procesos huérfanos consumiendo CPU en segundo plano.
"""

from __future__ import annotations

import threading

_lock = threading.Lock()
_active_processes = set()


def register(process) -> None:
    """
    Registra un proceso activo.
    """
    if process is None:
        return

    with _lock:
        _active_processes.add(process)


def unregister(process) -> None:
    """
    Elimina un proceso del registro.
    """
    if process is None:
        return

    with _lock:
        _active_processes.discard(process)


def kill_all() -> None:
    """
    Mata todos los procesos registrados que continúen ejecutándose.
    """
    with _lock:
        processes = list(_active_processes)
        _active_processes.clear()

    for process in processes:
        try:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=2)
        except Exception:
            pass


def active_count() -> int:
    """
    Devuelve el número de procesos registrados.
    """
    with _lock:
        return len(_active_processes)