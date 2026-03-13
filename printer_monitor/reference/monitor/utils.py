import json
from datetime import datetime
from typing import Dict, Any, Optional

def parse_printer_message(data: Dict[str, Any]) -> Dict[str, Any]:
    """Парсинг сообщения от принтера в человекочитаемый формат"""
    parsed = {}
    
    for key, value in data.items():
        if key == 'printFileName' and value:
            parsed[key] = value.split('/')[-1]
        elif key in ('printLeftTime', 'printJobTime') and value:
            hours = value // 3600
            minutes = (value % 3600) // 60
            seconds = value % 60
            parsed[key] = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        elif key == 'printProgress' and value is not None:
            parsed[key] = f"{value:.1f}%"
        elif key in ('nozzleTemp', 'bedTemp0') and value:
            try:
                parsed[key] = f"{float(value):.1f}°C"
            except:
                parsed[key] = value
        else:
            parsed[key] = value
    
    return parsed

def format_printer_status(printer, fields: list, show_emojis: bool = True) -> str:
    """Форматирование статуса принтера для вывода (подробный режим)"""
    
    # Символы с эмодзи или без
    if show_emojis:
        online_symbol = "🟢"
        offline_symbol = "🔴"
        no_data_symbol = "🟡"
        printer_icon = "🖨️"
        time_icon = "⏱️"
        status_icon = "📊"
        line = "="
    else:
        online_symbol = "[ON]"
        offline_symbol = "[OFF]"
        no_data_symbol = "[NO]"
        printer_icon = "[PRN]"
        time_icon = "[TIME]"
        status_icon = "[STAT]"
        line = "-"
    
    if not printer.online:
        return (f"\n{line*50}\n"
                f"{printer_icon}  Принтер #{printer.number} ({printer.ip})\n"
                f"{offline_symbol} ОФЛАЙН\n"
                f"{time_icon}  Последнее обновление: {printer.last_seen or 'никогда'}")
    
    if not printer.state:
        return (f"\n{line*50}\n"
                f"{printer_icon}  Принтер #{printer.number} ({printer.ip})\n"
                f"{no_data_symbol} НЕТ ДАННЫХ")
    
    parsed = parse_printer_message(printer.state)
    lines = [
        f"\n{line*50}",
        f"{printer_icon}  Принтер #{printer.number} ({printer.ip})",
        f"{time_icon}  Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"{status_icon} Статус: {printer.get_status_text().upper()}"
    ]
    
    for field in fields:
        if field == 'state':
            continue
        if field in parsed:
            lines.append(f"   {field}: {parsed[field]}")
        elif field in printer.state:
            lines.append(f"   {field}: {printer.state[field]}")
    
    return '\n'.join(lines)

def format_compact_line(printer, config=None) -> str:
    """Форматирует состояние принтера в одну строку (компактный режим)
    
    Args:
        printer: объект принтера
        config: объект конфига (для настроек отображения)
    """
    
    # Определяем, использовать ли эмодзи
    show_emojis = True
    if config and hasattr(config, 'show_emojis'):
        show_emojis = config.show_emojis
    
    # Статус ONLINE/OFFLINE
    if not printer.online:
        if show_emojis:
            return f"🔴 #{printer.number:2} {printer.ip:15} 🔴 OFFLINE"
        else:
            return f"[OFF] #{printer.number:2} {printer.ip:15} OFFLINE"
    
    state = printer.state
    
    # Получаем статус через метод
    status_text = printer.get_status_text()
    
    # Иконки для разных статусов
    if show_emojis:
        status_map = {
            'printing': '🟢',
            'idle': '⏸️',
            'paused': '⏸️',
            'complete': '✅',
            'error': '❌',
            'unknown': '❓'
        }
        status_icon = status_map.get(status_text, '❓')
    else:
        status_map = {
            'printing': '[>]',
            'idle': '[-]',
            'paused': '[||]',
            'complete': '[V]',
            'error': '[X]',
            'unknown': '[?]'
        }
        status_icon = status_map.get(status_text, '[?]')
    
    # Прогресс
    progress = state.get('printProgress')
    progress_str = f"{progress:5.1f}%" if progress is not None else "  ---"
    
    # Температуры
    nozzle = state.get('nozzleTemp', '---')
    bed = state.get('bedTemp0', '---')
    
    # Приводим температуры к float для красивого вывода
    try:
        nozzle_val = float(nozzle) if nozzle != '---' else 0
        bed_val = float(bed) if bed != '---' else 0
        
        if show_emojis:
            temp_str = f"{nozzle_val:5.1f}°C/{bed_val:5.1f}°C"
        else:
            temp_str = f"{nozzle_val:5.1f}C/{bed_val:5.1f}C"
    except:
        temp_str = f"{str(nozzle):5}/{str(bed):5}"
    
    # Имя файла (обрезаем)
    filename = state.get('printFileName', '')
    if filename:
        filename = filename.split('/')[-1]  # только имя файла
        if len(filename) > 20:
            filename = filename[:17] + "..."
    else:
        filename = "-"
    
    # Слои
    current_layer = state.get('layer', '---')
    total_layer = state.get('TotalLayer', '---')
    layer_str = f"{current_layer}/{total_layer}"
    
    # Время
    elapsed = state.get('printJobTime', 0)
    remaining = state.get('printLeftTime', 0)
    
    def fmt_time(seconds):
        if not seconds:
            return "--:--"
        h = seconds // 3600
        m = (seconds % 3600) // 60
        return f"{h:2d}:{m:02d}"
    
    time_str = f"{fmt_time(elapsed)}/{fmt_time(remaining)}"
    
    # Собираем строку
    return (f"{status_icon} #{printer.number:2} {printer.ip:15} "
            f"{progress_str} {temp_str} "
            f"{layer_str:10} {time_str:12} "
            f"{filename}")

def log_to_file(filename: str, printer, data: dict = None):
    """Запись в лог-файл"""
    log_entry = {
        'timestamp': datetime.now().isoformat(),
        'printer_number': printer.number,
        'ip': printer.ip,
        'online': printer.online,
        'data': data or printer.state
    }
    
    with open(filename, 'a', encoding='utf-8') as f:
        f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')

def format_time_delta(seconds: Optional[int]) -> str:
    """Форматирует количество секунд в читаемый вид"""
    if not seconds:
        return "--:--"
    
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    seconds = seconds % 60
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    else:
        return f"{minutes:02d}:{seconds:02d}"

def get_status_icon(status_text: str, show_emojis: bool = True) -> str:
    """Возвращает иконку для статуса"""
    if show_emojis:
        icons = {
            'printing': '🟢',
            'idle': '⏸️',
            'paused': '⏸️',
            'complete': '✅',
            'error': '❌',
            'unknown': '❓'
        }
    else:
        icons = {
            'printing': '[>]',
            'idle': '[-]',
            'paused': '[||]',
            'complete': '[V]',
            'error': '[X]',
            'unknown': '[?]'
        }
    
    return icons.get(status_text, icons['unknown'])