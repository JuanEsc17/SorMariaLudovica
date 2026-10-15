import logging
from logging.handlers import RotatingFileHandler
import os

def configurar_logging(app):
    os.makedirs("logs", exist_ok=True)
    formatter = logging.Formatter("[%(asctime)s] %(levelname)s: %(message)s")

    # Handler a archivo (máx 5MB, 3 backups)
    file_handler = RotatingFileHandler("logs/app.log", maxBytes=5_000_000, backupCount=3, encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)

    # Handler a consola
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    app.logger.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
    app.logger.addHandler(console_handler)
