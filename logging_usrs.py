import logging
from pathlib import Path


# Папка для логов пользователей
Path("user_logs").mkdir(exist_ok=True)


def setup_user_logger(user_id):
    """Настройка отдельного логгера для пользователя"""
    logger = logging.getLogger(f"user_{user_id}")
    logger.setLevel(logging.INFO)

    # Удаляем старые обработчики если есть
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # Файловый обработчик
    file_handler = logging.FileHandler(
        filename=f"user_logs/user_{user_id}.log",
        encoding='utf-8'
    )
    file_handler.setFormatter(logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s"
    ))

    logger.addHandler(file_handler)
    return logger