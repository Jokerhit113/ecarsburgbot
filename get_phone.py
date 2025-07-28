import re


# Валидация номера
def validate_phone(phone: str) -> bool:
    """Проверяет формат номера: +7 и 10 цифр или 11 цифр без кода страны"""
    pattern = r'^(\+7\d{10}|8\d{10}|\d{11})$'
    return bool(re.match(pattern, phone))


# Нормализация номера
def normalize_phone(phone: str) -> str:
    """Приводит номер к формату +7XXXXXXXXXX"""
    digits = re.sub(r'\D', '', phone)
    if digits.startswith('8'):
        return '+7' + digits[1:]
    elif digits.startswith('7'):
        return '+' + digits
    elif len(digits) == 10:
        return '+7' + digits
    return phone
