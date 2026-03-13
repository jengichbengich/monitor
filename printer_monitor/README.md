# Printer Monitor

A Python application to monitor Creality K1/K1 Max and Flashforge Adventurer 5M 3D printers.

## Features

- Monitor Creality printers via WebSocket (port 9999)
- Monitor Flashforge printers via TCP (port 8899)
- CLI interface
- Interactive menu
- Asynchronous operations with error handling and reconnection

## Installation

1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

2. Run the application:
   ```
   python main.py
   ```

## Usage

### CLI Commands

- Add a printer: `python main.py add --type creality --ip 192.168.1.100 --name MyPrinter`
- List printers: `python main.py list`
- Remove a printer: `python main.py remove --name MyPrinter`
- Start monitoring: `python main.py monitor`
- Interactive menu: `python main.py menu`

### Supported Printers

- Creality K1/K1 Max: WebSocket connection on port 9999
- Flashforge Adventurer 5M: TCP connection on port 8899

## Configuration

Printers are stored in `config.json`. The application automatically loads and saves configuration.