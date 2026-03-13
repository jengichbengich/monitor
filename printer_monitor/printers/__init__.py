from .base import BasePrinter
from .creality import CrealityPrinter
from .flashforge import FlashforgePrinter

def create_printer(ip: str, printer_type: str) -> BasePrinter:
    if printer_type == "creality":
        return CrealityPrinter(ip)
    elif printer_type == "flashforge":
        return FlashforgePrinter(ip)
    else:
        raise ValueError(f"Unknown printer type: {printer_type}")
