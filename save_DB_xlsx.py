import requests
from settings import YANDEX_TOKEN_ECARSBURG


async def download_price():
    headers = {"Authorization": f"OAuth {YANDEX_TOKEN_ECARSBURG}"}

    # 1. Получаем ссылку для скачивания
    response = requests.get(
        "https://cloud-api.yandex.net/v1/disk/resources/download",
        params={"path": "/price.xlsx"},
        headers=headers
    )

    # 2. Скачиваем файл
    if response.status_code == 200:
        download_url = response.json()["href"]
        file_data = requests.get(download_url).content
        with open("price.xlsx", "wb") as f:
            f.write(file_data)
        print("Файл скачан!")
    else:
        print("Ошибка:", response.json())
