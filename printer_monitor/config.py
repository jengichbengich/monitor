import json
import os

CONFIG_FILE = 'config.json'

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "printers": {},
        "monitoring": {
            "data_update_interval": 2,
            "ui_refresh_interval": 1,
            "offline_timeout": 10
        },
        "display": {
            "mode": "compact",
            "show_emojis": True
        },
        "log_file": "printer_status.log"
    }

def save_config(config):
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=4)