import os
import shutil
import hashlib
import zipfile
import time
import sys
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from ..ui import BackException

class StorageModule:
    """Módulo de gestión de almacenamiento avanzado con UI Rich."""
    def __init__(self, ui, config, utils):
        self.ui = ui
        self.config = config
        self.utils = utils

    def menu(self):
        while True:
            try:
                self.ui.logo()
                
                # Mostrar uso de disco real
                try:
                    total, used, free = shutil.disk_usage(os.path.expanduser('~'))
                    used_gb = used / (1024**3)
                    total_gb = total / (1024**3)
                    free_gb = free / (1024**3)
                    used_percent = (used / total) * 100
                    
                    # Barra de progreso visual
                    bar_len = 20
                    filled = int(bar_len * used / total)
                    bar = "█" * filled + "░" * (bar_len - filled)
                    
                    self.ui.console.print(Panel(
                        f"[bold white]Uso:[/] [bold yellow]{used_gb:.1f}G[/] / [bold cyan]{total_gb:.1f}G[/] ({used_percent:.0f}%)\n"
                        f"[bold green]{bar}[/] [bold white]{free_gb:.1f}G Libres[/]",
                        title="[bold yellow]ESTADO DISCO[/]", border_style="blue"
                    ))
                except: pass

                table = Table(show_header=False, border_style="dim", box=None)
                table.add_row("[bold cyan]1.[/] Analizar Espacio", "[bold cyan]2.[/] Archivos Grandes")
                table.add_row("[bold cyan]3.[/] Limpiar Temporales", "[bold cyan]4.[/] Organizar Carpeta")
                table.add_row("[bold cyan]5.[/] Buscar Duplicados", "[bold cyan]6.[/] Comprimir ZIP")
                table.add_row("[bold cyan]7.[/] Limpiar Cachés", "[bold cyan]8.[/] Carpetas Vacías")
                table.add_row("[bold cyan]9.[/] CorpseFinder (Basura)", "[bold red]b.[/] Volver")
                
                self.ui.console.print(Panel(table, title="[bold yellow]GESTOR ALMACENAMIENTO[/]", border_style="green"))

                ans = self.ui.prompt().lower()
                if ans == '1': self.analyze_space()
                elif ans == '2': self.find_large()
                elif ans == '3': self.clean_temp()
                elif ans == '4': self.organize()
                elif ans == '5': self.find_duplicates()
                elif ans == '6': self.compress()
                elif ans == '7': self.clear_cache()
                elif ans == '8': self.remove_empty()
                elif ans == '9': self.clean_junk()
                elif ans == 'b': return
            except BackException: return

    def analyze_space(self):
        path = self.ui.file_explorer()
        if not path: return
        if os.path.isfile(path): path = os.path.dirname(path)
        
        self.ui.logo()
        self.ui.console.print(f"[bold yellow]Analizando:[/] {path}...")
        
        folders = {}
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=self.ui.console) as pr:
            task = pr.add_task("Calculando tamaños...", total=None)
            try:
                for entry in os.scandir(path):
                    if entry.is_dir(follow_symlinks=False):
                        size = 0
                        try:
                            for dp, dn, filenames in os.walk(entry.path):
                                for f in filenames:
                                    fp = os.path.join(dp, f)
                                    if not os.path.islink(fp): size += os.path.getsize(fp)
                            folders[entry.name] = size
                        except: continue
            except Exception as e:
                self.ui.console.print(f"[bold red]Error:[/] {e}")

        table = Table(title=f"Espacio en {os.path.basename(path)}", border_style="cyan")
        table.add_column("Carpeta", style="bold green")
        table.add_column("Tamaño", justify="right", style="bold yellow")
        
        for name, size in sorted(folders.items(), key=lambda x: x[1], reverse=True):
            table.add_row(name, f"{size/(1024*1024):.2f} MB")
            
        self.ui.console.print(table)
        input("\nPresiona ENTER para continuar...")

    def find_large(self):
        path = self.ui.file_explorer()
        if not path: return
        if os.path.isfile(path): path = os.path.dirname(path)
        limit_mb = self.ui.prompt("Mínimo (MB) [50]", default="50")
        try: limit = max(0, int(limit_mb)) * 1024 * 1024
        except: limit = 50 * 1024 * 1024
        large = []
        self.ui.console.print(f"[bold yellow]Buscando archivos > {limit_mb}MB...[/]")
        for dp, _, filenames in os.walk(path, followlinks=False):
            for filename in filenames:
                fp = os.path.join(dp, filename)
                try:
                    if not os.path.islink(fp) and os.path.isfile(fp) and os.path.getsize(fp) > limit:
                        large.append((fp, os.path.getsize(fp)))
                except OSError: continue
        if not large:
            self.ui.console.print("[bold green]No se encontraron archivos grandes.[/]")
            time.sleep(2); return
        large.sort(key=lambda x: x[1], reverse=True)
        visible = large[:20]
        table = Table(title=f"Archivos Grandes (mostrando {len(visible)} de {len(large)})", border_style="red")
        table.add_column("N°", style="dim"); table.add_column("Ruta"); table.add_column("Tamaño", style="bold yellow")
        for i, (fp, size) in enumerate(visible, 1): table.add_row(str(i), fp, f"{size/(1024*1024):.2f} MB")
        self.ui.console.print(table)
        opt = self.ui.prompt("¿Borrar alguno? (N° de la lista o 'n')").lower()
        if opt == 'n' or not opt: return
        indices = self.utils.parse_selection(opt, len(visible))
        selected = [visible[idx][0] for idx in indices]
        if not selected:
            self.ui.console.print("[yellow]No se seleccionaron elementos visibles válidos.[/]"); return
        self.ui.console.print(Panel("\n".join(selected), title="Archivos que se eliminarán", border_style="red"))
        if self.ui.prompt("Confirmar eliminación (s/n)", default="n").lower() != 's':
            self.ui.console.print("[yellow]Eliminación cancelada.[/]"); return
        deleted = 0
        for fp in selected:
            try:
                if os.path.isfile(fp) and not os.path.islink(fp):
                    os.remove(fp); deleted += 1
            except OSError as e: self.ui.console.print(f"[red]No se pudo eliminar {fp}: {e}[/]")
        self.ui.console.print(f"[green]Archivos eliminados: {deleted}[/]")
        time.sleep(2)

    def clean_temp(self):
        self.ui.logo()
        # Limpiar exclusivamente el espacio temporal administrado por Converter.
        temp_dir = os.path.join(self.config.BASE_DIR, "tmp")
        if not os.path.isdir(temp_dir):
            self.ui.console.print("[yellow]Converter no tiene un directorio temporal propio que limpiar.[/]")
            input("\nENTER..."); return
        if self.ui.prompt(f"¿Limpiar únicamente {temp_dir}? (s/n)", default="n").lower() != 's':
            self.ui.console.print("[yellow]Limpieza cancelada.[/]"); input("\nENTER..."); return
        freed = removed = errors = 0
        for name in os.listdir(temp_dir):
            item = os.path.join(temp_dir, name)
            try:
                if os.path.islink(item): continue
                if os.path.isfile(item):
                    freed += os.path.getsize(item); os.remove(item); removed += 1
                elif os.path.isdir(item):
                    for dp, dirs, files in os.walk(item, followlinks=False):
                        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(dp, d))]
                        for filename in files:
                            fp = os.path.join(dp, filename)
                            if not os.path.islink(fp) and os.path.isfile(fp):
                                try: freed += os.path.getsize(fp)
                                except OSError: pass
                    shutil.rmtree(item); removed += 1
            except OSError as e:
                errors += 1; self.ui.console.print(f"[red]No se pudo limpiar {item}: {e}[/]")
        self.ui.console.print(Panel(
            f"[bold green]Limpieza del espacio temporal de Converter terminada.[/]\n"
            f"Elementos eliminados: {removed}\nEspacio liberado: {freed/(1024*1024):.2f} MB\nErrores: {errors}",
            border_style="green"))
        self.utils.notify(f"Limpieza de temporales propios: {freed/(1024*1024):.2f} MB liberados", "INFO")
        input("\nENTER...")

    def organize(self):
        path = self.ui.file_explorer()
        if not path: return
        if os.path.isfile(path): path = os.path.dirname(path)
        if self.ui.prompt(f"¿Organizar archivos en {os.path.basename(path)}? (s/n)", default="n").lower() != 's': return
        types = {
            "Imagenes": ["jpg", "jpeg", "png", "gif", "webp", "bmp"],
            "Videos": ["mp4", "mkv", "avi", "mov", "wmv", "webm"],
            "Audio": ["mp3", "wav", "ogg", "m4a", "flac"],
            "Documentos": ["pdf", "doc", "docx", "txt", "epub"],
            "Comprimidos": ["zip", "rar", "7z", "tar", "gz"]
        }
        moved = skipped = errors = 0
        for filename in os.listdir(path):
            source = os.path.join(path, filename)
            if not os.path.isfile(source) or os.path.islink(source): continue
            ext = os.path.splitext(filename)[1].lower().lstrip(".")
            folder = next((name for name, exts in types.items() if ext in exts), None)
            if not folder: continue
            dest_dir = os.path.join(path, folder)
            dest = os.path.join(dest_dir, filename)
            try:
                os.makedirs(dest_dir, exist_ok=True)
                if os.path.exists(dest) or os.path.islink(dest):
                    skipped += 1; continue
                shutil.move(source, dest); moved += 1
            except OSError as e:
                errors += 1; self.ui.console.print(f"[red]No se pudo mover {filename}: {e}[/]")
        self.ui.console.print(f"[green]Organización terminada. Movidos: {moved}; conflictos omitidos: {skipped}; errores: {errors}.[/]")
        time.sleep(2)

    def find_duplicates(self):
        path = self.ui.file_explorer()
        if not path: return
        if os.path.isfile(path): path = os.path.dirname(path)
        
        self.ui.console.print("[bold yellow]Escaneando duplicados por contenido (MD5)...[/]")
        hashes = {}
        duplicates = []
        
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=self.ui.console) as pr:
            task = pr.add_task("Calculando hashes...", total=None)
            for dp, _, filenames in os.walk(path):
                for f in filenames:
                    fp = os.path.join(dp, f)
                    try:
                        # Solo archivos < 100MB para evitar lentitud extrema
                        if os.path.getsize(fp) < 100 * 1024 * 1024:
                            with open(fp, 'rb') as file:
                                h = hashlib.md5(file.read()).hexdigest()
                            if h in hashes:
                                duplicates.append((fp, hashes[h]))
                            else: hashes[h] = fp
                    except: continue
        
        if not duplicates:
            self.ui.console.print("[bold green]No se encontraron duplicados.[/]")
        else:
            table = Table(title="Archivos Duplicados", border_style="yellow")
            table.add_column("Archivo duplicado"); table.add_column("Original")
            for dup, orig in duplicates[:15]:
                table.add_row(os.path.basename(dup), os.path.basename(orig))
            self.ui.console.print(table)
        input("\nPresiona ENTER...")

    def compress(self):
        path = self.ui.file_explorer()
        if not path: return
        if os.path.isfile(path): path = os.path.dirname(path)
        files = [f for f in os.listdir(path) if os.path.isfile(os.path.join(path, f)) and not os.path.islink(os.path.join(path, f))]
        if not files: return
        self.ui.logo()
        for i, filename in enumerate(files, 1): self.ui.console.print(f" [bold cyan][{i}][/] {filename}")
        selection = self.ui.prompt("Números (ej: 1 3 5-8)")
        if not selection: return
        indices = self.utils.parse_selection(selection, len(files))
        if not indices:
            self.ui.console.print("[bold red]No se seleccionaron archivos válidos.[/]"); time.sleep(1.5); return
        name = self.ui.prompt("Nombre del ZIP (sin .zip)", default="comprimido").strip()
        if not name: self.ui.console.print("[yellow]Nombre inválido.[/]"); return
        if not name.lower().endswith(".zip"): name += ".zip"
        archive_path = os.path.join(path, name)
        if os.path.exists(archive_path) or os.path.islink(archive_path):
            self.ui.console.print(f"[red]Ya existe {archive_path}. No se sobrescribió.[/]"); time.sleep(2); return
        selected = [files[i] for i in indices]
        self.ui.console.print(Panel("\n".join(selected), title=f"Contenido de {name}", border_style="cyan"))
        if self.ui.prompt("¿Crear este ZIP? (s/n)", default="n").lower() != 's':
            self.ui.console.print("[yellow]Compresión cancelada.[/]"); return
        try:
            with zipfile.ZipFile(archive_path, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
                for filename in selected: archive.write(os.path.join(path, filename), arcname=filename)
        except FileExistsError:
            self.ui.console.print("[red]El ZIP ya existe; no se sobrescribió.[/]")
            return
        except (OSError, zipfile.BadZipFile) as e:
            self.ui.console.print(f"[red]No se pudo crear el ZIP: {e}[/]")
            try:
                if os.path.exists(archive_path): os.remove(archive_path)
            except OSError: pass
            return
        self.ui.console.print(f"[bold green]ZIP creado:[/] {archive_path}")
        time.sleep(2)

    def clear_cache(self):
        self.ui.logo()
        self.ui.console.print("[bold yellow]Revisando gestores de caché disponibles...[/]")

        results = []
        available = 0

        if self.utils.is_installed("python:pip"):
            available += 1
            success, output = self.utils.execute(
                [sys.executable, "-m", "pip", "cache", "purge"]
            )
            if success:
                results.append(("[green]Python/pip[/]", "Caché limpiada correctamente."))
            else:
                results.append(("[red]Python/pip[/]", f"Falló la limpieza: {output}"))
        else:
            results.append(("[yellow]Python/pip[/]", "No está disponible; se omitió."))

        if self.utils.is_installed("npm"):
            available += 1
            success, output = self.utils.execute(
                ["npm", "cache", "clean", "--force"]
            )
            if success:
                results.append(("[green]Node/npm[/]", "Caché limpiada correctamente."))
            else:
                results.append(("[red]Node/npm[/]", f"Falló la limpieza: {output}"))
        else:
            results.append(("[yellow]Node/npm[/]", "No está disponible; se omitió."))

        self.ui.console.print(Panel(
            "\\n".join(f"{name}: {message}" for name, message in results),
            title="Resultado de limpieza de cachés",
            border_style="cyan"
        ))

        if available == 0:
            self.ui.console.print(
                "[yellow]No se encontraron gestores de caché disponibles.[/]"
            )
        elif all("correctamente" in message for _, message in results if "disponible" not in message):
            self.ui.console.print("[bold green]Todas las cachés disponibles se limpiaron.[/]")
        elif any("correctamente" in message for _, message in results):
            self.ui.console.print("[bold yellow]Limpieza parcial: revisa los resultados.[/]")
        else:
            self.ui.console.print("[bold red]No se pudo limpiar ninguna caché disponible.[/]")

        time.sleep(3)

    def remove_empty(self):
        path = self.ui.file_explorer()
        if not path: return
        if os.path.isfile(path): path = os.path.dirname(path)
        empty = []
        for dp, dirs, files in os.walk(path, topdown=False, followlinks=False):
            if dp == path: continue
            try:
                if not dirs and not files and not os.listdir(dp): empty.append(dp)
            except OSError: continue
        if not empty:
            self.ui.console.print("[green]No se encontraron subcarpetas vacías.[/]"); time.sleep(2); return
        visible = empty[:50]
        table = Table(title=f"Carpetas vacías (mostrando {len(visible)} de {len(empty)})", border_style="yellow")
        table.add_column("N°", style="dim"); table.add_column("Ruta")
        for i, directory in enumerate(visible, 1): table.add_row(str(i), directory)
        self.ui.console.print(table)
        selection = self.ui.prompt("Selecciona carpetas para eliminar (n para cancelar)").lower()
        if selection == 'n' or not selection: return
        indices = self.utils.parse_selection(selection, len(visible))
        selected = [visible[i] for i in indices]
        if not selected:
            self.ui.console.print("[yellow]No se seleccionaron carpetas visibles válidas.[/]"); return
        self.ui.console.print(Panel("\n".join(selected), title="Carpetas que se eliminarán", border_style="red"))
        if self.ui.prompt("Confirmar eliminación (s/n)", default="n").lower() != 's':
            self.ui.console.print("[yellow]Eliminación cancelada.[/]"); return
        removed = 0
        for directory in sorted(selected, key=lambda p: p.count(os.sep), reverse=True):
            try:
                if os.path.isdir(directory) and not os.path.islink(directory) and not os.listdir(directory):
                    os.rmdir(directory); removed += 1
            except OSError as e: self.ui.console.print(f"[red]No se pudo eliminar {directory}: {e}[/]")
        self.ui.console.print(f"[green]Carpetas eliminadas: {removed}[/]")
        time.sleep(2)

    def clean_junk(self):
        self.ui.logo()
        self.ui.console.print(Panel(
            "[bold yellow]Análisis de archivos temporales y residuos[/]\n"
            "Se mostrarán los archivos encontrados antes de eliminar nada.\n"
            "No se ejecutará pkg autoremove ni se eliminarán paquetes.",
            border_style="yellow"))
        search_path = os.path.expanduser("~")
        patterns = (".tmp", ".bak", ".swp", ".log", "~")
        junk = []
        for dp, dirs, filenames in os.walk(search_path, topdown=True, followlinks=False):
            dirs[:] = [d for d in dirs if d != ".git" and not os.path.islink(os.path.join(dp, d))]
            for filename in filenames:
                fp = os.path.join(dp, filename)
                if os.path.islink(fp) or not os.path.isfile(fp): continue
                if filename.endswith(patterns): junk.append(fp)
        if not junk:
            self.ui.console.print("[green]No se encontraron archivos candidatos.[/]"); input("\nENTER..."); return
        junk.sort()
        visible = junk[:50]
        table = Table(title=f"Archivos candidatos (mostrando {len(visible)} de {len(junk)})", border_style="yellow")
        table.add_column("N°", style="dim"); table.add_column("Ruta")
        for i, filename in enumerate(visible, 1): table.add_row(str(i), filename)
        self.ui.console.print(table)
        selection = self.ui.prompt("Selecciona archivos para eliminar (n para cancelar)").lower()
        if selection == 'n' or not selection:
            self.ui.console.print("[yellow]Limpieza cancelada.[/]"); input("\nENTER..."); return
        indices = self.utils.parse_selection(selection, len(visible))
        selected = [visible[i] for i in indices]
        if not selected:
            self.ui.console.print("[yellow]No se seleccionaron archivos visibles válidos.[/]"); input("\nENTER..."); return
        self.ui.console.print(Panel("\n".join(selected), title="Archivos seleccionados para eliminar", border_style="red"))
        if self.ui.prompt("Confirmar eliminación de estos archivos (s/n)", default="n").lower() != 's':
            self.ui.console.print("[yellow]Limpieza cancelada.[/]"); input("\nENTER..."); return
        removed = errors = 0
        for filename in selected:
            try:
                if os.path.isfile(filename) and not os.path.islink(filename):
                    os.remove(filename); removed += 1
            except OSError as e:
                errors += 1; self.ui.console.print(f"[red]No se pudo eliminar {filename}: {e}[/]")
        self.ui.console.print(f"[green]Eliminados: {removed}; errores: {errors}.[/]")
        input("\nENTER...")

