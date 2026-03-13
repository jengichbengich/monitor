from typing import Dict
from printers import create_printer
from printers.base import BasePrinter
import config

class PrinterManager:
    def __init__(self):
        self.printers: Dict[str, BasePrinter] = {}  # ip -> printer
        self.load_from_config()

    def load_from_config(self):
        cfg = config.load_config()
        for num, p in cfg.get('printers', {}).items():
            try:
                printer = create_printer(p['ip'], p['type'])
                self.printers[p['ip']] = printer
            except ValueError:
                pass  # Skip invalid types

    def save_to_config(self):
        cfg = config.load_config()
        cfg['printers'] = {}
        for ip, printer in self.printers.items():
            # Find number, assuming sequential
            num = str(len(cfg['printers']) + 1)
            cfg['printers'][num] = {'ip': ip, 'type': 'creality' if 'Creality' in str(type(printer)) else 'flashforge'}
        config.save_config(cfg)

    def add(self, ip: str, printer_type: str, number: str):
        if ip in self.printers:
            raise ValueError(f"Printer with IP {ip} already exists")
        printer = create_printer(ip, printer_type)
        self.printers[ip] = printer
        self.save_to_config()

    def remove(self, identifier: str):
        # identifier can be ip or number
        if identifier in self.printers:
            del self.printers[identifier]
        else:
            # Try as number
            cfg = config.load_config()
            for num, p in cfg.get('printers', {}).items():
                if num == identifier:
                    del self.printers[p['ip']]
                    break
        self.save_to_config()

    def get_by_ip(self, ip: str) -> BasePrinter:
        return self.printers.get(ip)

    def get_by_number(self, number: str) -> BasePrinter:
        cfg = config.load_config()
        for num, p in cfg.get('printers', {}).items():
            if num == number:
                return self.printers.get(p['ip'])
        return None

    def get_all_sorted(self) -> list:
        return sorted(self.printers.values(), key=lambda p: p.ip)