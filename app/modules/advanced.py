import os
import time
import re
import json
import shutil
import shlex
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax
from ..ui import BackException

class AdvancedModule:
    """Módulo avanzado con herramientas de diagnóstico y benchmark."""
    def __init__(self, ui, utils, process_runner):
        self.ui = ui
        self.utils = utils
        self.process_runner = process_runner

    def menu(self):
        while True:
            try:
                self.ui.logo()
                
                table = Table(show_header=False, border_style="dim", box=None)
                table.add_row("[bold cyan]1.[/] Editor FFmpeg Pro", "[bold cyan]2.[/] Editor Magick Pro")
                table.add_row("[bold cyan]3.[/] Monitor de Recursos", "[bold cyan]4.[/] Consola Profesional")
                table.add_row("[bold cyan]5.[/] Integridad Multimedia", "[bold cyan]6.[/] Benchmark Rendimiento")
                table.add_row("[bold cyan]7.[/] Espectrograma Audio", "[bold cyan]8.[/] Informe Técnico")
                table.add_row("[bold red]b.[/] Volver", "")
                
                self.ui.console.print(Panel(table, title="[bold yellow]MODO AVANZADO[/]", border_style="purple"))

                ans = self.ui.prompt().lower()
                if ans == '1': self.ffmpeg_pro()
                elif ans == '2': self.magick_pro()
                elif ans == '3': self.monitor()
                elif ans == '4': self.console()
                elif ans == '5': self.verify_integrity()
                elif ans == '6': self.benchmark()
                elif ans == '7': self.spectrogram()
                elif ans == '8': self.technical_report()
                elif ans == 'b': return
            except BackException: return

    def ffmpeg_pro(self):
        self.ui.logo()
        self.ui.console.print("[bold yellow]Editor FFmpeg Personalizado[/]")
        self.ui.console.print("Ejemplo: [dim]ffmpeg -i input.mp4 -vf scale=720:-1 output.mp4[/]")
        
        cmd = self.ui.prompt("FFmpeg CMD")
        if cmd.startswith("ffmpeg"):
            try:
                self.ui.console.print(f"[bold green]Ejecutando...[/]")
                self.process_runner.run(shlex.split(cmd), check=False)
            except Exception as e:
                self.ui.console.print(f"[bold red]Error:[/] {e}")
        input("\nPresiona ENTER...")

    def magick_pro(self):
        self.ui.logo()
        self.ui.console.print("[bold yellow]Editor ImageMagick Personalizado[/]")
        self.ui.console.print("Ejemplo: [dim]convert in.png -resize 50% out.png[/]")
        
        cmd = self.ui.prompt("Magick CMD")
        if cmd.startswith("convert") or cmd.startswith("mogrify"):
            try:
                self.process_runner.run(shlex.split(cmd), check=False)
            except Exception as e:
                self.ui.console.print(f"[bold red]Error:[/] {e}")
        input("\nPresiona ENTER...")

    def monitor(self):
        self.ui.logo()
        self.ui.console.print("[bold yellow]Monitor de Sistema (top)[/]\n[dim]Presiona 'q' para salir del monitor[/]")
        time.sleep(1)
        self.process_runner.run(["top", "-n", "1"])
        input("\nPresiona ENTER...")

    def console(self):
        self.ui.logo()
        # Panel de advertencia serio y visual
        self.ui.console.print(Panel(
            "[bold red]¡ADVERTENCIA DE SEGURIDAD![/]\n\n"
            "Estás a punto de entrar a una shell del sistema desde Converter.\n"
            "Cualquier comando que ejecutes aquí afectará directamente a tu sistema.\n"
            "El uso irresponsable puede ocasionar [bold underline]cambios irreversibles[/].\n\n"
            "Escribe [bold yellow]'exit'[/] para volver a Converter de forma segura.",
            title="MODO PROFESIONAL",
            border_style="red",
            padding=(1, 2)
        ))
        
        # Pausa obligatoria para que el usuario lea
        input("\nPresiona ENTER para aceptar los riesgos y continuar...")
        
        # Configuración del entorno
        shell = os.environ.get("SHELL", "bash")
        env = os.environ.copy()
        
        try:
            if "fish" in shell:
                # Limpieza agresiva de cualquier rastro de temas anteriores
                prompt_cmds = (
                    "for f in (functions -n | grep prompt); functions -e $f; end; "
                    "function fish_prompt; set_color -o green; echo -n 'Console Converter >> '; set_color normal; end; "
                    "function fish_right_prompt; end; "
                    "function fish_mode_prompt; end; "
                    "function fish_title; end; "
                    "set -g fish_greeting ''"
                )
                self.process_runner.run([shell, "-C", prompt_cmds], env=env)
            else:
                # Para bash, zsh y otros compatibles con PS1
                env["PS1"] = "\033[1;32mConsole Converter >> \033[0m"
                self.process_runner.run([shell], env=env)
            
            # Al salir de la shell, mostramos este mensaje y esperamos ENTER
            print("\n" + "-"*40)
            self.ui.console.print("[bold green]Has salido de la Consola Profesional.[/]")
            input("Presiona ENTER para regresar al menú...")
            
        except Exception as e:
            self.ui.console.print(f"[bold red]Error al iniciar la consola:[/] {e}")
            input("\nPresiona ENTER para continuar...")

    def verify_integrity(self):
        path = self.ui.file_explorer()
        if not path or os.path.isdir(path): return
        
        self.ui.logo()
        self.ui.console.print(f"[bold yellow]Verificando integridad:[/] {os.path.basename(path)}")
        
        cmd = ["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"]
        try:
            res = self.process_runner.run(
                cmd, capture_output=True, text=True, check=False
            )
            diagnostics = (res.stderr or "").strip()

            if res.returncode == 0:
                self.ui.console.print(
                    "[bold green]✓ FFmpeg pudo decodificar el archivo sin errores fatales.[/]"
                )
                if diagnostics:
                    self.ui.console.print(Panel(
                        diagnostics,
                        title="Advertencias y diagnósticos",
                        border_style="yellow"
                    ))
            else:
                self.ui.console.print(
                    f"[bold red]✗ La verificación falló (código {res.returncode}).[/]"
                )
                if diagnostics:
                    self.ui.console.print(Panel(
                        diagnostics,
                        title="Errores Detectados",
                        border_style="red"
                    ))
        except Exception as e:
            self.ui.console.print(f"[bold red]Error:[/] {e}")
        input("\nENTER...")

    def benchmark(self):
        path = self.ui.file_explorer()
        if not path or os.path.isdir(path): return
        
        self.ui.logo()
        self.ui.console.print(f"[bold yellow]Iniciando benchmark de decodificación...[/]")
        
        cmd = ["ffmpeg", "-benchmark", "-i", path, "-f", "null", "-"]
        try:
            res = self.process_runner.run(
                cmd, capture_output=True, text=True, check=False
            )
            output = res.stderr or ""

            if res.returncode != 0:
                self.ui.console.print(
                    f"[bold red]✗ El benchmark falló (código {res.returncode}).[/]"
                )
                if output.strip():
                    self.ui.console.print(Panel(
                        output.strip(),
                        title="Errores Detectados",
                        border_style="red"
                    ))
            else:
                speed = re.search(r"speed=\s*([0-9.]+)", output)
                utime = re.search(r"bench:\s*utime=([0-9.]+)s", output)

                table = Table(title="Resultados Benchmark", border_style="green")
                table.add_column("Métrica"); table.add_column("Valor")
                table.add_row("Velocidad", f"{speed.group(1)}x" if speed else "N/A")
                table.add_row("Tiempo CPU (user)", f"{utime.group(1)}s" if utime else "N/A")

                self.ui.console.print(table)
        except Exception as e:
            self.ui.console.print(f"[bold red]Error:[/] {e}")
        input("\nENTER...")

    def spectrogram(self):
        path = self.ui.file_explorer()
        if not path or os.path.isdir(path): return
        
        out = os.path.splitext(path)[0] + "_spec.png"
        self.ui.logo()
        self.ui.console.print(f"[bold yellow]Generando espectrograma...[/]")
        
        cmd = ["ffmpeg", "-i", path, "-lavfi", "showspectrumpic=s=1024x512:color=rainbow", "-y", out]
        if self.utils.execute(cmd, capture=False)[0]:
            self.ui.console.print(f"[bold green]Generado:[/] {out}")
            if shutil.which("termux-open"):
                if self.ui.prompt("¿Abrir imagen? (s/n)").lower() == 's':
                    self.process_runner.run(["termux-open", out])
        input("\nENTER...")

    def technical_report(self):
        path = self.ui.file_explorer()
        if not path or os.path.isdir(path): return
        
        self.ui.logo()
        cmd = ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", path]
        try:
            res = self.process_runner.run(cmd, capture_output=True, text=True)
            data = json.loads(res.stdout)
            
            # Formatear JSON con color
            syntax = Syntax(json.dumps(data, indent=2), "json", theme="monokai", line_numbers=True)
            self.ui.console.print(Panel(syntax, title=f"Informe Técnico: {os.path.basename(path)}", border_style="cyan"))
        except Exception as e:
            self.ui.console.print(f"[bold red]Error:[/] {e}")
        input("\nENTER...")
