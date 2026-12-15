# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Lanzar procesos sin ``fork``.

En macOS, ``subprocess`` hace ``fork`` salvo que se cumplan ciertas condiciones. Si otro hilo
está dentro de BLAS (cualquier ``@`` de numpy), el ``fork`` y BLAS se esperan el uno al otro
para siempre. Con ``close_fds=False`` y sin ``cwd``, Python usa ``posix_spawn``, que no ejecuta
los avisos de ``fork``. Los descriptores de Python no se heredan, así que no se escapa ninguno.
"""
import os
import subprocess
import sys

_HIDDEN = {"creationflags": 0x08000000} if os.name == "nt" else {}      # sin consola


def spawn(args, **kwargs):
    """``Popen`` con ``posix_spawn``. ``args[0]`` tiene que ser una ruta completa."""
    if "cwd" in kwargs or not os.path.dirname(args[0]):
        raise ValueError("spawn needs a full path and no cwd")
    return subprocess.Popen(args, close_fds=False, stdin=subprocess.DEVNULL, **_HIDDEN, **kwargs)


def sysctl(name):
    """Un valor de ``sysctl`` de macOS, o ``None``."""
    if sys.platform != "darwin":
        return None
    try:
        process = spawn(["/usr/sbin/sysctl", "-n", name], stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL)
        out, _ = process.communicate(timeout=5)
        return out.decode().strip() or None
    except (OSError, subprocess.SubprocessError):
        return None
