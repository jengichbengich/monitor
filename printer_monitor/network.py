import asyncio
import socket
import ipaddress
import websockets

async def scan_network() -> list:
    found = []
    
    # Get local IP to determine subnet
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
    except:
        local_ip = "192.168.1.1"  # fallback
    finally:
        s.close()
    
    try:
        network = ipaddress.ip_network(f"{local_ip}/24", strict=False)
    except:
        network = ipaddress.ip_network("192.168.1.0/24", strict=False)
    
    async def check_port(ip, port, ptype):
        try:
            if ptype == 'creality':
                # For WebSocket, try to connect briefly
                ws = await asyncio.wait_for(websockets.connect(f"ws://{ip}:{port}"), timeout=2)
                await ws.close()
                found.append((str(ip), ptype))
            else:
                # For TCP
                reader, writer = await asyncio.wait_for(asyncio.open_connection(str(ip), port), timeout=2)
                writer.close()
                await writer.wait_closed()
                found.append((str(ip), ptype))
        except:
            pass
    
    tasks = []
    for ip in network.hosts():
        tasks.append(check_port(ip, 9999, 'creality'))
        tasks.append(check_port(ip, 8899, 'flashforge'))
    
    await asyncio.gather(*tasks, return_exceptions=True)
    return found