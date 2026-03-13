import asyncio
import re
from datetime import datetime
from .base import BasePrinter

class FlashforgePrinter(BasePrinter):
    def __init__(self, ip: str):
        super().__init__(ip)
        self.reader = None
        self.writer = None

    async def connect(self) -> bool:
        try:
            self.reader, self.writer = await asyncio.wait_for(
                asyncio.open_connection(self.ip, 8899),
                timeout=10
            )
            self.connected = True
            return True
        except Exception:
            self.connected = False
            return False

    async def disconnect(self) -> None:
        if self.writer:
            self.writer.close()
            await self.writer.wait_closed()
            self.writer = None
            self.reader = None
        self.connected = False

    async def _send_command(self, command: str) -> str:
        if not self.writer or not self.reader:
            return ""
        full_command = f"~{command}\r\n"
        self.writer.write(full_command.encode('utf-8'))
        await self.writer.drain()
        data = await asyncio.wait_for(self.reader.read(1024), timeout=5)
        return data.decode('utf-8').strip()

    async def update_state(self) -> None:
        if not self.connected:
            return
        try:
            # Get temperatures
            temp_response = await self._send_command("M105")
            # Parse T0:260.4/260.0 B:79.9/80.0
            temp_match = re.search(r'T0:([\d.]+)/([\d.]+) B:([\d.]+)/([\d.]+)', temp_response)
            if temp_match:
                self.state['nozzle_current'] = float(temp_match.group(1))
                self.state['nozzle_target'] = float(temp_match.group(2))
                self.state['bed_current'] = float(temp_match.group(3))
                self.state['bed_target'] = float(temp_match.group(4))

            # Get progress
            progress_response = await self._send_command("M27")
            # Parse SD printing byte 12345/50000\nLayer: 45/173
            if "Not SD printing" in progress_response:
                self.state['status'] = 'idle'
                self.state['progress'] = 0.0
            else:
                byte_match = re.search(r'SD printing byte (\d+)/(\d+)', progress_response)
                layer_match = re.search(r'Layer: (\d+)/(\d+)', progress_response)
                if byte_match:
                    current = int(byte_match.group(1))
                    total = int(byte_match.group(2))
                    self.state['progress'] = (current / total) * 100 if total > 0 else 0.0
                if layer_match:
                    self.state['current_layer'] = int(layer_match.group(1))
                    self.state['total_layers'] = int(layer_match.group(2))
                self.state['status'] = 'printing'

            self.last_update = datetime.now()
            logger.info(f"Updated state for {self.ip}: {self.state}")
        except Exception:
            self.connected = False

    def get_status_text(self) -> str:
        if not self.connected:
            return "Offline"
        return self.state.get('status', 'unknown').capitalize()

    def get_progress(self) -> float:
        if not self.connected:
            return 0.0
        return self.state.get('progress', 0.0)

    def get_temperatures(self) -> dict:
        if not self.connected:
            return {}
        return {
            'nozzle': self.state.get('nozzle_current', 0.0),
            'bed': self.state.get('bed_current', 0.0)
        }