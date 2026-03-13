import json
import asyncio
import websockets
from datetime import datetime
from .base import BasePrinter

class CrealityPrinter(BasePrinter):
    def __init__(self, ip: str):
        super().__init__(ip)
        self.ws = None

    async def connect(self) -> bool:
        try:
            self.ws = await websockets.connect(f"ws://{self.ip}:9999")
            self.connected = True
            logger.info(f"Connected to Creality printer at {self.ip}")
            # Send initial status request
            await self.ws.send(json.dumps({"cmd": "get_status"}))
            return True
        except Exception as e:
            logger.error(f"Failed to connect to {self.ip}: {e}")
            self.connected = False
            return False

    async def disconnect(self) -> None:
        if self.ws:
            await self.ws.close()
            self.ws = None
        self.connected = False

    async def update_state(self) -> None:
        if not self.connected or not self.ws:
            return
        try:
            message = await asyncio.wait_for(self.ws.recv(), timeout=0.5)
            data = json.loads(message)
            self.state.update(data)
            self.last_update = datetime.now()
            logger.info(f"Updated state for {self.ip}: {self.state}")
        except asyncio.TimeoutError:
            # No new data, but connection alive
            logger.debug(f"No data from {self.ip}")
            pass
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error from {self.ip}: {e}")
        except Exception as e:
            logger.error(f"Error updating {self.ip}: {e}")
            self.connected = False

    def get_status_text(self) -> str:
        if not self.connected:
            return "Offline"
        state = self.state.get('state', 0)
        if state == 1:
            return "Printing"
        elif state == 2:
            return "Idle"
        else:
            return "Unknown"

    def get_progress(self) -> float:
        if not self.connected:
            return 0.0
        return self.state.get('printProgress', 0.0)

    def get_temperatures(self) -> dict:
        if not self.connected:
            return {}
        return {
            'nozzle': self.state.get('nozzleTemp', 0.0),
            'bed': self.state.get('bedTemp0', 0.0)
        }