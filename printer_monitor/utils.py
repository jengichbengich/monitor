import logging
import os
import sys
from datetime import datetime
from printers.base import BasePrinter
from rich.console import Console

console = Console()

def setup_logging():
    import config
    cfg = config.load_config()
    log_file = cfg.get('log_file', 'printer_status.log')
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8')
        ]
    )
    return logging.getLogger(__name__)

def clear_screen():
    console.clear()

def format_compact_line(printer: BasePrinter, config: dict) -> str:
    emoji = "🖨️" if config.get('display', {}).get('show_emojis', True) else ""
    status = printer.get_status_text()
    if status == "Printing":
        status_colored = "[green]Printing[/green]"
    elif status == "Idle":
        status_colored = "[yellow]Idle[/yellow]"
    else:
        status_colored = "[red]Offline[/red]"
    progress = f"{printer.get_progress():.1f}%" if status == "Printing" else ""
    temps = printer.get_temperatures()
    temp_str = f" T:{temps.get('nozzle', 0):.0f} B:{temps.get('bed', 0):.0f}" if temps else ""
    return f"{emoji} {printer.ip}: {status_colored} {progress}{temp_str}"

def format_printer_status(printer: BasePrinter, fields: list) -> str:
    lines = []
    for field in fields:
        if field == 'status':
            lines.append(f"Status: {printer.get_status_text()}")
        elif field == 'progress':
            lines.append(f"Progress: {printer.get_progress():.1f}%")
        elif field == 'temperatures':
            temps = printer.get_temperatures()
            lines.append(f"Temperatures: Nozzle {temps.get('nozzle', 0):.1f}°C, Bed {temps.get('bed', 0):.1f}°C")
        elif field == 'ip':
            lines.append(f"IP: {printer.ip}")
    return "\n".join(lines)

def log_to_file(filename: str, printer: BasePrinter):
    with open(filename, 'a', encoding='utf-8') as f:
        timestamp = datetime.now().isoformat()
        status = printer.get_status_text()
        progress = printer.get_progress()
        temps = printer.get_temperatures()
        f.write(f"{timestamp},{printer.ip},{status},{progress},{temps.get('nozzle', 0)},{temps.get('bed', 0)}\n")