import asyncio
import logging
from datetime import datetime, timedelta
from typing import Callable, Dict
from printers.base import BasePrinter
import config

logger = logging.getLogger(__name__)

class PrinterMonitor:
    def __init__(self, printer: BasePrinter, on_update: Callable = None):
        self.printer = printer
        self.on_update = on_update
        self.monitoring = False
        self.task = None

    async def monitor_loop(self):
        cfg = config.load_config()
        update_interval = cfg['monitoring']['data_update_interval']
        offline_timeout = cfg['monitoring']['offline_timeout']
        while self.monitoring:
            try:
                if not self.printer.is_connected():
                    success = await self.printer.connect()
                    if success:
                        logger.info(f"Connected to printer at {self.printer.ip}")
                    else:
                        await asyncio.sleep(5)
                        continue
                await self.printer.update_state()
                if self.on_update:
                    self.on_update(self.printer)
                # Check if offline
                if self.printer.last_update and datetime.now() - self.printer.last_update > timedelta(seconds=offline_timeout):
                    self.printer.connected = False
            except Exception as e:
                logger.error(f"Error updating {self.printer.ip}: {e}")
                self.printer.connected = False
            await asyncio.sleep(update_interval)

    async def start(self):
        if not self.monitoring:
            self.monitoring = True
            self.task = asyncio.create_task(self.monitor_loop())

    async def stop(self):
        self.monitoring = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass

class MonitorManager:
    def __init__(self):
        self.monitors: Dict[str, PrinterMonitor] = {}  # ip -> monitor
        self.on_update_callbacks: list = []

    def add_monitor(self, printer: BasePrinter):
        self.monitors[printer.ip] = PrinterMonitor(printer, self._notify_update)

    def _notify_update(self, printer: BasePrinter):
        for callback in self.on_update_callbacks:
            callback(printer)

    def add_update_callback(self, callback: Callable):
        self.on_update_callbacks.append(callback)

    async def start_all(self):
        for monitor in self.monitors.values():
            await monitor.start()

    async def stop_all(self):
        for monitor in self.monitors.values():
            await monitor.stop()

    async def start_one(self, ip: str):
        if ip in self.monitors:
            await self.monitors[ip].start()