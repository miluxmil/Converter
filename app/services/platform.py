#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Detección del entorno de ejecución sin acoplar la lógica a una plataforma."""
import os
import platform
import shutil
import sys


class PlatformInfo:
    """Expone capacidades y datos básicos del sistema anfitrión."""

    def __init__(self):
        self.system = platform.system().lower()
        self.machine = platform.machine().lower()
        self.is_termux = bool(
            os.environ.get("TERMUX_VERSION")
            or os.environ.get("PREFIX", "").startswith("/data/data/com.termux/")
        )
        self.is_linux = self.system == "linux"
        self.is_android = self.is_termux or "android" in platform.platform().lower()
        self.python = sys.executable
        self.package_manager = self._detect_package_manager()

    def _detect_package_manager(self):
        if self.is_termux and shutil.which("pkg"):
            return "pkg"
        if shutil.which("apt-get"):
            return "apt-get"
        if shutil.which("dnf"):
            return "dnf"
        if shutil.which("pacman"):
            return "pacman"
        return None

    @property
    def name(self):
        if self.is_termux:
            return "termux"
        if self.is_linux:
            return "linux"
        return self.system or "unknown"

    def summary(self):
        return {
            "name": self.name,
            "system": self.system,
            "machine": self.machine,
            "python": self.python,
            "package_manager": self.package_manager,
        }
