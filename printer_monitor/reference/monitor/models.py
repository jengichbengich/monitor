from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, Optional

@dataclass
class Printer:
    """Модель принтера"""
    number: str
    ip: str
    state: Dict[str, Any] = field(default_factory=dict)
    last_seen: Optional[datetime] = None
    online: bool = False
    
    def update_state(self, new_state: Dict[str, Any]) -> None:
        """Обновить состояние"""
        self.state.update(new_state)
        self.last_seen = datetime.now()
        self.online = True
    
    def set_offline(self) -> None:
        """Пометить как офлайн"""
        self.online = False
    
    def get_status_text(self) -> str:
        """Получить текстовый статус на основе числового поля 'state'"""
        
        # Основной источник - числовое поле state
        state_code = self.state.get('state')
        
        state_map = {
            0: "unknown",
            1: "printing",    # печатает
            2: "idle",         # ожидание
            3: "paused",       # пауза
            4: "complete",     # завершено
            5: "error"         # ошибка
        }
        
        if state_code is not None:
            return state_map.get(state_code, f"unknown({state_code})")
        
        # Запасной вариант - если нет state, пробуем другие поля
        if 'status' in self.state:
            return str(self.state['status']).lower()
        
        # Если ничего нет - unknown
        return "unknown"

@dataclass
class ScanResult:
    """Результат сканирования"""
    ip: str
    success: bool
    response_time: Optional[float] = None
    error: Optional[str] = None