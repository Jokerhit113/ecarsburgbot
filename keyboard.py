import openpyxl
from aiogram.utils.keyboard import InlineKeyboardBuilder


def load_fresh_data():
    book = openpyxl.load_workbook("price.xlsx", read_only=True)
    sheet = book.active

    data = {}
    for row in sheet.iter_rows(min_row=2, values_only=True):
        if not row[0]:
            continue

        brand = row[0]
        model = row[1] if row[1] else "Не указана"
        trim = row[2] if row[2] else "Не указана"

        if brand not in data:
            data[brand] = {}
        if model not in data[brand]:
            data[brand][model] = []

        data[brand][model].append({
            "trim": trim,
            "drive": row[3] if row[3] else "Не указан",
            "engine": row[4] if row[4] else "Не указан",
            "price": row[5] if row[5] else "Не указана",
        })

    book.close()
    return data


def build_keyboard(items, back_callback=None, no_car_btn=False):
    builder = InlineKeyboardBuilder()
    for item in items:
        builder.button(text=item, callback_data=item)

    if no_car_btn:
        builder.button(text="🚫 Нет нужного Авто", callback_data="no_car")
        builder.button(text="Вернуться в меню", callback_data="back_to_menu")


    if back_callback:
        builder.button(text="← Назад", callback_data=back_callback)

    builder.adjust(2, repeat=True)
    return builder.as_markup()
