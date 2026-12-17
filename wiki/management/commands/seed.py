import json
from pathlib import Path

from django.core.management.base import BaseCommand

from wiki.icons import CATEGORY_DEFAULT
from wiki.models import Article, Category, Choice, Question

DATA = Path(__file__).resolve().parent.parent.parent / 'data'

CATEGORIES = [
    ('Железо', 'zhelezo', '#b45309', 'Компоненты компьютера и устройства'),
    ('ПО и ОС', 'po-i-os', '#1d4ed8', 'Программы, системы и лицензии'),
    ('Сети', 'seti', '#0e7490', 'Интернет, адреса и протоколы'),
    ('Данные', 'dannye', '#6d28d9', 'Базы данных, форматы и хранение'),
    ('Безопасность', 'bezopasnost', '#b91c1c', 'Защита данных и пользователей'),
    ('ИИ и медиа', 'ii-i-media', '#be185d', 'Нейросети, графика и видео'),
]
DEMOS = {'DNS': 'request', 'Растр и вектор': 'raster'}


class Command(BaseCommand):
    help = 'Загружает разделы, статьи и вопросы теста (можно запускать повторно).'

    def handle(self, *args, **options):
        cats = {}
        for i, (name, slug, color, desc) in enumerate(CATEGORIES):
            cats[name], _ = Category.objects.update_or_create(
                name=name, defaults={'slug': slug, 'color': color, 'order': i, 'description': desc,
                                     'icon': CATEGORY_DEFAULT[name]})
        n = 0
        for row in json.loads((DATA / 'articles.json').read_text(encoding='utf8')):
            art, created = Article.objects.get_or_create(
                title=row['title'],
                defaults={'category': cats[row['category']], 'definition': row['definition'],
                          'example': row['example'], 'demo': DEMOS.get(row['title'], '')})
            n += created
        # подробные тексты: заполняем только пустые, чтобы не затирать правки
        b = 0
        for title, body in json.loads((DATA / 'bodies.json').read_text(encoding='utf8')).items():
            art = Article.objects.filter(title=title).first()
            if art and not art.body:
                art.body = body
                art.save()
                b += 1
        # вопросы: новые создаём, у существующих обновляем пояснение и связь со статьёй
        m = 0
        for row in json.loads((DATA / 'questions.json').read_text(encoding='utf8')):
            q, created = Question.objects.get_or_create(text=row['text'])
            q.explanation = row.get('explanation', '')
            q.article = Article.objects.filter(title=row.get('article', '')).first()
            q.save()
            if created:
                for c in row['choices']:
                    Choice.objects.create(question=q, text=c['text'], is_correct=c['correct'])
                m += 1
        self.stdout.write(self.style.SUCCESS(f'Готово: новых статей {n}, подробных текстов {b}, новых вопросов {m}.'))
