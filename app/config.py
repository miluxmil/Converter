#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import json
import tempfile


class Config:
    """Centraliza todas las rutas y configuraciones del proyecto."""

    def __init__(self):
        self.BASE_DIR = os.path.expanduser("~/.milux")
        self.LOG_DIR = os.path.join(self.BASE_DIR, "logs")
        self.PROJECTS_DIR = os.path.expanduser("~/ConverterProjects")
        self.HISTORY_FILE = os.path.join(self.BASE_DIR, "history.json")
        self.CONFIG_FILE = os.path.join(self.BASE_DIR, "settings.json")
        self.NOTIF_LOG = os.path.join(self.BASE_DIR, "notifications.log")
        self.CAV_FILE = os.path.join(self.BASE_DIR, "cav.mlx")
        self.CCV_FILE = os.path.join(self.BASE_DIR, "ccv.mlx")
        self.CHANGELOG_FILE = os.path.join(self.BASE_DIR, "changelog.txt")

        self._ensure_dirs()
        self.data = self._load()

    def _ensure_dirs(self):
        for directory in (self.BASE_DIR, self.LOG_DIR, self.PROJECTS_DIR):
            os.makedirs(directory, exist_ok=True)

    def _load(self):
        defaults = {
            "theme": "default",
            "last_path": os.path.expanduser("~"),
        }
        if not os.path.exists(self.CONFIG_FILE):
            return defaults

        try:
            with open(self.CONFIG_FILE, "r", encoding="utf-8") as config_file:
                data = json.load(config_file)
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(
                f"No se pudo cargar la configuración '{self.CONFIG_FILE}': {exc}. "
                "El archivo se conserva para evitar perder tus ajustes."
            ) from exc

        if not isinstance(data, dict):
            raise RuntimeError(
                f"La configuración '{self.CONFIG_FILE}' no contiene un objeto JSON válido. "
                "El archivo se conserva sin modificaciones."
            )
        return data

    def save(self):
        """Guarda la configuración de forma atómica para evitar JSON incompleto."""
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.BASE_DIR,
                prefix=".settings.",
                suffix=".tmp",
                delete=False,
            ) as temp_file:
                temp_path = temp_file.name
                json.dump(self.data, temp_file, indent=4, ensure_ascii=False)
                temp_file.write("\n")
                temp_file.flush()
                os.fsync(temp_file.fileno())

            os.replace(temp_path, self.CONFIG_FILE)
            temp_path = None
        finally:
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value
        self.save()
