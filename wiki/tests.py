import tempfile

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Article, ArticleImage, Bookmark, Category, Question, Video, embed_from_url
from .richtext import render_body

FORMSET = {'img-TOTAL_FORMS': '0', 'img-INITIAL_FORMS': '0', 'img-MIN_NUM_FORMS': '0', 'img-MAX_NUM_FORMS': '1000'}


class SiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed', verbosity=0)
        cls.user = User.objects.create_user('student', password='pass12345!')

    def test_seed_loaded(self):
        self.assertEqual(Article.objects.count(), 66)
        self.assertEqual(Category.objects.count(), 6)

    def test_public_pages_open(self):
        for name in ('home', 'videos', 'quiz', 'search', 'login', 'register'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_category_and_article_pages(self):
        cat = Category.objects.first()
        self.assertEqual(self.client.get(cat.get_absolute_url()).status_code, 200)
        dns = Article.objects.get(title='DNS')
        r = self.client.get(dns.get_absolute_url())
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Как это работает')  # демонстрация подключена

    def test_search_ignores_case_for_cyrillic(self):
        r = self.client.get(reverse('search'), {'q': 'ПРОЦЕССОР'})
        self.assertContains(r, 'Процессор (CPU)')

    def test_adding_requires_login(self):
        r = self.client.get(reverse('article_create'))
        self.assertEqual(r.status_code, 302)
        self.assertIn('/accounts/login/', r['Location'])

    def test_user_can_add_and_edit_own_article(self):
        self.client.login(username='student', password='pass12345!')
        cat = Category.objects.first()
        r = self.client.post(reverse('article_create'), {
            'title': 'Docker', 'category': cat.id, 'icon': '',
            'definition': 'Платформа для запуска приложений в контейнерах.', 'example': '', 'body': '', **FORMSET})
        self.assertEqual(r.status_code, 302)
        a = Article.objects.get(title='Docker')
        self.assertEqual(a.author, self.user)
        r = self.client.post(reverse('article_edit', args=[a.slug]), {
            'title': 'Docker', 'category': cat.id, 'icon': 'srv',
            'definition': 'Обновлённое определение.', 'example': '', 'body': '', **FORMSET})
        self.assertEqual(r.status_code, 302)
        a.refresh_from_db()
        self.assertEqual(a.definition, 'Обновлённое определение.')

    def test_bookmark_toggle(self):
        self.client.login(username='student', password='pass12345!')
        a = Article.objects.get(title='DNS')
        self.client.post(reverse('bookmark', args=[a.slug]))
        self.assertEqual(Bookmark.objects.count(), 1)
        self.client.post(reverse('bookmark', args=[a.slug]))
        self.assertEqual(Bookmark.objects.count(), 0)

    def test_quiz_scoring(self):
        r = self.client.get(reverse('quiz'))
        self.assertEqual(r.status_code, 200)
        r = self.client.post(reverse('quiz'), {'qid': ['1']})
        self.assertContains(r, 'Результат')

    def test_video_url_whitelist(self):
        self.assertEqual(embed_from_url('https://www.youtube.com/watch?v=dQw4w9WgXcQ'),
                         'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ')
        self.assertEqual(embed_from_url('https://youtu.be/dQw4w9WgXcQ'),
                         'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ')
        self.assertEqual(embed_from_url('https://evil.example/watch?v=dQw4w9WgXcQ'), '')

    def test_questions_loaded_with_explanations(self):
        self.assertEqual(Question.objects.count(), 25)
        self.assertFalse(Question.objects.filter(explanation='').exists())

    def test_detailed_text_present(self):
        self.assertTrue(Article.objects.get(title='DNS').body)

    def test_random_article_redirects(self):
        r = self.client.get(reverse('random'))
        self.assertEqual(r.status_code, 302)

    def test_video_size_limit_is_20_mb(self):
        small = Video(title='ok', file=SimpleUploadedFile('a.mp4', b'0' * (19 * 1024 * 1024)))
        small.full_clean()  # 19 МБ допустимо
        big = Video(title='big', file=SimpleUploadedFile('b.mp4', b'0' * (21 * 1024 * 1024)))
        with self.assertRaises(ValidationError) as cm:
            big.full_clean()
        self.assertIn('file', cm.exception.message_dict)

    def test_article_form_can_attach_video_link(self):
        self.client.login(username='student', password='pass12345!')
        cat = Category.objects.first()
        r = self.client.post(reverse('article_create'), {
            'title': 'Kubernetes', 'category': cat.id, 'icon': '', 'definition': 'Оркестратор контейнеров.',
            'example': '', 'body': '', 'video_url': 'https://youtu.be/dQw4w9WgXcQ', **FORMSET})
        self.assertEqual(r.status_code, 302)
        a = Article.objects.get(title='Kubernetes')
        self.assertEqual(a.videos.count(), 1)
        self.assertIn('youtube-nocookie.com', a.videos.first().embed_url)

    def test_article_form_rejects_unknown_video_host(self):
        self.client.login(username='student', password='pass12345!')
        cat = Category.objects.first()
        r = self.client.post(reverse('article_create'), {
            'title': 'Git', 'category': cat.id, 'icon': '', 'definition': 'Система контроля версий.',
            'example': '', 'body': '', 'video_url': 'https://evil.example/v/123', **FORMSET})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Article.objects.filter(title='Git').exists())

    def test_video_page_preselects_article(self):
        self.client.login(username='student', password='pass12345!')
        a = Article.objects.get(title='DNS')
        r = self.client.get(reverse('video_add'), {'article': a.id})
        self.assertEqual(r.status_code, 200)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class RichTextTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cat = Category.objects.create(name='Тест', slug='test')

    def make(self, body):
        return Article.objects.create(title='Статья', category=self.cat, definition='d', body=body)

    def test_formatting_and_escaping(self):
        a = self.make('## Заголовок\n\nТекст **жирный** <script>alert(1)</script>\n\n- один\n- два\n\n> цитата')
        html = render_body(a)['html']
        self.assertIn('<h2>Заголовок</h2>', html)
        self.assertIn('<strong>жирный</strong>', html)
        self.assertIn('<ul><li>один</li><li>два</li></ul>', html)
        self.assertIn('<blockquote>', html)
        self.assertNotIn('<script>', html)

    def test_image_placeholder_inserts_figure(self):
        a = self.make('Перед\n\n[рис 1]\n\nПосле')
        ArticleImage.objects.create(article=a, image=SimpleUploadedFile('x.png', b'png'), caption='Схема')
        r = render_body(a)
        self.assertIn('art-fig', r['html'])
        self.assertIn('Схема', r['html'])
        self.assertEqual(r['rest_images'], [])

    def test_unreferenced_image_goes_to_gallery(self):
        a = self.make('Только текст')
        ArticleImage.objects.create(article=a, image=SimpleUploadedFile('y.png', b'png'))
        r = render_body(a)
        self.assertNotIn('art-fig', r['html'])
        self.assertEqual(len(r['rest_images']), 1)

    def test_article_page_shows_inline_image(self):
        a = self.make('Начало\n\n[рис 1]')
        ArticleImage.objects.create(article=a, image=SimpleUploadedFile('z.png', b'png'), caption='Подпись к рисунку')
        r = self.client.get(a.get_absolute_url())
        self.assertContains(r, 'Подпись к рисунку')
