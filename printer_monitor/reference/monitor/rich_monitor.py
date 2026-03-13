#!/usr/bin/env python3
"""
Отдельный запускатор Rich-мониторинга
Запускается двойным кликом и показывает красивую таблицу
"""

import asyncio
import sys
import os
from datetime import datetime

# Добавляем путь к папке проекта
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import Config
from printer_manager import PrinterManager
from monitor import MonitorManager

# Настройки
config = Config()
printer_manager = PrinterManager(config)
monitor_manager = MonitorManager(printer_manager, config, quiet=True)

async def rich_monitor():
    """Rich-мониторинг с красивым выводом"""
    try:
        from rich.console import Console
        from rich.live import Live
        from rich.table import Table
        from rich.panel import Panel
        from rich import box
    except ImportError as e:
        print(f"❌ Ошибка импорта rich: {e}")
        print("\nУстановите библиотеку:")
        print("pip install rich")
        input("\nНажмите Enter для выхода...")
        return
    
    console = Console()
    
    # Запускаем мониторинг
    print("🔄 Подключение к принтерам...")
    await monitor_manager.start_all()
    
    def generate_table():
        """Генерирует таблицу с принтерами"""
        printers = printer_manager.get_all_sorted()
        total = len(printers)
        online = sum(1 for p in printers if p.online)
        offline = total - online
        
        # Заголовок с краткой статистикой
        title = (
            f"🖨️ CREALITY PRINTER MONITOR  🖨️\n"
            f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  |  "
            f"Всего: {total}  |  🟢 {online}  |  🔴 {offline}"
        )
        
        table = Table(
            title=title,
            title_style="bold green",
            header_style="bold cyan",
            box=box.ROUNDED,
            border_style="blue",
            title_justify="center"
        )
        
        table.add_column("#", style="cyan", width=4)
        table.add_column("IP", style="green", width=15)
        table.add_column("Статус", style="yellow", width=10)
        table.add_column("Прогресс", justify="right", width=8)
        table.add_column("Температуры", justify="center", width=18)
        table.add_column("Слой", justify="center", width=10)
        table.add_column("Время", justify="center", width=15)
        table.add_column("Файл", width=20)
        
        if not printers:
            table.add_row("—", "—", "[red]НЕТ ПРИНТЕРОВ[/red]", "—", "—", "—", "—", "—")
        else:
            for printer in printers:
                state = printer.state
                
                if not printer.online:
                    status = "[red]OFFLINE[/red]"
                    progress_str = "--"
                    temps = "--/--"
                    layer_str = "--/--"
                    time_str = "--:--/--:--"
                    filename = "--"
                else:
                    # Статус с цветом
                    status_text = printer.get_status_text()
                    colors = {
                        'printing': 'green',
                        'idle': 'blue',
                        'paused': 'yellow',
                        'complete': 'magenta',
                        'error': 'red',
                        'unknown': 'white'
                    }
                    color = colors.get(status_text, 'white')
                    status = f"[{color}]{status_text.upper():8}[/{color}]"
                    
                    # Прогресс
                    progress = state.get('printProgress')
                    if progress is not None:
                        progress_str = f"[green]{progress:5.1f}%[/green]"
                    else:
                        progress_str = "[blue]--[/blue]"
                    
                    # Температуры
                    nozzle = state.get('nozzleTemp', '--')
                    bed = state.get('bedTemp0', '--')
                    try:
                        nozzle_val = float(nozzle) if nozzle != '--' else 0
                        bed_val = float(bed) if bed != '--' else 0
                        
                        if nozzle_val > 0:
                            nozzle_str = f"[red]{nozzle_val:3.0f}°C[/red]"
                        else:
                            nozzle_str = f"[dim]{nozzle_val:3.0f}°C[/dim]"
                            
                        if bed_val > 0:
                            bed_str = f"[yellow]{bed_val:3.0f}°C[/yellow]"
                        else:
                            bed_str = f"[dim]{bed_val:3.0f}°C[/dim]"
                            
                        temps = f"{nozzle_str}/{bed_str}"
                    except:
                        temps = "[dim]--/--[/dim]"
                    
                    # Слои
                    layer = state.get('layer', '--')
                    total_layer = state.get('TotalLayer', '--')
                    if layer != '--' and total_layer != '--':
                        layer_str = f"[cyan]{layer}/{total_layer}[/cyan]"
                    else:
                        layer_str = "[dim]--/--[/dim]"
                    
                    # Время
                    elapsed = state.get('printJobTime', 0)
                    remaining = state.get('printLeftTime', 0)
                    
                    def fmt_time(seconds):
                        if not seconds:
                            return "--:--"
                        h = seconds // 3600
                        m = (seconds % 3600) // 60
                        return f"{h:02d}:{m:02d}"
                    
                    elapsed_str = fmt_time(elapsed)
                    remaining_str = fmt_time(remaining)
                    
                    if elapsed > 0:
                        time_str = f"[green]{elapsed_str}[/green]/[yellow]{remaining_str}[/yellow]"
                    else:
                        time_str = f"[dim]{elapsed_str}/{remaining_str}[/dim]"
                    
                    # Файл
                    filename = state.get('printFileName', '')
                    if filename:
                        filename = filename.split('/')[-1]
                        if len(filename) > 18:
                            filename = filename[:15] + "..."
                        filename = f"[white]{filename}[/white]"
                    else:
                        filename = "[dim]—[/dim]"
                
                table.add_row(
                    f"[bold cyan]#{printer.number}[/bold cyan]",
                    f"[green]{printer.ip}[/green]",
                    status,
                    progress_str,
                    temps,
                    layer_str,
                    time_str,
                    filename
                )
        
        # Возвращаем только панель с таблицей (без нижнего блока)
        return Panel(table, border_style="bright_blue", padding=(1, 1))
    
    try:
        with Live(generate_table(), refresh_per_second=4, screen=True) as live:
            while True:
                live.update(generate_table())
                await asyncio.sleep(config.ui_refresh_interval)
    except KeyboardInterrupt:
        console.print("\n[yellow]👋 Остановка...[/yellow]")
        await monitor_manager.stop_all()
    except Exception as e:
        console.print(f"\n[red]❌ Ошибка: {e}[/red]")
        await monitor_manager.stop_all()

def main():
    """Точка входа"""
    # Настройка заголовка окна для Windows
    if sys.platform == 'win32':
        os.system('title 🖨️ Creality Printer Monitor (Rich)')
    
    try:
        asyncio.run(rich_monitor())
    except KeyboardInterrupt:
        print("\n👋 Выход...")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        input("\nНажмите Enter для выхода...")

if __name__ == "__main__":
    main()