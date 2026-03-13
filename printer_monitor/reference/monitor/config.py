import json
import os
from typing import Dict, Any, Optional

class Config:
    """Класс для работы с конфигурацией"""
    
    DEFAULT_CONFIG = {
        "printers": {},
        "monitoring": {
            "data_update_interval": 0.5,
            "ui_refresh_interval": 1.0,
            "log_interval": 5,
            "offline_timeout": 10
        },
        "display": {
            "mode": "compact",
            "show_emojis": True,
            "color_scheme": "default",
            "refresh_on_data": True
        },
        "fields": [
            "status", "nozzleTemp", "bedTemp0", "printProgress",
            "printFileName", "printLeftTime", "printJobTime", "state"
        ],
        "log_file": "printer_status.log",
        "network_scan": {
            "enabled": False,
            "base_ip": "192.168.1.",
            "start": 1,
            "end": 254,
            "timeout": 2,
            "continuous": False,
            "scan_interval": 300,
            "auto_add": True
        }  # <--- ЗАКРЫВАЮЩАЯ СКОБКА ДЛЯ network_scan
    }  # <--- ЗАКРЫВАЮЩАЯ СКОБКА ДЛЯ DEFAULT_CONFIG
    
    def __init__(self, config_file: str = 'config.json'):
        self.config_file = config_file
        self.data = self.load()
    
    def load(self) -> Dict[str, Any]:
        """Загрузить конфиг"""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
                # Рекурсивно обновляем DEFAULT_CONFIG загруженными данными
                return self._deep_merge(self.DEFAULT_CONFIG.copy(), loaded)
        except FileNotFoundError:
            self.save(self.DEFAULT_CONFIG)
            return self.DEFAULT_CONFIG.copy()
    
    def _deep_merge(self, base: dict, override: dict) -> dict:
        """Глубокое слияние словарей"""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                base[key] = self._deep_merge(base[key], value)
            else:
                base[key] = value
        return base
    
    def save(self, data: Optional[Dict[str, Any]] = None):
        """Сохранить конфиг"""
        if data:
            self.data = data
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=4, ensure_ascii=False)
    
    @property
    def printers(self) -> Dict[str, str]:
        return self.data.get('printers', {})
    
    @property
    def monitoring(self) -> Dict[str, Any]:
        return self.data.get('monitoring', self.DEFAULT_CONFIG['monitoring'])
    
    @property
    def display(self) -> Dict[str, Any]:
        return self.data.get('display', self.DEFAULT_CONFIG['display'])
    
    @property
    def fields(self) -> list:
        return self.data.get('fields', self.DEFAULT_CONFIG['fields'])
    
    @property
    def log_file(self) -> str:
        return self.data.get('log_file', 'printer_status.log')
    
    @property
    def data_update_interval(self) -> float:
        """Интервал опроса принтеров (сек)"""
        return float(self.monitoring.get('data_update_interval', 0.5))
    
    @property
    def ui_refresh_interval(self) -> float:
        """Интервал обновления экрана (сек)"""
        return float(self.monitoring.get('ui_refresh_interval', 1.0))
    
    @property
    def log_interval(self) -> int:
        """Интервал логирования (сек)"""
        return int(self.monitoring.get('log_interval', 5))
    
    @property
    def offline_timeout(self) -> int:
        """Таймаут офлайн (сек)"""
        return int(self.monitoring.get('offline_timeout', 10))
    
    @property
    def show_emojis(self) -> bool:
        """Показывать эмодзи"""
        return bool(self.display.get('show_emojis', True))
    
    @property
    def refresh_on_data(self) -> bool:
        """Обновлять экран при получении данных"""
        return bool(self.display.get('refresh_on_data', True))
    
    def add_printer(self, number: str, ip: str):
        if 'printers' not in self.data:
            self.data['printers'] = {}
        self.data['printers'][number] = ip
        self.save()
    
    def remove_printer(self, identifier: str) -> bool:
        printers = self.data.get('printers', {})
        if identifier in printers:
            del printers[identifier]
            self.save()
            return True
        for num, ip in list(printers.items()):
            if ip == identifier:
                del printers[num]
                self.save()
                return True
        return False
    
    def get_next_number(self) -> str:
        existing = set(self.data.get('printers', {}).keys())
        if not existing:
            return "1"
        max_num = max(int(n) for n in existing)
        return str(max_num + 1)
    
    def reload(self):
        """Принудительная перезагрузка конфига из файла"""
        self.data = self.load()