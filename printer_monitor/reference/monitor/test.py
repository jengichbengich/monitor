import asyncio
import json
import websockets
from datetime import datetime

async def debug_printer(ip):
    uri = f"ws://{ip}:9999"
    print(f"🔍 Подключаюсь к {ip}...")
    
    try:
        async with websockets.connect(uri) as ws:
            print("✅ Подключено! Получаю данные...")
            print("-" * 60)
            
            # Получаем несколько сообщений
            for i in range(10):
                msg = await asyncio.wait_for(ws.recv(), timeout=5)
                data = json.loads(msg)
                
                print(f"\n📦 Сообщение #{i+1} в {datetime.now().strftime('%H:%M:%S')}")
                print(f"Ключей: {len(data)}")
                
                # Выводим самые важные поля
                interesting_fields = [
                    'status', 'state', 'printStatus', 'gcode_state',
                    'printProgress', 'printJobTime', 'printLeftTime',
                    'nozzleTemp', 'bedTemp0', 'targetNozzleTemp',
                    'layer', 'TotalLayer', 'printFileName'
                ]
                
                for field in interesting_fields:
                    if field in data:
                        print(f"  {field}: {data[field]}")
                
                # Выводим все поля, начинающиеся с print или status
                print("  Другие поля:")
                for key in sorted(data.keys()):
                    if key.startswith('print') or 'status' in key.lower() or 'state' in key.lower():
                        if key not in interesting_fields:
                            print(f"    {key}: {data[key]}")
            
            print("-" * 60)
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")

async def main():
    ip = input("Введите IP принтера: ")
    await debug_printer(ip)

if __name__ == "__main__":
    asyncio.run(main())