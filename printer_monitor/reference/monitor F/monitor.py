#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import socket
import json
import sys
from datetime import datetime
import signal
import sys

def signal_handler(sig, frame):
    print("\n\n👋 Мониторинг остановлен")
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
# ======================================
# ЗАГРУЗКА КОНФИГА
# ======================================
def load_config(config_file="config.json"):
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"❌ Файл {config_file} не найден!")
        sys.exit(1)
    except json.JSONDecodeError:
        print(f"❌ Ошибка в формате {config_file}!")
        sys.exit(1)

# ======================================
# ОТПРАВКА G-CODE И ПОЛУЧЕНИЕ ОТВЕТА
# ======================================
def send_gcode(ip, port, command, timeout=3):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect((ip, port))
        
        full_cmd = f"~{command}\r\n"
        sock.send(full_cmd.encode())
        
        response = sock.recv(1024).decode('utf-8', errors='ignore')
        sock.close()
        return response
    except:
        return None

# ======================================
# ПАРСИНГ ТЕМПЕРАТУРЫ
# ======================================
def parse_temperature(resp):
    if not resp:
        return "?", "?"
    
    # T0:260.4/260.0
    import re
    t_match = re.search(r'T0:([\d.]+)/([\d.]+)', resp)
    b_match = re.search(r'B:([\d.]+)/([\d.]+)', resp)
    
    nozzle = f"{float(t_match.group(1)):.0f}" if t_match else "?"
    bed = f"{float(b_match.group(1)):.0f}" if b_match else "?"
    
    return nozzle, bed

# ======================================
# ПАРСИНГ ПРОГРЕССА
# ======================================
def parse_progress(resp):
    if not resp:
        return "?", "?"
    
    import re
    
    # Сначала проверяем, печатает ли вообще
    if "Not SD printing" in resp:
        return "-", "-"
    
    # Прогресс в процентах
    byte_match = re.search(r'SD printing byte ([\d.]+)/([\d.]+)', resp)
    if byte_match:
        current = float(byte_match.group(1))
        total = float(byte_match.group(2))
        if total > 0:
            percent = (current / total) * 100
            return f"{percent:.0f}%", ""
    
    # Слой
    layer_match = re.search(r'Layer: ([\d.]+)/([\d.]+)', resp)
    if layer_match:
        layer = layer_match.group(1)
        total_layers = layer_match.group(2)
        return f"{float(layer):.0f}/{float(total_layers):.0f}", "layers"
    
    return "?", "?"

# ======================================
# ПОЛУЧЕНИЕ СТАТУСА ОДНОГО ПРИНТЕРА
# ======================================
def get_printer_status(printer, timeout):
    ip = printer['ip']
    port = printer.get('port', 8899)
    printer_id = printer['id']
    printer_name = printer.get('name', f'Printer {printer_id}')
    
    # Получаем температуру
    temp_resp = send_gcode(ip, port, "M105", timeout)
    nozzle, bed = parse_temperature(temp_resp)
    
    # Получаем прогресс
    progress_resp = send_gcode(ip, port, "M27", timeout)
    progress, progress_type = parse_progress(progress_resp)
    
    # Определяем статус
    if not temp_resp and not progress_resp:
        status = "🔴 OFFLINE"
    elif progress == "-":
        status = "🟡 IDLE"
    elif "%" in progress:
        status = "🟢 PRINTING"
    else:
        status = "🟡 UNKNOWN"
    
    return {
        'id': printer_id,
        'name': printer_name,
        'ip': ip,
        'status': status,
        'nozzle': nozzle,
        'bed': bed,
        'progress': progress
    }

# ======================================
# ОСНОВНАЯ ФУНКЦИЯ
# ======================================
def main():
    # Загружаем конфиг
    config = load_config()
    printers = config.get('printers', [])
    settings = config.get('settings', {})
    timeout = settings.get('timeout', 3)
    show_disabled = settings.get('show_disabled', False)
    
    if not printers:
        print("❌ Нет принтеров в конфиге!")
        return
    
    # Фильтруем только включенные принтеры
    active_printers = [p for p in printers if p.get('enabled', True)]
    
    if not active_printers:
        print("❌ Нет активных принтеров!")
        return
    
    # Заголовок
    print(f"\n📊 МОНИТОРИНГ ПРИНТЕРОВ - {datetime.now().strftime('%H:%M:%S')}")
    print("=" * 80)
    
    # Для каждого принтера получаем статус
    results = []
    for printer in active_printers:
        status = get_printer_status(printer, timeout)
        results.append(status)
    
    # Сортируем по ID
    results.sort(key=lambda x: x['id'])
    
    # Выводим одной строкой на принтер
    for r in results:
        # Формат: [ID] Статус | Имя | IP | Nozzle/Bed | Прогресс
        print(f"[{r['id']:2d}] {r['status']:12} | {r['name']:15} | {r['ip']:15} | "
              f"🌡️ {r['nozzle']:>3}°C/{r['bed']:>3}°C | 📈 {r['progress']:>8}")
    
    print("=" * 80)

if __name__ == "__main__":
    main()