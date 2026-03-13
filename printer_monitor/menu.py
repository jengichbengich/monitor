import questionary
from printer_manager import PrinterManager
from monitor import MonitorManager
from utils import format_compact_line, clear_screen, console
import asyncio
import config
from rich.table import Table

async def show_current_status(pm: PrinterManager, mm: MonitorManager, spin_state: str) -> str:
    cfg = config.load_config()
    clear_screen()
    
    # Update spinner
    new_spin = "─" if spin_state == "│" else "│"
    
    console.print(f"[bold blue]{new_spin}[/bold blue]")
    
    table = Table(title="[bold blue]Current Printer Status[/bold blue]")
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
    console.print()
    
    return new_spin

async def interactive_menu():
    pm = PrinterManager()
    mm = MonitorManager()
    for printer in pm.printers.values():
        mm.add_monitor(printer)
    
    # Start monitoring automatically
    await mm.start_all()
    
    loop = asyncio.get_event_loop()
    spin_state = "│"

    while True:
        spin_state = await show_current_status(pm, mm, spin_state)

        choices = [
            "Add Printer",
            "Remove Printer",
            "List Printers",
            "Scan Network",
            "Exit"
        ]

        choice = await loop.run_in_executor(None, lambda: questionary.select("Select action:", choices).ask())

        if choice == "Add Printer":
            printer_type = await loop.run_in_executor(None, lambda: questionary.select("Printer Type:", ["creality", "flashforge"]).ask())
            ip = await loop.run_in_executor(None, lambda: questionary.text("IP Address:").ask())
            number = await loop.run_in_executor(None, lambda: questionary.text("Printer Number:").ask())
            if ip and number:
                try:
                    pm.add(ip, printer_type, number)
                    mm.add_monitor(pm.get_by_ip(ip))
                    console.print(f"[green]Added {printer_type} printer at {ip}[/green]")
                except ValueError as e:
                    console.print(f"[red]{str(e)}[/red]")
            await loop.run_in_executor(None, lambda: input("Press Enter to continue..."))
        elif choice == "Remove Printer":
            identifiers = [f"{num}: {p['ip']}" for num, p in config.load_config()['printers'].items()]
            if not identifiers:
                console.print("[yellow]No printers to remove[/yellow]")
                await loop.run_in_executor(None, lambda: input("Press Enter to continue..."))
                continue
            selected = await loop.run_in_executor(None, lambda: questionary.select("Select printer to remove:", identifiers).ask())
            num = selected.split(':')[0]
            pm.remove(num)
            console.print(f"[green]Removed printer {num}[/green]")
            await loop.run_in_executor(None, lambda: input("Press Enter to continue..."))
        elif choice == "List Printers":
            printers = pm.get_all_sorted()
            if not printers:
                console.print("[yellow]No printers configured[/yellow]")
            else:
                for p in printers:
                    console.print(f"IP: {p.ip}, Type: {'Creality' if 'Creality' in str(type(p)) else 'Flashforge'}")
            await loop.run_in_executor(None, lambda: input("Press Enter to continue..."))
        elif choice == "Scan Network":
            from network import scan_network
            found_printers = await scan_network()
            if found_printers:
                console.print("[green]Found printers:[/green]")
                for ip, ptype in found_printers:
                    console.print(f"  {ptype.capitalize()} at {ip}")
                # Optionally auto-add
                add_all = await loop.run_in_executor(None, lambda: questionary.confirm("Add all found printers?").ask())
                if add_all:
                    for ip, ptype in found_printers:
                        number = str(len(pm.printers) + 1)
                        try:
                            pm.add(ip, ptype, number)
                            mm.add_monitor(pm.get_by_ip(ip))
                            console.print(f"[green]Added {ptype} at {ip}[/green]")
                        except ValueError as e:
                            console.print(f"[red]Failed to add {ip}: {e}[/red]")
            else:
                console.print("[yellow]No printers found[/yellow]")
            await loop.run_in_executor(None, lambda: input("Press Enter to continue..."))
        elif choice == "Exit":
            await mm.stop_all()
            break