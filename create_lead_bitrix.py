import requests

from db_refs import Session, User
from settings import webhook_url
from typing import Any
from pathlib import Path


async def get_ref_info(user_id):
    text_1 = "_"
    text_2 = "_"
    text_3 = "_"
    with Session() as session:
        user = session.query(User).filter(User.user_id == user_id).first()
        referal = session.query(User).filter(User.user_id == user.referrer_id).first()
        if not referal:
            text = "Покупатель подключился к Боту без реферальной ссылки"
        else:
            text = (
                f"Прямой контакт передал:\n"
                f"ID: {referal.user_id}\n"
                f"@{referal.username or ''}\n"
                f"+{referal.phone or 'Номер телефона не подтверждён'}\n"
                f"{referal.full_name or ''}\n"
            )

            referal_1 = session.query(User).filter(User.user_id == referal.referrer_id).first()
            if referal_1:
                text_1 = (
                    f"1 Уровень\n"
                    f"ID: {referal_1.user_id}\n"
                    f"@{referal_1.username or ''}\n"
                    f"+{referal_1.phone or 'Номер телефона не подтверждён'}\n"
                    f"{referal_1.full_name or ''}\n"
                )

                referal_2 = session.query(User).filter(User.user_id == referal_1.referrer_id).first()
                if referal_2:
                    text_2 = (
                        f"2 Уровень\n"
                        f"ID: {referal_2.user_id}\n"
                        f"@{referal_2.username or ''}\n"
                        f"+{referal_2.phone or 'Номер телефона не подтверждён'}\n"
                        f"{referal_2.full_name or ''}\n"
                    )

                    referal_3 = session.query(User).filter(User.user_id == referal_2.referrer_id).first()
                    if referal_3:
                        text_3 = (
                            f"3 Уровень\n"
                            f"ID: {referal_3.user_id}\n"
                            f"@{referal_3.username or ''}\n"
                            f"+{referal_3.phone or 'Номер телефона не подтверждён'}\n"
                            f"{referal_3.full_name or ''}\n"
                        )
        return(f"{text}"
               f"{text_1}"
               f"{text_2}"
               f"{text_3}")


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
                        f'{await get_ref_info(user_id)}\n\n'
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
                        f'{await get_ref_info(user_id)}\n\n'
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