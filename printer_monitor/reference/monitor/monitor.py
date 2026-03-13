import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Optional
import websockets

from models import Printer
from utils import format_printer_status, log_to_file

logger = logging.getLogger(__name__)

class PrinterMonitor:
    """Мониторинг конкретного принтера"""
    
    def __init__(self, printer: Printer, config, quiet: bool = False):
        """
        :param printer: объект принтера
        :param config: конфигурация
        :param quiet: если True - не выводить статус в консоль
        """
        self.printer = printer
        self.config = config
        self.quiet = quiet
        self.task: Optional[asyncio.Task] = None
        self.running = False
        self.last_log_time = 0
        self.on_data_callbacks = []  # список функций для вызова при обновлении данных
    
    def add_callback(self, callback):
        """Добавить функцию, которая будет вызываться при обновлении данных"""
        self.on_data_callbacks.append(callback)
    
    async def start(self):
        """Запустить мониторинг"""
        self.running = True
        self.task = asyncio.create_task(self._monitor_loop())
        logger.info(f"▶️  Запущен мониторинг принтера #{self.printer.number}")
    
    async def stop(self):
        """Остановить мониторинг"""
        self.running = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except:
                pass
        logger.info(f"⏹️  Остановлен мониторинг принтера #{self.printer.number}")
    
    async def _monitor_loop(self):
        """Основной цикл мониторинга"""
        uri = f"ws://{self.printer.ip}:9999"
        
        while self.running:
            try:
                async with websockets.connect(uri) as ws:
                    logger.info(f"✅ Подключен к принтеру #{self.printer.number}")
                    
                    # Устанавливаем таймаут на чтение из конфига
                    timeout = self.config.data_update_interval
                    
                    while self.running:
                        try:
                            # Ждём сообщение с таймаутом
                            message = await asyncio.wait_for(ws.recv(), timeout=timeout)
                            data = json.loads(message)
                            self.printer.update_state(data)
                            
                            # Вызываем колбэки при обновлении данных
                            for callback in self.on_data_callbacks:
                                try:
                                    callback(self.printer)
                                except Exception as e:
                                    logger.error(f"Ошибка в колбэке: {e}")
                            
                            # Логирование по интервалу
                            now = datetime.now().timestamp()
                            if now - self.last_log_time >= self.config.log_interval:
                                if not self.quiet:
                                    self._log_status()
                                self.last_log_time = now
                            
                            # Небольшая пауза чтобы не грузить процессор
                            await asyncio.sleep(0.01)
                            
                        except asyncio.TimeoutError:
                            # Таймаут - просто продолжаем, принтер жив
                            continue
                        except json.JSONDecodeError:
                            logger.error(f"Ошибка парсинга JSON от #{self.printer.number}")
                            
            except (websockets.exceptions.ConnectionClosed,
                    ConnectionRefusedError, OSError) as e:
                if self.running:
                    logger.warning(f"⚠️  Потеряно соединение с #{self.printer.number}: {e}")
                    self.printer.set_offline()
                    # Вызываем колбэки при потере соединения
                    for callback in self.on_data_callbacks:
                        try:
                            callback(self.printer)
                        except Exception as e:
                            logger.error(f"Ошибка в колбэке: {e}")
                    await asyncio.sleep(self.config.offline_timeout)
            except Exception as e:
                if self.running:
                    logger.error(f"❌ Ошибка для #{self.printer.number}: {e}")
                    await asyncio.sleep(5)
    
    def _log_status(self):
        """Логирование статуса"""
        # Выводим в консоль только если не тихий режим
        if not self.quiet:
            status = format_printer_status(self.printer, self.config.fields)
            print(status)
        
        logger.info(f"Статус принтера #{self.printer.number} обновлен")
        log_to_file(self.config.log_file, self.printer)


class MonitorManager:
    """Управление мониторингом всех принтеров"""
    
    def __init__(self, printer_manager, config, quiet: bool = False):
        """
        :param printer_manager: менеджер принтеров
        :param config: конфигурация
        :param quiet: если True - мониторы будут создаваться в тихом режиме
        """
        self.printer_manager = printer_manager
        self.config = config
        self.quiet = quiet
        self.monitors: Dict[str, PrinterMonitor] = {}  # ip -> monitor
        self.global_callbacks = []  # глобальные колбэки на все принтеры
    
    def add_global_callback(self, callback):
        """Добавить глобальный колбэк для всех принтеров"""
        self.global_callbacks.append(callback)
        # Добавляем колбэк в существующие мониторы
        for monitor in self.monitors.values():
            monitor.add_callback(callback)
    
    async def start_all(self):
        """Запустить мониторинг всех принтеров"""
        for printer in self.printer_manager.get_all():
            await self.start_one(printer.ip)
    
    async def start_one(self, ip: str):
        """Запустить мониторинг одного принтера"""
        if ip in self.monitors:
            return
        
        printer = self.printer_manager.get_by_ip(ip)
        if printer:
            monitor = PrinterMonitor(printer, self.config, quiet=self.quiet)
            
            # Добавляем глобальные колбэки
            for callback in self.global_callbacks:
                monitor.add_callback(callback)
            
            self.monitors[ip] = monitor
            await monitor.start()
            logger.info(f"📊 Мониторинг #{printer.number} запущен")
    
    async def stop_all(self):
        """Остановить мониторинг всех принтеров"""
        for ip, monitor in list(self.monitors.items()):
            await monitor.stop()
            logger.info(f"⏹️ Мониторинг #{monitor.printer.number} остановлен")
        self.monitors.clear()
    
    async def stop_one(self, ip: str):
        """Остановить мониторинг одного принтера"""
        if ip in self.monitors:
            monitor = self.monitors[ip]
            await monitor.stop()
            logger.info(f"⏹️ Мониторинг #{monitor.printer.number} остановлен")
            del self.monitors[ip]
    
    def get_monitor(self, ip: str) -> Optional[PrinterMonitor]:
        """Получить монитор по IP"""
        return self.monitors.get(ip)
    
    def is_monitoring(self, ip: str) -> bool:
        """Проверяет, запущен ли мониторинг для IP"""
        return ip in self.monitors
    
    def get_active_count(self) -> int:
        """Количество активных мониторов"""
        return len(self.monitors)