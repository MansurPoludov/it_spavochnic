"""Набор простых SVG-иконок и подбор иконки по названию термина."""
import re

_P = {
    'cpu': "<rect x='13' y='13' width='22' height='22'/><rect x='19' y='19' width='10' height='10'/><path d='M18 6v7M24 6v7M30 6v7M18 35v7M24 35v7M30 35v7M6 18h7M6 24h7M6 30h7M35 18h7M35 24h7M35 30h7'/>",
    'ram': "<rect x='5' y='16' width='38' height='16'/><path d='M10 32v5M16 32v5M22 32v5M28 32v5M34 32v5M10 21h5v6h-5zM19 21h5v6h-5zM28 21h5v6h-5z'/>",
    'disk': "<rect x='8' y='10' width='32' height='28' rx='3'/><circle cx='24' cy='24' r='8'/><circle cx='24' cy='24' r='2'/>",
    'mon': "<rect x='6' y='9' width='36' height='24'/><path d='M18 40h12M24 33v7'/>",
    'gear': "<circle cx='24' cy='24' r='6'/><path d='M24 6v6M24 36v6M6 24h6M36 24h6M11 11l4 4M33 33l4 4M37 11l-4 4M15 33l-4 4'/>",
    'cloud': "<path d='M14 36a8 8 0 0 1-1-16 11 11 0 0 1 21-2 9 9 0 0 1 1 18z'/>",
    'wifi': "<path d='M6 20a26 26 0 0 1 36 0M12 27a17 17 0 0 1 24 0M18 34a8 8 0 0 1 12 0'/><circle cx='24' cy='40' r='2'/>",
    'net': "<circle cx='24' cy='10' r='4'/><circle cx='10' cy='36' r='4'/><circle cx='38' cy='36' r='4'/><path d='M24 14v8M24 22L12 33M24 22l12 11'/>",
    'globe': "<circle cx='24' cy='24' r='17'/><path d='M7 24h34M24 7c-8 9-8 25 0 34M24 7c8 9 8 25 0 34'/>",
    'srv': "<rect x='8' y='9' width='32' height='12'/><rect x='8' y='27' width='32' height='12'/><path d='M14 15h2M14 33h2'/>",
    'db': "<ellipse cx='24' cy='12' rx='14' ry='5'/><path d='M10 12v24c0 3 6 5 14 5s14-2 14-5V12M10 24c0 3 6 5 14 5s14-2 14-5'/>",
    'file': "<path d='M8 12h12l4 5h16v21H8z'/>",
    'lock': "<rect x='12' y='21' width='24' height='19' rx='2'/><path d='M17 21v-6a7 7 0 0 1 14 0v6'/><circle cx='24' cy='30' r='2'/>",
    'bug': "<ellipse cx='24' cy='27' rx='9' ry='12'/><path d='M24 15v24M15 22H8M15 31H8M33 22h7M33 31h7M20 11l-3-5M28 11l3-5'/>",
    'mail': "<rect x='6' y='12' width='36' height='24'/><path d='M6 14l18 14 18-14'/>",
    'usr': "<circle cx='24' cy='16' r='7'/><path d='M9 41a15 15 0 0 1 30 0'/>",
    'img': "<rect x='6' y='9' width='36' height='30'/><circle cx='17' cy='19' r='3'/><path d='M6 36l12-10 8 7 6-5 10 9'/>",
    'vid': "<rect x='6' y='10' width='36' height='28' rx='3'/><path d='M20 17l12 7-12 7z'/>",
    'code': "<path d='M17 14L7 24l10 10M31 14l10 10-10 10M27 9l-6 30'/>",
    'ai': "<circle cx='10' cy='14' r='3'/><circle cx='10' cy='34' r='3'/><circle cx='24' cy='10' r='3'/><circle cx='24' cy='24' r='3'/><circle cx='24' cy='38' r='3'/><circle cx='38' cy='24' r='3'/><path d='M13 14l8-4M13 14l8 10M13 34l8-10M13 34l8 4M27 10l8 14M27 24h8M27 38l8-14'/>",
}

NAMES = {
    'cpu': 'Процессор', 'ram': 'Память', 'disk': 'Накопитель', 'mon': 'Устройство',
    'gear': 'Настройки и ПО', 'cloud': 'Облако', 'wifi': 'Беспроводная сеть',
    'net': 'Сеть', 'globe': 'Интернет', 'srv': 'Сервер', 'db': 'База данных',
    'file': 'Файл', 'lock': 'Защита', 'bug': 'Вредоносное ПО', 'mail': 'Почта',
    'usr': 'Пользователь', 'img': 'Изображение', 'vid': 'Видео', 'code': 'Код', 'ai': 'ИИ',
}

ICON_CHOICES = [('', 'Подобрать автоматически')] + [(k, NAMES[k]) for k in _P]

CATEGORY_DEFAULT = {
    'Железо': 'cpu', 'ПО и ОС': 'gear', 'Сети': 'net',
    'Данные': 'db', 'Безопасность': 'lock', 'ИИ и медиа': 'ai',
}

_RULES = [
    (r'процессор|тактов|кэш|видеокарт|материнск', 'cpu'),
    (r'оператив', 'ram'),
    (r'ssd|hdd|резервн', 'disk'),
    (r'периферия|интерфейс|usb', 'mon'),
    (r'драйвер|обновл|установ|виртуал|лиценз|операцион|приложен|блок питан', 'gear'),
    (r'облач', 'cloud'),
    (r'wi.fi|маршрут|роутер', 'wifi'),
    (r'\bip\b|ip-|dns|пропуск|пинг|локальн', 'net'),
    (r'url|браузер|https', 'globe'),
    (r'сервер', 'srv'),
    (r'таблиц|больш|sql|баз', 'db'),
    (r'файл|формат|сжат|метадан|кодиров', 'file'),
    (r'пароль|шифр|хеш|vpn|брандмауэр', 'lock'),
    (r'вирус|вредонос|антивирус', 'bug'),
    (r'фишинг|социальн', 'mail'),
    (r'след|авторск', 'usr'),
    (r'растр|разрешен', 'img'),
    (r'кодек|скринкаст|анимац', 'vid'),
    (r'алгоритм|исходн', 'code'),
    (r'интеллект|нейро|машинн|промпт|генератив|дипфейк', 'ai'),
]


def guess_icon(title, category_name=''):
    t = (title or '').lower()
    for pattern, key in _RULES:
        if re.search(pattern, t):
            return key
    return CATEGORY_DEFAULT.get(category_name, 'file')


def svg(key, size=48):
    body = _P.get(key, _P['file'])
    return (f"<svg viewBox='0 0 48 48' width='{size}' height='{size}' fill='none' stroke='currentColor' "
            f"stroke-width='2' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'>{body}</svg>")
