import argparse
import asyncio
import sys
from printer_manager import PrinterManager
from monitor import MonitorManager
from utils import setup_logging, clear_screen, format_compact_line
from menu import interactive_menu
import config
import time
from network import scan_network

logger = setup_logging()

def main():
    parser = argparse.ArgumentParser(description="Printer Monitor")
    subparsers = parser.add_subparsers(dest='command')

    # add
    add_parser = subparsers.add_parser('add', help='Add a printer')
    add_parser.add_argument('ip', help='Printer IP')
    add_parser.add_argument('--type', required=True, choices=['creality', 'flashforge'])

    # remove
    remove_parser = subparsers.add_parser('remove', help='Remove a printer')
    remove_parser.add_argument('identifier', help='IP or number')

    # list
    subparsers.add_parser('list', help='List printers')

    # scan
    scan_parser = subparsers.add_parser('scan', help='Scan network')
    scan_parser.add_argument('--auto-add', action='store_true')

    # compact
    compact_parser = subparsers.add_parser('compact', help='Compact monitoring')
    compact_parser.add_argument('--interval', type=int, default=2)

    # start
    subparsers.add_parser('start', help='Start monitoring from config')

    args = parser.parse_args()

    pm = PrinterManager()
    mm = MonitorManager()
    for printer in pm.printers.values():
        mm.add_monitor(printer)

    if args.command == 'add':
        number = str(len(pm.printers) + 1)
        pm.add(args.ip, args.type, number)
        print(f"Added {args.type} printer at {args.ip}")
    elif args.command == 'remove':
        pm.remove(args.identifier)
        print(f"Removed printer {args.identifier}")
    elif args.command == 'list':
        printers = pm.get_all_sorted()
        for p in printers:
            print(f"{p.ip}: {'Creality' if 'Creality' in str(type(p)) else 'Flashforge'}")
    elif args.command == 'scan':
        print("Scanning network...")
        found_printers = asyncio.run(scan_network())
        print(f"Found {len(found_printers)} printers")
        if args.auto_add:
            for ip, ptype in found_printers:
                number = str(len(pm.printers) + 1)
                try:
                    pm.add(ip, ptype, number)
                    print(f"Auto-added {ptype} printer at {ip}")
                except ValueError:
                    pass
        else:
            for ip, ptype in found_printers:
                print(f"Found {ptype} at {ip}")
    elif args.command == 'compact':
        asyncio.run(compact_monitoring(pm, mm, args.interval))
    elif args.command == 'start':
        asyncio.run(start_monitoring(pm, mm))
    else:
        asyncio.run(interactive_menu())

async def compact_monitoring(pm: PrinterManager, mm: MonitorManager, interval: int):
    from utils import console
    from rich.table import Table
    cfg = config.load_config()
    await mm.start_all()
    try:
        while True:
            clear_screen()
            table = Table(title="[bold blue]Printer Status[/bold blue]")
            table.add_column("IP", style="cyan", no_wrap=True)
            table.add_column("Type", style="magenta")
            table.add_column("Status", style="green")
            table.add_column("Progress", style="yellow")
            table.add_column("Temperatures", style="red")

            for printer in pm.get_all_sorted():
                status = printer.get_status_text()
                progress = f"{printer.get_progress():.1f}%" if status == "Printing" else ""
                temps = printer.get_temperatures()
                temp_str = f"Nozzle: {temps.get('nozzle', 0):.0f}°C, Bed: {temps.get('bed', 0):.0f}°C" if temps else ""
                printer_type = 'Creality' if 'Creality' in str(type(printer)) else 'Flashforge'
                table.add_row(printer.ip, printer_type, status, progress, temp_str)

            console.print(table)
            await asyncio.sleep(interval)
    except KeyboardInterrupt:
        await mm.stop_all()

async def start_monitoring(pm: PrinterManager, mm: MonitorManager):
    await mm.start_all()
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        await mm.stop_all()

if __name__ == "__main__":
    main()