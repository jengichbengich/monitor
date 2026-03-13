from abc import ABC, abstractmethod
from typing import Dict, Any

class BasePrinter(ABC):
    def __init__(self, ip: str):
        self.ip = ip
        self.connected = False
        self.state: Dict[str, Any] = {}
        self.last_update = None

    @abstractmethod
    async def connect(self) -> bool:
        """Establish connection to the printer"""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Close connection to the printer"""
        pass

    @abstractmethod
    async def update_state(self) -> None:
        """Update the current state of the printer"""
        pass

    @abstractmethod
    def get_status_text(self) -> str:
        """Return human-readable status"""
        pass

    @abstractmethod
    def get_progress(self) -> float:
        """Return printing progress as percentage (0-100)"""
        pass

    @abstractmethod
    def get_temperatures(self) -> Dict[str, float]:
        """Return temperatures dict (e.g., {'nozzle': 200.0, 'bed': 60.0})"""
        pass

    def is_connected(self) -> bool:
        return self.connected