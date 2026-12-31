#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import json
import time
import subprocess
from rich.table import Table
from rich.panel import Panel

from .config import Config
from .services import PlatformInfo, ProcessRunner, DependencyManager
from .utils import Utils
from .ui import UI, MainMenuException, BackException

# Módulos
from .modules.conversion import ConversionModule
from .modules.storage import StorageModule
from .modules.advanced import AdvancedModule
from .modules.internet import InternetModule
from .modules.notification import NotificationModule

class Converter:
    """Clase base orquestadora."""
    def __init__(self):
        self.config = Config()
        self.platform = PlatformInfo()
        self.process_runner = ProcessRunner()
        self.dependencies = DependencyManager(self.platform, self.process_runner)
        self.ui = UI(self.config)
        self.utils = Utils(self)
        
        # Pantalla de carga inicial
        self.ui.splash_screen()
        
        self.conversion = ConversionModule(
            ui=self.ui,
            utils=self.utils,
            config=self.config
        )
        self.storage = StorageModule(
            ui=self.ui,
            config=self.config,
            utils=self.utils
        )
        self.advanced = AdvancedModule(
            ui=self.ui,
            utils=self.utils,
            process_runner=self.process_runner
        )
        self.internet = InternetModule(
            ui=self.ui,
            config=self.config,
            utils=self.utils,
            conversion=self.conversion,
            process_runner=self.process_runner
        )
        self.notification = NotificationModule(ui=self.ui, config=self.config)
        
        # Verificar dependencias al iniciar
        self.check_dependencies()

    def check_dependencies(self):
        deps = ["ffmpeg", "mogrify", "curl", "yt-dlp", "ffprobe", "python:rich"]
        missing = self.dependencies.missing(deps)

        if not missing:
            return

        self.ui.logo()
        self.ui.console.print(Panel(
            f"[bold red]Faltan dependencias:[/] {', '.join(missing)}\n\n"
            "Converter puede intentar instalarlas usando el gestor de paquetes "
            "detectado en este sistema.",
            title="DEPENDENCIAS DEL SISTEMA",
            border_style="yellow"
        ))

        if self.ui.prompt(
            "¿Deseas intentar la instalación ahora? (s/n)",
            default="n"
        ).lower() != "s":
            self.ui.console.print(
                "[yellow]Instalación omitida. Puedes instalar las dependencias "
                "manualmente y volver a iniciar Converter.[/]"
            )
            time.sleep(3)
            return

        if self.dependencies.install_missing(missing):
            still_missing = self.dependencies.missing(deps)
            if not still_missing:
                self.ui.console.print(
                    "[bold green]✓ Todas las dependencias están instaladas.[/]"
                )
                self.utils.notify(
                    "Todas las dependencias están listas.", "SUCCESS"
                )
            else:
                self.ui.console.print(Panel(
                    f"[bold red]No se pudieron instalar:[/] {', '.join(still_missing)}\n"
                    "Instálalas manualmente para usar todas las funciones.",
                    title="INSTALACIÓN INCOMPLETA",
                    border_style="red"
                ))
                self.utils.notify(
                    f"Fallo en instalación de dependencias: {', '.join(still_missing)}",
                    "ERROR"
                )
                time.sleep(4)
        else:
            self.ui.console.print(
                "[bold red]Una o más instalaciones fallaron. "
                "Revisa converter.log y las dependencias pendientes.[/]"
            )
            time.sleep(4)

    def main_menu(self):
        while True:
            try:
                self.ui.logo()
                
                table = Table(show_header=False, border_style="dim", box=None)
                table.add_row("[bold green]1.[/] Audio", "[bold green]2.[/] Imagen", "[bold green]3.[/] Video")
                table.add_row("[bold green]4.[/] Extraer", "[bold green]5.[/] Almacén", "[bold green]6.[/] Avanzado")
                table.add_row("[bold green]7.[/] Internet", "[bold green]8.[/] Historial", "[bold green]9.[/] Notif.")
                table.add_row("[bold cyan]A.[/] Acerca de", "[bold yellow]00.[/] Update", "")
                table.add_row("[bold red]0.[/] Salir", "", "")

                self.ui.console.print(Panel(table, title="[bold yellow]MENÚ PRINCIPAL[/]", border_style="cyan"))
                
                opt = self.ui.prompt("Selecciona una opción").lower()
                
                if opt == '1': self.conversion.start("- Audio -", ("mp3", "wav", "ogg", "flac", "m4a", "aac", "opus", "wma", "aiff"))
                elif opt == '2': self.conversion.start("- Imagen -", ("jpg", "png", "webp"))
                elif opt == '3': self.conversion.start("- Video -", ("mp4", "mkv", "avi", "mov", "m4v", "mpg", "ts"))
                elif opt == '4': self.conversion.start("- Extraer Audio -", ("mp3", "wav", "ogg", "flac", "m4a", "aac", "opus", "wma", "aiff"))
                elif opt == '5': self.storage.menu()
                elif opt == '6': self.advanced.menu()
                elif opt == '7': self.internet.download()
                elif opt == '8': self.show_history()
                elif opt == '9': self.notification.menu()
                elif opt == 'a': self.about()
                elif opt == '00': self.update()
                elif opt == '0': self.exit_app()
                
            except MainMenuException: continue
            except BackException: continue

    def about(self):
        self.ui.logo()
        self.ui.console.print(Panel(
            "[bold green]CONVERTER[/]\n"
            "[bold white]Versión:[/] 1.1.0 (Modular)\n"
            "[bold white]Autor:[/] </[M]iLu{×}_> | DNP\n"
            "[bold white]Licencia:[/] GNU General Public License v3.0 o posterior (GPL-3.0-or-later)\n\n"
            "Herramienta integral de conversión y gestión multimedia para Termux.",
            title="Acerca de", border_style="green"
        ))
        input("\nPresiona ENTER para continuar...")

    def update(self):
        """Informa que las actualizaciones automáticas están deshabilitadas por seguridad."""
        self.ui.logo()
        self.ui.console.print(Panel(
            "[bold yellow]Actualizador automático temporalmente deshabilitado.[/]\n\n"
            "El mecanismo anterior descargaba un paquete desde un repositorio distinto "
            "y lo instalaba sin verificar su integridad o procedencia.\n\n"
            "Para proteger tu instalación, Converter no descargará ni instalará "
            "paquetes hasta contar con un sistema de publicación y verificación seguro.",
            title="ACTUALIZACIÓN NO DISPONIBLE",
            border_style="yellow"
        ))
        self.ui.console.print(
            "\n[dim]Actualiza manualmente desde el repositorio y la rama "
            "que utilizaste para instalar Converter.[/]"
        )
        input("\nPresiona ENTER para continuar...")

    def _show_changelog(self, version):
        """Muestra el archivo de cambios tras actualizar."""
        self.ui.logo()
        self.ui.console.print(f"[bold cyan]--- Novedades en v{version} ---[/]\n")
        if os.path.exists(self.config.CHANGELOG_FILE):
            with open(self.config.CHANGELOG_FILE, 'r') as f:
                self.ui.console.print(f.read())
        else:
            self.ui.console.print("[dim]No hay información detallada de cambios.[/]")
        input("\nPresiona ENTER para continuar...")

    def exit_app(self):
        self.ui.logo()
        self.ui.console.print(f"[bold green]¡Hasta luego![/]")
        sys.exit(0)

    def show_history(self):
        self.ui.logo()
        if os.path.exists(self.config.HISTORY_FILE):
            table = Table(title="Historial", border_style="green")
            table.add_column("Fecha"); table.add_column("Formato"); table.add_column("Archivos")
            try:
                with open(self.config.HISTORY_FILE, 'r') as f:
                    history = json.load(f)
                if history:
                    for entry in history:
                        table.add_row(
                            str(entry.get('date', '-')),
                            str(entry.get('format', '')).upper(),
                            str(len(entry.get('files', [])))
                        )
                    self.ui.console.print(table)
                else:
                    self.ui.console.print("[bold yellow]El historial está vacío.[/]")
            except Exception:
                self.ui.console.print("[bold red]No se pudo leer el archivo de historial.[/]")
        else:
            self.ui.console.print("[bold yellow]No hay historial registrado aún.[/]")
        input("\nPresiona ENTER...")
