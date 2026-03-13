import asyncio
import logging
from typing import List, Optional
from models import ScanResult

logger = logging.getLogger(__name__)

class NetworkScanner:
    """Сканер сети для поиска принтеров"""
    
    def __init__(self, timeout: float = 2):
        self.timeout = timeout
    
    async def check_port(self, ip: str, port: int = 9999) -> bool:
        """Проверить, открыт ли порт"""
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(ip, port),
                timeout=self.timeout
            )
            writer.close()
            await writer.wait_closed()
            return True
        except:
            return False
    
    async def check_websocket(self, ip: str, port: int = 9999) -> bool:
        """Проверить WebSocket handshake"""
        uri = f"ws://{ip}:{port}"
        try:
            async with asyncio.timeout(self.timeout):
                async with websockets.connect(uri) as ws:
                    await ws.recv()
                    return True
        except:
            return False
    
    async def scan_ip(self, ip: str) -> Optional[str]:
        """Сканировать один IP"""
        if await self.check_port(ip):
            if await self.check_websocket(ip):
                return ip
        return None
    
    async def scan_range(self, base_ip: str, start: int, end: int, 
                        progress_callback=None) -> List[str]:
        """Сканировать диапазон IP"""
        found = []
        total = end - start + 1
        
        for i in range(start, end + 1):
            if progress_callback:
                progress = ((i - start) / total) * 100
                progress_callback(progress, i - start, total)
            
            ip = f"{base_ip}{i}"
            if await self.check_port(ip):
                if await self.check_websocket(ip):
                    found.append(ip)
                    if progress_callback:
                        progress_callback(progress, i - start, total, found=True, ip=ip)
        
        return found
    
    async def scan_parallel(self, base_ip: str, start: int, end: int, 
                           max_concurrent: int = 50) -> List[str]:
        """Сканировать диапазон параллельно"""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def scan_with_semaphore(last_octet: int) -> Optional[str]:
            async with semaphore:
                ip = f"{base_ip}{last_octet}"
                if await self.check_port(ip):
                    if await self.check_websocket(ip):
                        return ip
                return None
        
        tasks = [scan_with_semaphore(i) for i in range(start, end + 1)]
        results = await asyncio.gather(*tasks)
        return [ip for ip in results if ip]