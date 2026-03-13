from typing import Dict, Optional, List
from models import Printer
from config import Config

class PrinterManager:
    """Управление коллекцией принтеров"""
    
    def __init__(self, config: Config):
        self.config = config
        self.printers: Dict[str, Printer] = {}  # ip -> Printer
        self.by_number: Dict[str, str] = {}     # number -> ip
        self.load_from_config()
    
    def load_from_config(self):
        """Загрузить принтеры из конфига"""
        for number, ip in self.config.printers.items():
            self.printers[ip] = Printer(number=number, ip=ip)
            self.by_number[number] = ip
    
    def add(self, ip: str, number: Optional[str] = None) -> Printer:
        """Добавить принтер"""
        if ip in self.printers:
            return self.printers[ip]
        
        if number is None:
            number = self.config.get_next_number()
        
        printer = Printer(number=number, ip=ip)
        self.printers[ip] = printer
        self.by_number[number] = ip
        self.config.add_printer(number, ip)
        
        return printer
    
    def remove(self, identifier: str) -> bool:
        """Удалить принтер по IP или номеру"""
        if identifier in self.printers:
            ip = identifier
        elif identifier in self.by_number:
            ip = self.by_number[identifier]
        else:
            return False
        
        if self.config.remove_printer(identifier):
            del self.printers[ip]
            # Удаляем из by_number
            for num, addr in list(self.by_number.items()):
                if addr == ip:
                    del self.by_number[num]
            return True
        return False
    
    def get_by_ip(self, ip: str) -> Optional[Printer]:
        """Получить принтер по IP"""
        return self.printers.get(ip)
    
    def get_by_number(self, number: str) -> Optional[Printer]:
        """Получить принтер по номеру"""
        ip = self.by_number.get(number)
        return self.printers.get(ip) if ip else None
    
    def get_all(self) -> List[Printer]:
        """Получить все принтеры"""
        return list(self.printers.values())
    
    def get_all_sorted(self) -> List[Printer]:
        """Получить все принтеры, отсортированные по номеру"""
        printers = list(self.printers.values())
        return sorted(printers, key=lambda p: int(p.number))