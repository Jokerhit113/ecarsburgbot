import requests

from xml.etree import ElementTree as ET


def get_cbr_currency_rate(currency_code="CNY"):
    url = "https://www.cbr.ru/scripts/XML_daily.asp"
    response = requests.get(url)
    if response.status_code != 200:
        return None

    root = ET.fromstring(response.content)
    for valute in root.findall("Valute"):
        char_code = valute.find("CharCode").text
        if char_code == currency_code:
            value = valute.find("Value").text
            nominal = valute.find("Nominal").text
            return float(value.replace(",", ".")) / float(nominal)
    return None
