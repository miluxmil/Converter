#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import shutil
import time
import json
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskProgressColumn, TimeRemainingColumn
from ..ui import BackException, MainMenuException

class ConversionModule:
    """Módulo de conversión con soporte para segundo plano y UI Rich."""
    def __init__(self, ui, utils, config):
        self.ui = ui
        self.utils = utils
        self.config = config
        self.RUTA = ""
        self.FILES = []
        self.EXIT = ""
        self.MODE = ""
        self.PROFILE_SELECTED = False
        self.RESULTS = []

    def start(self, mode, formats):
        self.MODE = mode
        self.FORMATS = tuple(
            str(fmt).strip().lower().lstrip(".")
            for fmt in formats
            if str(fmt).strip()
        )
        if not self.FORMATS:
            self.ui.console.print("[bold red]No hay formatos de salida configurados.[/]")
            return
        self.FR1 = self.FORMATS[0]
        self.FR2 = self.FORMATS[1] if len(self.FORMATS) > 1 else self.FR1
        self.FR3 = self.FORMATS[2] if len(self.FORMATS) > 2 else self.FR2
        self.PROFILE_SELECTED = False
        while True:
            try:
                self.ui.logo()
                self.ui.console.print(f"[bold green]Origen de archivos ({self.MODE})[/]")
                self.ui.console.print(f"[bold cyan]EXPLORADOR (e) | MANUAL (m) | YOUTUBE (mi) | VOLVER (b)[/]")
                
                ans = self.ui.prompt(global_shortcuts=False).lower()
                if ans == 'e': ruta = self.ui.file_explorer()
                elif ans == 'm': ruta = self.ui.prompt("Ruta >> ")
                elif ans == 'mi': ruta = os.path.join(os.path.expanduser('/sdcard/'), 'youtube')
                elif ans == 'b': return
                else: continue
                
                if ruta and os.path.exists(ruta):
                    self.RUTA = ruta
                    self.continue_conversion()
                    return
                else:
                    self.ui.console.print(f"[bold red][!][/] La ruta no existe o es inválida: {ruta}")
                    time.sleep(2)
            except BackException: return

    def show_toolbar(self):
        table = Table(show_header=False, border_style="dim", box=None)
        table.add_row("[bold green]REFRESH (r)[/]", "[bold green]DELETE (d)[/]", "[bold green]NEW PATH (p)[/]", "[bold green]NEW CONV (n)[/]")
        table.add_row("[bold green]SEARCH (s)[/]", "[bold green]COPY (c)[/]", "[bold green]MOVE (m)[/]", "[bold green]BACK (b)[/]")
        self.ui.console.print(Panel(table, title="[bold yellow]COMANDOS[/]", border_style="blue", expand=False))

    def continue_conversion(self):
        # El explorador puede devolver un archivo individual o una carpeta.
        # En caso de archivo, convertirlo en una selección inicial y trabajar
        # desde su carpeta contenedora.
        if os.path.isfile(self.RUTA):
            selected_file = os.path.basename(self.RUTA)
            self.RUTA = os.path.dirname(os.path.abspath(self.RUTA))
            self.FILES = [selected_file]
            self.check_files()
            return

        if not os.path.isdir(self.RUTA):
            self.ui.console.print(
                f"[bold red]La ruta seleccionada no es una carpeta válida: {self.RUTA}[/]"
            )
            time.sleep(2)
            return

        while True:
            try:
                self.ui.logo()
                self.ui.console.print(f"[bold cyan]Ubicación:[/][bold white] {self.RUTA}[/]")
                files = [f for f in os.listdir(self.RUTA) if os.path.isfile(os.path.join(self.RUTA, f))]
                
                file_table = Table(title="Archivos Disponibles", border_style="green", box=None)
                file_table.add_column("N°", style="bold red")
                file_table.add_column("Nombre", style="bold green")
                for i, f in enumerate(files, 1): file_table.add_row(str(i), f)
                self.ui.console.print(file_table)
                
                self.show_toolbar()
                
                sel = self.ui.prompt("Selección").lower()
                if sel == 'r': continue
                elif sel == 'p': return
                elif sel == 'n': raise MainMenuException()
                elif sel in ['d', 'c', 'm']: self.copy_move_del(sel); continue
                elif sel == 's': self.search_files(); continue
                elif sel == 'b': return
                
                indices = self.utils.parse_selection(sel, len(files))
                self.FILES = [files[i] for i in indices]
                if self.FILES: self.check_files()
            except BackException: return

    def check_files(self):
        while True:
            try:
                if not self.PROFILE_SELECTED:
                    self.ui.logo()
                    self.ui.console.print(
                        f"[bold yellow]Formatos disponibles:[/][bold cyan] {', '.join(self.FORMATS)}[/]"
                    )
                    exit_fmt = self.ui.prompt("Formato de salida", default=self.FR1).strip().lower().lstrip('.')
                    self.EXIT = exit_fmt if exit_fmt else self.FR1
                    allowed_formats = set(self.FORMATS)
                    if self.EXIT not in allowed_formats:
                        self.ui.console.print(
                            f"[bold red]Formato no válido para {self.MODE}.[/] "
                            f"Formatos permitidos: {', '.join(sorted(allowed_formats))}"
                        )
                        time.sleep(2)
                        continue
                
                self.ui.logo()
                self.ui.console.print(Panel("\n".join(self.FILES), title=f"Confirmar a {self.EXIT}", border_style="green"))
                
                print("\n[s] Iniciar ahora | [e] Editar | [b] Volver")
                ans = self.ui.prompt().lower()
                
                if ans == 'e':
                    new_files = []
                    for f in self.FILES:
                        edited = self.editor(os.path.join(self.RUTA, f))
                        new_files.append(os.path.basename(edited))
                    self.FILES = new_files
                    continue
                
                if ans == 's':
                    self.process_batch()
                    self.post_process()
                    return
                elif ans == 'b': return
            except BackException: return

    def _unique_output_path(self, path):
        """Devuelve una ruta libre; nunca reemplaza un archivo existente."""
        if not os.path.lexists(path):
            return path
        folder, filename = os.path.split(path)
        stem, extension = os.path.splitext(filename)
        candidate = os.path.join(folder, f"{stem}_converted{extension}")
        counter = 2
        while os.path.lexists(candidate):
            candidate = os.path.join(folder, f"{stem}_converted_{counter}{extension}")
            counter += 1
        return candidate

    def _unique_copy_path(self, path):
        """Devuelve un nombre libre identificado como copia, sin sobrescribir."""
        if not os.path.lexists(path):
            return path
        folder, filename = os.path.split(path)
        stem, extension = os.path.splitext(filename)
        candidate = os.path.join(folder, f"{stem}_copy{extension}")
        counter = 2
        while os.path.lexists(candidate):
            candidate = os.path.join(folder, f"{stem}_copy_{counter}{extension}")
            counter += 1
        return candidate

    def process_batch(self):
        self.ui.logo()
        self.RESULTS = []
        progress = Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]{task.fields[filename]}"),
            BarColumn(bar_width=20),
            TaskProgressColumn(),
            TimeRemainingColumn(),
            console=self.ui.console
        )
        progress.start()
        try:
            for filename in self.FILES:
                source = os.path.join(self.RUTA, filename)
                base_name = os.path.splitext(filename)[0]
                output = self._unique_output_path(
                    os.path.join(self.RUTA, f"{base_name}.{self.EXIT}")
                )
                duration = self.utils.get_duration(source)
                command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-n", "-i", source]
                if self.MODE == "- Video -":
                    # Elegir códecs compatibles con el contenedor de salida.
                    video_profiles = {
                        "mp4": ["-c:v", "libx264", "-preset", "medium", "-crf", "23", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"],
                        "m4v": ["-c:v", "libx264", "-preset", "medium", "-crf", "23", "-c:a", "aac", "-b:a", "192k"],
                        "mov": ["-c:v", "libx264", "-preset", "medium", "-crf", "23", "-c:a", "aac", "-b:a", "192k"],
                        "mkv": ["-c:v", "libx264", "-preset", "medium", "-crf", "23", "-c:a", "aac", "-b:a", "192k"],
                        "avi": ["-c:v", "mpeg4", "-q:v", "4", "-c:a", "libmp3lame", "-q:a", "2"],
                        "mpg": ["-c:v", "mpeg2video", "-q:v", "3", "-c:a", "mp2", "-b:a", "192k"],
                        "ts": ["-c:v", "mpeg2video", "-q:v", "3", "-c:a", "mp2", "-b:a", "192k"],
                    }
                    profile = video_profiles.get(self.EXIT)
                    if not profile:
                        self.utils.log(f"Formato de vídeo sin perfil de codificación: {self.EXIT}", "error")
                        self.RESULTS.append({"input": source, "output": output, "success": False})
                        self.utils.notify(f"Formato de vídeo no compatible: {self.EXIT}", "ERROR")
                        continue
                    command += profile
                elif self.MODE in ("- Audio -", "- Extraer Audio -"):
                    # Perfiles explícitos para evitar que FFmpeg elija un códec
                    # incompatible con el contenedor de salida.
                    audio_profiles = {
                        "mp3": ["-c:a", "libmp3lame", "-q:a", "2"],
                        "wav": ["-c:a", "pcm_s16le"],
                        "ogg": ["-c:a", "libvorbis", "-q:a", "5"],
                        "flac": ["-c:a", "flac"],
                        "m4a": ["-c:a", "aac", "-b:a", "192k"],
                        "aac": ["-c:a", "aac", "-b:a", "192k"],
                        "opus": ["-c:a", "libopus", "-b:a", "128k"],
                        "wma": ["-c:a", "wmav2", "-b:a", "192k"],
                        "aiff": ["-c:a", "pcm_s16be"],
                    }
                    profile = audio_profiles.get(self.EXIT)
                    if not profile:
                        self.utils.log(f"Formato de audio sin perfil de codificación: {self.EXIT}", "error")
                        self.RESULTS.append({"input": source, "output": output, "success": False})
                        self.utils.notify(f"Formato de audio no compatible: {self.EXIT}", "ERROR")
                        continue
                    if self.MODE == "- Extraer Audio -":
                        command.append("-vn")
                    command += profile
                command.append(output)

                success = self.utils.execute_with_progress(
                    command, duration, prefix=filename, progress_obj=progress
                )
                exists = os.path.isfile(output) and os.path.getsize(output) > 0
                success = bool(success and exists)
                if not success and os.path.isfile(output) and os.path.getsize(output) == 0:
                    try:
                        os.remove(output)
                        self.utils.log(f"Salida vacía eliminada tras fallo: {output}", "warning")
                    except OSError as exc:
                        self.utils.log(f"No se pudo eliminar la salida vacía {output}: {exc}", "error")
                self.RESULTS.append({
                    "input": source, "output": output, "success": success
                })
                if success:
                    self.utils.notify(
                        f"Conversión exitosa: {filename} -> {os.path.basename(output)}", "SUCCESS"
                    )
                else:
                    self.utils.notify(f"Falló la conversión: {filename}", "ERROR")
                    self.utils.log(f"Conversión fallida o salida vacía: {source}", "error")
        finally:
            progress.stop()

        successful = [item for item in self.RESULTS if item["success"]]
        failed = [item for item in self.RESULTS if not item["success"]]
        self.ui.logo()
        if successful:
            self.ui.console.print(f"[bold green]Conversiones completadas: {len(successful)}[/]")
            for item in successful:
                self.ui.console.print(f" [green]•[/] {os.path.basename(item['output'])}")
            self.add_to_history([os.path.basename(item["input"]) for item in successful], self.EXIT)
        if failed:
            self.ui.console.print(f"[bold red]Conversiones fallidas: {len(failed)}[/]")
            for item in failed:
                self.ui.console.print(f" [red]•[/] {os.path.basename(item['input'])}")
        self.ui.console.print(f"[bold white]En:[/] [bold cyan]{self.RUTA}[/]")
        input("\nPresiona ENTER para continuar...")

    def editor(self, file_path):
        while True:
            self.ui.logo()
            self.ui.console.print(f"[bold yellow]Editor:[/][bold white] {os.path.basename(file_path)}[/]")
            is_video = self.MODE == "- Video -"
            print(f"\n1. Renombrar\n2. Metadatos\n3. Recortar (Trim)")
            if is_video: print(f"4. Silenciar\n5. Escalar\n6. Rotar\n7. Fin")
            else: print(f"4. Normalizar\n5. Fade\n6. Fin")
            
            opt = self.ui.prompt("Opción")
            if opt == '1':
                new = self.ui.prompt("Nuevo nombre")
                if new:
                    new_p = os.path.join(
                        os.path.dirname(file_path),
                        new + os.path.splitext(file_path)[1]
                    )
                    if os.path.lexists(new_p):
                        self.ui.console.print(
                            "[bold red]Ya existe un archivo con ese nombre. "
                            "No se modificó ningún archivo.[/]"
                        )
                        time.sleep(2)
                        continue
                    try:
                        os.rename(file_path, new_p)
                        file_path = new_p
                    except OSError as exc:
                        self.ui.console.print(
                            f"[bold red]No se pudo renombrar el archivo: {exc}[/]"
                        )
                        time.sleep(2)
            elif opt == '2': self.edit_metadata(file_path)
            elif opt == '3': self.trim_file(file_path)
            if is_video:
                if opt == '4': self.mute_video(file_path)
                elif opt == '5': self.scale_video(file_path)
                elif opt == '6': self.rotate_video(file_path)
                elif opt == '7': return file_path
            else:
                if opt == '4': self.normalize_audio(file_path)
                elif opt == '5': self.apply_fade(file_path)
                elif opt == '6': return file_path

    def edit_metadata(self, f):
        t = self.ui.prompt("Título"); a = self.ui.prompt("Artista")
        tmp = f + ".meta" + os.path.splitext(f)[1]
        cmd = ["ffmpeg", "-i", f, "-metadata", f"title={t}", "-metadata", f"artist={a}", "-c", "copy", "-y", tmp]
        if self.utils.execute(cmd, capture=False)[0]: os.replace(tmp, f)

    def trim_file(self, f):
        start = self.ui.prompt("Inicio", default="00:00")
        end = self.ui.prompt("Fin")
        tmp = f + ".trim" + os.path.splitext(f)[1]
        cmd = ["ffmpeg", "-ss", start, "-i", f]
        if end: cmd += ["-to", end]
        cmd += ["-c", "copy", "-y", tmp]
        if self.utils.execute(cmd, capture=False)[0]: os.replace(tmp, f)

    def mute_video(self, f):
        tmp = f + ".mute" + os.path.splitext(f)[1]
        cmd = ["ffmpeg", "-i", f, "-an", "-vcodec", "copy", "-y", tmp]
        if self.utils.execute(cmd, capture=False)[0]: os.replace(tmp, f)

    def scale_video(self, f):
        res = self.ui.prompt("Resolución (ej: 1280:720)")
        tmp = f + ".scale" + os.path.splitext(f)[1]
        cmd = ["ffmpeg", "-i", f, "-vf", f"scale={res}", "-c:a", "copy", "-y", tmp]
        if self.utils.execute(cmd, capture=False)[0]: os.replace(tmp, f)

    def rotate_video(self, f):
        tmp = f + ".rot" + os.path.splitext(f)[1]
        cmd = ["ffmpeg", "-i", f, "-vf", "transpose=1", "-y", tmp]
        if self.utils.execute(cmd, capture=False)[0]: os.replace(tmp, f)

    def normalize_audio(self, f):
        target = self.ui.prompt("Nivel dB", default="-14")
        tmp = f + ".norm" + os.path.splitext(f)[1]
        cmd = ["ffmpeg", "-i", f, "-filter:a", f"loudnorm=I={target}", "-y", tmp]
        if self.utils.execute(cmd, capture=False)[0]: os.replace(tmp, f)

    def apply_fade(self, f):
        fi = self.ui.prompt("Fade In", default="0"); fo = self.ui.prompt("Fade Out", default="0")
        tmp = f + ".fade" + os.path.splitext(f)[1]
        cmd = ["ffmpeg", "-i", f, "-af", f"afade=t=in:d={fi},afade=t=out:d={fo}", "-y", tmp]
        if self.utils.execute(cmd, capture=False)[0]: os.replace(tmp, f)

    def post_process(self):
        successful = [item for item in self.RESULTS if item["success"]]
        if not successful:
            self.ui.console.print("[bold yellow]No hay conversiones exitosas para procesar.[/]")
            self.continue_conversion()
            return

        self.ui.logo()
        self.ui.console.print("[bold green]¿Qué hacemos con los originales?[/]")
        print("1. Conservar\n2. Borrar originales convertidos\n3. Mover resultados a otra carpeta")
        opt = self.ui.prompt()
        if opt == '2':
            self.ui.console.print(Panel(
                "\n".join(os.path.basename(item["input"]) for item in successful),
                title="ORIGINALES QUE SE BORRARÁN", border_style="red"
            ))
            if self.ui.prompt("¿CONFIRMAS EL BORRADO? (s/n)").lower() == 's':
                for item in successful:
                    try:
                        if os.path.isfile(item["input"]):
                            os.remove(item["input"])
                    except OSError as exc:
                        self.utils.log(f"No se pudo borrar {item['input']}: {exc}", "error")
        elif opt == '3':
            dest = self.ui.prompt("Ruta destino (o 'e')")
            if dest == 'e':
                dest = self.ui.file_explorer()
            if dest and os.path.isdir(dest):
                for item in successful:
                    source = item["output"]
                    target = self._unique_output_path(os.path.join(dest, os.path.basename(source)))
                    try:
                        shutil.move(source, target)
                    except OSError as exc:
                        self.utils.log(f"No se pudo mover {source}: {exc}", "error")
            else:
                self.ui.console.print("[bold red]Destino inválido; se conservaron los resultados.[/]")
        self.continue_conversion()

    def search_files(self):
        term = self.ui.prompt("Buscar texto").lower()
        all_f = [f for f in os.listdir(self.RUTA) if os.path.isfile(os.path.join(self.RUTA, f))]
        matches = [f for f in all_f if term in f.lower()]
        if matches:
            self.ui.logo()
            table = Table(title=f"Resultados: {term}", border_style="yellow")
            table.add_column("N°", style="red"); table.add_column("Nombre")
            for i, f in enumerate(matches, 1): table.add_row(str(i), f)
            self.ui.console.print(table)
            sel = self.ui.prompt("Selecciona")
            indices = self.utils.parse_selection(sel, len(matches))
            self.FILES = [matches[i] for i in indices]
            if self.FILES: self.check_files()

    def copy_move_del(self, mode):
        self.ui.logo()
        all_f = [f for f in os.listdir(self.RUTA) if os.path.isfile(os.path.join(self.RUTA, f))]
        for i, f in enumerate(all_f, 1): self.ui.console.print(f"  [bold red][{i}][/] {f}")
        sel = self.ui.prompt(f"Selección para {mode}")
        selected = [all_f[i] for i in self.utils.parse_selection(sel, len(all_f))]
        if not selected: return
        if mode == 'd':
            self.ui.console.print(Panel("\n".join(selected), title="BORRAR", border_style="red"))
            if self.ui.prompt("¿BORRAR? (s/n)").lower() == 's':
                for f in selected: os.remove(os.path.join(self.RUTA, f))
        else:
            dest = self.ui.prompt("Destino")
            if os.path.isdir(dest):
                same_directory = (
                    os.path.realpath(dest) == os.path.realpath(self.RUTA)
                )
                if mode == 'm' and same_directory:
                    self.ui.console.print(
                        "[yellow]El destino es la misma carpeta de origen. "
                        "No se movieron archivos.[/]"
                    )
                    time.sleep(2)
                    return

                completed = 0
                failed = 0
                for f in selected:
                    src = os.path.join(self.RUTA, f)
                    target_path = os.path.join(dest, f)
                    target = (
                        self._unique_copy_path(target_path)
                        if mode == 'c'
                        else self._unique_output_path(target_path)
                    )
                    try:
                        if mode == 'c':
                            shutil.copy(src, target)
                        else:
                            shutil.move(src, target)
                        completed += 1
                    except OSError as exc:
                        failed += 1
                        self.utils.log(
                            f"No se pudo {'copiar' if mode == 'c' else 'mover'} "
                            f"{src} a {target}: {exc}",
                            "error"
                        )

                action = "copiados" if mode == 'c' else "movidos"
                self.ui.console.print(
                    f"[green]Archivos {action}: {completed}[/] | "
                    f"[red]Fallidos: {failed}[/]"
                )
                if completed:
                    self.ui.console.print(
                        "[dim]Los nombres duplicados se conservaron usando "
                        "un nombre alternativo.[/]"
                    )
                time.sleep(2)
            else:
                self.ui.console.print(
                    "[bold red]La carpeta de destino no existe o no es válida. "
                    "No se modificaron archivos.[/]"
                )
                time.sleep(2)

    def add_to_history(self, files, output_fmt):
        h = []
        if os.path.exists(self.config.HISTORY_FILE):
            try: h = json.load(open(self.config.HISTORY_FILE))
            except: pass
        entry = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "path": self.RUTA, "files": files, "format": output_fmt}
        h.insert(0, entry)
        json.dump(h[:20], open(self.config.HISTORY_FILE, 'w'), indent=4)
