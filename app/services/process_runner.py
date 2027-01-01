#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Punto único para ejecutar procesos externos."""
import logging
import subprocess


class ProcessRunner:
    """Ejecuta comandos como listas de argumentos y registra sus resultados."""

    def __init__(self, logger=None):
        self.logger = logger or logging.getLogger("Converter")

    def run(self, command, *, check=False, capture_output=False, text=True, **kwargs):
        if isinstance(command, (str, bytes)):
            raise TypeError("command debe ser una secuencia de argumentos, no una cadena")
        args = [str(part) for part in command]
        if not args:
            raise ValueError("No se puede ejecutar un comando vacío")
        self.logger.info("CMD: %s", " ".join(args))
        try:
            result = subprocess.run(
                args,
                check=check,
                capture_output=capture_output,
                text=text if capture_output else False,
                **kwargs,
            )
            if result.returncode:
                self.logger.error("Proceso terminó con código %s: %s", result.returncode, args[0])
            return result
        except (OSError, subprocess.SubprocessError):
            self.logger.exception("No se pudo completar el proceso: %s", args[0])
            raise

    def is_available(self, executable):
        import shutil
        return shutil.which(executable) is not None
