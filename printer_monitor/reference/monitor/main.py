#!/usr/bin/env python3
import asyncio
import argparse
import logging
import sys
import os
import time
from datetime import datetime
from typing import Optional

from config import Config
from printer_manager import PrinterManager
from scanner import NetworkScanner
from monitor import MonitorManager
from utils import format_printer_status, format_compact_line

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('monitor.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Глобальные объекты
config = Config()
printer_manager = PrinterManager(config)
monitor_manager = MonitorManager(printer_manager, config, quiet=True)

def clear_screen():
    """Очистка экрана"""
    if sys.platform == 'win32':
        os.system('cls')
    else:
        print("\033c", end="")

def print_current_status(printers, config):
    """Вывод текущего статуса всех принтеров"""
    # Шапка
    print(f"📊 Creality Printer Monitor | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 100)
    
    if not printers:
        print("❌ Нет добавленных принтеров. Добавьте через: python main.py add IP")
    else:
        # Заголовки
        print(f"{'':2} {'#':2} {'IP':15} {'PROG':6} {'TEMP':14} {'СЛОЙ':10} {'ВРЕМЯ':12} ФАЙЛ")
        print("-" * 100)
        
        # Выводим каждого принтера одной строкой
        for printer in printers:
            line = format_compact_line(printer, config)
            print(line)
    
    print("-" * 100)

async def cmd_scan(args):
    """Команда сканирования"""
    scanner = NetworkScanner(timeout=args.timeout)
    
    print(f"\n🔍 Сканирование {args.base_ip}{args.start}-{args.end}")
    print(f"⏱️  Таймаут: {args.timeout} сек")
    print("-" * 50)
    
    def progress_callback(percent, current, total, found=False, ip=None):
        if found:
            print(f"\n✅ НАЙДЕН: {ip}")
        else:
            print(f"⏳ Прогресс: {percent:.1f}% ({current}/{total})", end='\r')
    
    found = await scanner.scan_range(
        args.base_ip, args.start, args.end,
        progress_callback=progress_callback
    )
    
    print("\n" + "="*50)
    print(f"📊 Найдено принтеров: {len(found)}")
    
    if found:
        print("\nСписок найденных принтеров:")
        for i, ip in enumerate(found, 1):
            print(f"  {i}. {ip}")
        
        if args.auto_add:
            response = input("\nДобавить все найденные принтеры? (y/n): ")
            if response.lower() == 'y':
                for ip in found:
                    if not printer_manager.get_by_ip(ip):
                        printer = printer_manager.add(ip)
                        print(f"  ➕ Добавлен принтер #{printer.number}: {ip}")

async def cmd_list(args):
    """Команда показа списка"""
    printers = printer_manager.get_all_sorted()
    
    if not printers:
        print("\n📋 Нет сохраненных принтеров")
        return
    
    print("\n" + "="*60)
    print(f"📋 СПИСОК ПРИНТЕРОВ ({len(printers)})")
    print("="*60)
    
    for printer in printers:
        status = "🟢 ONLINE" if printer.online else "🔴 OFFLINE"
        last_seen = printer.last_seen.strftime('%H:%M:%S') if printer.last_seen else 'никогда'
        
        print(f"#{printer.number} {status}")
        print(f"   IP: {printer.ip}")
        print(f"   Последнее обновление: {last_seen}")
        if printer.online and printer.state:
            print(f"   Статус печати: {printer.get_status_text()}")
            progress = printer.state.get('printProgress')
            if progress is not None:
                print(f"   Прогресс: {progress:.1f}%")
        print()

async def cmd_add(args):
    """Команда добавления принтера"""
    printer = printer_manager.add(args.ip, args.number)
    print(f"✅ Добавлен принтер #{printer.number}: {printer.ip}")
    
    if args.start_monitoring:
        await monitor_manager.start_one(printer.ip)
        print(f"▶️  Мониторинг запущен")

async def cmd_remove(args):
    """Команда удаления принтера"""
    # Останавливаем мониторинг если был
    if args.printer in printer_manager.printers:
        await monitor_manager.stop_one(args.printer)
    elif args.printer in printer_manager.by_number:
        ip = printer_manager.by_number[args.printer]
        await monitor_manager.stop_one(ip)
    
    if printer_manager.remove(args.printer):
        print(f"✅ Принтер удален")
    else:
        print(f"❌ Принтер {args.printer} не найден")

async def cmd_monitor(args):
    """Команда запуска мониторинга (старая)"""
    print("🚀 Запуск мониторинга принтеров")
    
    # Показываем список
    await cmd_list(args)
    
    # Запускаем мониторинг
    await monitor_manager.start_all()
    
    # Держим программу запущенной
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\n👋 Останавливаю мониторинг...")
        await monitor_manager.stop_all()

async def cmd_compact(args):
    """Команда компактного вывода в консоль"""
    print("📊 ЗАПУСК КОМПАКТНОГО МОНИТОРИНГА")
    print("=" * 100)
    
    # Запускаем мониторинг всех принтеров
    await monitor_manager.start_all()
    
    try:
        while True:
            # Очищаем экран
            if not args.no_clear:
                clear_screen()
            
            # Выводим статус
            printers = printer_manager.get_all_sorted()
            print_current_status(printers, config)
            
            print(f"🔄 Обновление каждые {args.interval} сек | Ctrl+C для выхода")
            
            await asyncio.sleep(args.interval)
            
    except KeyboardInterrupt:
        print("\n👋 Остановка...")
        await monitor_manager.stop_all()

async def run_compact_monitor():
    """Компактный мониторинг с настройками из конфига"""
    
    # Флаг для отслеживания обновлений данных
    data_updated = False
    
    def on_data_update(printer):
        """Колбэк при обновлении данных принтера"""
        nonlocal data_updated
        data_updated = True
    
    # Добавляем глобальный колбэк
    monitor_manager.add_global_callback(on_data_update)
    
    # Запускаем мониторинг всех принтеров
    await monitor_manager.start_all()
    
    # Интервалы из конфига
    ui_interval = config.ui_refresh_interval
    refresh_on_data = config.refresh_on_data
    
    last_update = 0
    
    try:
        while True:
            current_time = time.time()
            
            # Обновляем экран если:
            # 1. Прошёл интервал обновления ИЛИ
            # 2. Пришли новые данные и включено refresh_on_data
            if (current_time - last_update >= ui_interval) or \
               (refresh_on_data and data_updated):
                
                clear_screen()
                printers = printer_manager.get_all_sorted()
                print_current_status(printers, config)
                
                # Показываем информацию об интервалах
                print(f"📡 Обновление данных: каждые {config.data_update_interval}с", end=" | ")
                print(f"🖥️  Обновление экрана: {ui_interval}с", end="")
                if refresh_on_data:
                    print(" + по данным")
                else:
                    print()
                print(f"💾 Логирование: каждые {config.log_interval}с | Ctrl+C для выхода")
                
                last_update = current_time
                data_updated = False
            
            await asyncio.sleep(0.1)
            
    except KeyboardInterrupt:
        print("\n👋 Остановка...")
        await monitor_manager.stop_all()

async def run_rich_monitor():
    """Rich-мониторинг (заглушка, будет реализован позже)"""
    print("🔄 Запуск Rich-мониторинга...")
    print("Эта функция будет доступна после установки библиотеки rich")
    print("pip install rich")
    await asyncio.sleep(2)

async def cmd_start(args):
    """Единая команда запуска мониторинга"""
    
    print("🔍 ТЕКУЩИЕ НАСТРОЙКИ ИЗ КОНФИГА:")
    print(f"  mode: {config.display.get('mode')}")
    print(f"  ui_refresh_interval: {config.ui_refresh_interval}")
    print(f"  data_update_interval: {config.data_update_interval}")
    print(f"  show_emojis: {config.show_emojis}")
    print(f"  refresh_on_data: {config.refresh_on_data}")
    print("=" * 60)
    
    # Переопределяем режим если указан в командной строке
    if args.mode:
        config.data['display']['mode'] = args.mode
        config.save()
        print(f"✅ Режим принудительно изменен на: {args.mode}")
    
    # Получаем режим из конфига
    display_mode = config.display.get('mode', 'compact')
    
    print(f"🚀 Запуск мониторинга в режиме: {display_mode}")
    print("=" * 60)
    
    # Запускаем соответствующий режим
    if display_mode == 'rich':
        try:
            from rich.console import Console
            console = Console()
            print("✅ Rich-режим доступен")
            await run_rich_monitor()
        except ImportError:
            print("❌ Библиотека rich не установлена!")
            print("Установите: pip install rich")
            print("Запускаю компактный режим...")
            await run_compact_monitor()
    else:  # compact по умолчанию
        await run_compact_monitor()

def main():
    parser = argparse.ArgumentParser(description='Мониторинг принтеров Creality')
    subparsers = parser.add_subparsers(dest='command', help='Команды')
    
    # scan
    scan_parser = subparsers.add_parser('scan', help='Сканировать сеть')
    scan_parser.add_argument('--base-ip', default='192.168.1.', help='Базовый IP')
    scan_parser.add_argument('--start', type=int, default=1, help='Начальный октет')
    scan_parser.add_argument('--end', type=int, default=254, help='Конечный октет')
    scan_parser.add_argument('--timeout', type=int, default=2, help='Таймаут (сек)')
    scan_parser.add_argument('--auto-add', action='store_true', help='Авто-добавление')
    scan_parser.set_defaults(func=cmd_scan)
    
    # list
    list_parser = subparsers.add_parser('list', help='Показать список принтеров')
    list_parser.set_defaults(func=cmd_list)
    
    # add
    add_parser = subparsers.add_parser('add', help='Добавить принтер')
    add_parser.add_argument('ip', help='IP адрес')
    add_parser.add_argument('--number', '-n', help='Номер принтера')
    add_parser.add_argument('--start-monitoring', action='store_true', help='Запустить мониторинг')
    add_parser.set_defaults(func=cmd_add)
    
    # remove
    remove_parser = subparsers.add_parser('remove', help='Удалить принтер')
    remove_parser.add_argument('printer', help='IP или номер')
    remove_parser.set_defaults(func=cmd_remove)
    
    # monitor (старая команда, оставлена для совместимости)
    monitor_parser = subparsers.add_parser('monitor', help='Запустить мониторинг (старый режим)')
    monitor_parser.set_defaults(func=cmd_monitor)
    
    # compact (старая команда, оставлена для совместимости)
    compact_parser = subparsers.add_parser('compact', help='Компактный мониторинг (старый режим)')
    compact_parser.add_argument('--interval', '-i', type=int, default=2, help='Интервал обновления (сек)')
    compact_parser.add_argument('--no-clear', action='store_true', help='Не очищать экран')
    compact_parser.set_defaults(func=cmd_compact)
    
    # Новая единая команда start
    start_parser = subparsers.add_parser('start', help='Запустить мониторинг с настройками из конфига')
    start_parser.add_argument('--mode', choices=['compact', 'rich'], 
                             help='Режим отображения (переопределяет конфиг)')
    start_parser.set_defaults(func=cmd_start)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Запускаем команду
    asyncio.run(args.func(args))

if __name__ == "__main__":
    main()