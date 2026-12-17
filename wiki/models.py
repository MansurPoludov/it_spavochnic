import re
from urllib.parse import parse_qs, urlparse

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from .icons import ICON_CHOICES, guess_icon


def validate_size(f):
    """Лимит для картинок (название сохранено, на него ссылается миграция)."""
    limit = getattr(settings, 'MAX_IMAGE_MB', 5)
    if f.size > limit * 1024 * 1024:
        raise ValidationError(f'Картинка больше {limit} МБ. Уменьшите файл и попробуйте снова.')


def validate_video_size(f):
    limit = getattr(settings, 'MAX_VIDEO_MB', 20)
    if f.size > limit * 1024 * 1024:
        raise ValidationError(
            f'Видео больше {limit} МБ. Сожмите ролик или вставьте ссылку на YouTube, RuTube или Vimeo.')


class Category(models.Model):
    name = models.CharField('Название', max_length=60, unique=True)
    slug = models.SlugField('Адрес', unique=True)
    color = models.CharField('Цвет (#rrggbb)', max_length=7, default='#2347c5')
    icon = models.CharField('Иконка', max_length=10, choices=ICON_CHOICES[1:], default='file')
    description = models.CharField('Описание', max_length=200, blank=True)
    order = models.PositiveSmallIntegerField('Порядок', default=0)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'раздел'
        verbose_name_plural = 'разделы'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('category', args=[self.slug])


class Article(models.Model):
    DEMOS = [('', 'Без демонстрации'), ('request', 'Путь запроса к сайту'), ('raster', 'Растр и вектор')]

    title = models.CharField('Название', max_length=80, unique=True)
    slug = models.CharField(max_length=120, unique=True, editable=False)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='articles', verbose_name='Раздел')
    definition = models.TextField('Определение', max_length=500)
    example = models.CharField('Пример', max_length=250, blank=True)
    body = models.TextField('Подробный текст', blank=True)
    icon = models.CharField('Иконка', max_length=10, choices=ICON_CHOICES, blank=True)
    image = models.FileField('Иллюстрация', upload_to='articles/', blank=True,
                             validators=[FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp', 'gif']), validate_size])
    demo = models.CharField('Интерактивная демонстрация', max_length=10, choices=DEMOS, blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                               related_name='articles', verbose_name='Автор')
    is_published = models.BooleanField('Опубликована', default=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    search_text = models.TextField(editable=False, default='')

    class Meta:
        ordering = ['title']
        verbose_name = 'статья'
        verbose_name_plural = 'статьи'

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('article', args=[self.slug])

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title, allow_unicode=True) or 'article'
            slug, n = base, 2
            while Article.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base}-{n}'
                n += 1
            self.slug = slug
        if not self.icon:
            self.icon = guess_icon(self.title, self.category.name if self.category_id else '')
        # SQLite сравнивает без учёта регистра только латиницу, поэтому ищем по нижнему регистру
        self.search_text = ' '.join([self.title, self.definition, self.example, self.body]).lower()
        super().save(*args, **kwargs)


class ArticleImage(models.Model):
    """Рисунок внутри статьи. В тексте вставляется строкой [рис N], где N: порядковый номер."""
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='images')
    image = models.FileField('Рисунок', upload_to='articles/',
                            validators=[FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp', 'gif']), validate_size])
    caption = models.CharField('Подпись', max_length=200, blank=True)

    class Meta:
        ordering = ['id']
        verbose_name = 'рисунок статьи'
        verbose_name_plural = 'рисунки статьи'

    def __str__(self):
        return self.caption or f'Рисунок к «{self.article}»'


def embed_from_url(url):
    """Возвращает безопасный адрес для iframe или пустую строку."""
    try:
        u = urlparse((url or '').strip())
    except ValueError:
        return ''
    host = (u.hostname or '').lower()
    if host.startswith('www.'):
        host = host[4:]
    path = u.path or ''
    vid = ''
    if host in ('youtube.com', 'm.youtube.com'):
        if path == '/watch':
            vid = parse_qs(u.query).get('v', [''])[0]
        else:
            m = re.match(r'^/(?:shorts|embed|live)/([\w-]{11})', path)
            vid = m.group(1) if m else ''
    elif host == 'youtu.be':
        vid = path.lstrip('/')[:11]
    if vid and re.fullmatch(r'[\w-]{11}', vid):
        return f'https://www.youtube-nocookie.com/embed/{vid}'
    if host == 'rutube.ru':
        m = re.match(r'^/video/([0-9a-f]{32})', path)
        if m:
            return f'https://rutube.ru/play/embed/{m.group(1)}'
    if host == 'vimeo.com':
        m = re.match(r'^/(\d+)', path)
        if m:
            return f'https://player.vimeo.com/video/{m.group(1)}'
    return ''


class Video(models.Model):
    title = models.CharField('Название', max_length=120)
    article = models.ForeignKey(Article, null=True, blank=True, on_delete=models.CASCADE,
                                related_name='videos', verbose_name='К статье')
    url = models.URLField('Ссылка (YouTube, RuTube, Vimeo)', blank=True)
    file = models.FileField('Или файл видео (mp4, webm, до 20 МБ)', upload_to='videos/', blank=True,
                            validators=[FileExtensionValidator(['mp4', 'webm']), validate_video_size])
    added_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 verbose_name='Добавил')
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']
        verbose_name = 'видео'
        verbose_name_plural = 'видео'

    def __str__(self):
        return self.title

    @property
    def embed_url(self):
        return embed_from_url(self.url)

    def clean(self):
        if not self.url and not self.file:
            raise ValidationError('Укажите ссылку на видео или загрузите файл.')
        if self.url and not self.embed_url:
            raise ValidationError('Поддерживаются ссылки YouTube, RuTube и Vimeo.')


class Bookmark(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookmarks')
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='bookmarks')
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'article')
        verbose_name = 'закладка'
        verbose_name_plural = 'закладки'


class Learned(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='learned')
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='learned_by')
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'article')
        verbose_name = 'изученный термин'
        verbose_name_plural = 'изученные термины'


class Question(models.Model):
    text = models.CharField('Вопрос', max_length=250)
    explanation = models.CharField('Пояснение', max_length=300, blank=True)
    article = models.ForeignKey(Article, null=True, blank=True, on_delete=models.SET_NULL,
                                verbose_name='Связанная статья')

    class Meta:
        verbose_name = 'вопрос теста'
        verbose_name_plural = 'вопросы теста'

    def __str__(self):
        return self.text


class Choice(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='choices')
    text = models.CharField('Вариант', max_length=200)
    is_correct = models.BooleanField('Верный', default=False)

    def __str__(self):
        return self.text


class QuizAttempt(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='attempts')
    score = models.PositiveSmallIntegerField()
    total = models.PositiveSmallIntegerField()
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']
        verbose_name = 'попытка теста'
        verbose_name_plural = 'попытки теста'
