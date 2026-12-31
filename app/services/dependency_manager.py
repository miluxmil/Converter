#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Detección e instalación explícita de dependencias del sistema."""
import importlib.util
import shutil
import subprocess


class DependencyManager:
    """Gestiona dependencias sin que los módulos conozcan el gestor del sistema."""

    PACKAGE_MAP = {
        "mogrify": "imagemagick",
        "ffprobe": "ffmpeg",
        "python:rich": None,
    }

    def __init__(self, platform_info, process_runner):
        self.platform = platform_info
        self.runner = process_runner

    def is_installed(self, dependency):
        if dependency.startswith("python:"):
            return importlib.util.find_spec(dependency.split(":", 1)[1]) is not None
        return self.runner.is_available(dependency)

    def missing(self, dependencies):
        return [item for item in dependencies if not self.is_installed(item)]

    def _install_command(self, package):
        manager = self.platform.package_manager
        if not manager:
            return None
        package_name = self.PACKAGE_MAP.get(package, package)
        if manager == "pkg":
            return ["pkg", "install", "-y", package_name]
        if manager == "apt-get":
            command = ["apt-get", "install", "-y", package_name]
            return ["sudo", *command] if shutil.which("sudo") else command
        if manager == "dnf":
            return ["dnf", "install", "-y", package_name]
        if manager == "pacman":
            return ["pacman", "-S", "--noconfirm", package_name]
        return None

    def install_missing(self, dependencies):
        results = []
        for dependency in dependencies:
            if dependency.startswith("python:"):
                module = dependency.split(":", 1)[1]
                command = [self.platform.python, "-m", "pip", "install", module]
            else:
                command = self._install_command(dependency)
            if not command:
                results.append(False)
                continue
            try:
                result = self.runner.run(command, check=False)
                results.append(result.returncode == 0)
            except (OSError, subprocess.SubprocessError):
                results.append(False)
        return all(results)
