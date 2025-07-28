import requests
from settings import webhook_url
from typing import Any
from pathlib import Path

def parse_user_logs(user_id: int) -> list[Any] | str:
    """Парсинг лог-файла пользователя в список словарей"""
    log_file = Path(f"user_logs/user_{user_id}.log")
    log_file_text = log_file.read_text(encoding='utf-8')
    if not log_file.exists():
        return []
    return log_file_text

async def create_lead(normalized, name, last_name, user, user_id):
    text_log = parse_user_logs(user_id)
    # Метод API для создания лида
    method = 'crm.lead.add'
    # Данные лида
    lead_data = {
        'FIELDS': {
            'TITLE': f'{name} ТГ Бот',
            'COMMENTS': f'Связаться через ТГ t.me/{user}\n'
                        f'ID Пратнёрской программы: {user_id}\n\n'
                        f'{text_log}',
            'NAME': f'{name}',
            'LAST_NAME': f'{last_name}',
            'EMAIL': [{
                'VALUE': 'test@mail.ru',
                'VALUE_TYPE': 'WORK'
            }],
            'PHONE': [{
                'VALUE': f'{normalized}',
                'VALUE_TYPE': 'WORK'
            }]
        }
    }

    # Отправка запроса
    response = requests.post(
        f"{webhook_url}{method}",
        json=lead_data
    )

    # Обработка ответа
    if response.status_code == 200:
        result = response.json()
        print("Лид успешно создан:")
        print(result)
    else:
        print(f"Ошибка при создании лида: {response.status_code}")
        print(response.text)

async def create_lead_used_car(normalized, name, last_name, user, user_id, comments):
    text_log = parse_user_logs(user_id)
    # Метод API для создания лида
    method = 'crm.lead.add'
    # Данные лида
    lead_data = {
        'FIELDS': {
            'TITLE': f'{name} ТГ Бот c пробегом',
            'COMMENTS': f'Запрос клиента: {comments}\n\n'
                        f'Связаться через ТГ t.me/{user}\n'
                        f'ID Пратнёрской программы: {user_id}\n\n'
                        f'{text_log}',
            'NAME': f'{name}',
            'LAST_NAME': f'{last_name}',
            'EMAIL': [{
                'VALUE': 'test@mail.ru',
                'VALUE_TYPE': 'WORK'
            }],
            'PHONE': [{
                'VALUE': f'{normalized}',
                'VALUE_TYPE': 'WORK'
            }]
        }
    }

    # Отправка запроса
    response = requests.post(
        f"{webhook_url}{method}",
        json=lead_data
    )

    # Обработка ответа
    if response.status_code == 200:
        result = response.json()
        print("Лид успешно создан:")
        print(result)
    else:
        print(f"Ошибка при создании лида: {response.status_code}")
        print(response.text)