# ИТ-справочник (Django)

Интерактивный справочник по информационным технологиям: разделы и статьи, поиск,
аккаунты, закладки и прогресс, добавление своих статей с иллюстрациями, видео, тест, админ-панель.

## Запуск (Windows)

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations wiki
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver
```

Откройте http://127.0.0.1:8000/ . Админ-панель: http://127.0.0.1:8000/admin/

На macOS/Linux вместо `venv\Scripts\activate` выполните `source venv/bin/activate`.

## Что где

| Что | Где |
|---|---|
| Разделы, статьи, вопросы теста, видео | `/admin/` или кнопки на сайте |
| Начальные данные (66 статей, 11 вопросов) | `wiki/data/*.json`, загружаются командой `seed` |
| Видео | ссылка YouTube/RuTube/Vimeo или файл mp4/webm: страница «Видео» или админка |
| Оформление | `wiki/static/wiki/style.css` |
| Шаблоны страниц | `wiki/templates/` |

Проверка работоспособности: `python manage.py test` (создаёт временную базу и прогоняет основные сценарии).

Команду `seed` можно запускать повторно: уже существующие записи она не дублирует.

## Лимиты загрузки

Настраиваются в `itref/settings.py`:

| Файл | Параметр | Сейчас |
|---|---|---|
| Видео (mp4, webm) | `MAX_VIDEO_MB` | 20 МБ |
| Иллюстрация к статье | `MAX_IMAGE_MB` | 5 МБ |

## Обновление существующей установки

После замены файлов выполните `python manage.py makemigrations wiki`, затем `python manage.py migrate`
и `python manage.py seed` (команда догрузит новые вопросы теста и подробные тексты статей, ваши данные не удалит).
