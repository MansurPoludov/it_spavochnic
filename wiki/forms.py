from django import forms
from django.forms import inlineformset_factory
from django.core.validators import FileExtensionValidator

from .models import Article, ArticleImage, Video, embed_from_url, validate_video_size


class Styled:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs.setdefault('class', 'input')


class ArticleForm(Styled, forms.ModelForm):
    video_url = forms.URLField(
        label='Видео по теме: ссылка', required=False,
        help_text='Необязательно. Ссылка на YouTube, RuTube или Vimeo: ролик появится на странице статьи.')
    video_file = forms.FileField(
        label='Или свой файл видео', required=False,
        validators=[FileExtensionValidator(['mp4', 'webm']), validate_video_size],
        help_text='Необязательно. Файл mp4 или webm до 20 МБ. Для больших роликов используйте ссылку.')

    class Meta:
        model = Article
        fields = ['title', 'category', 'definition', 'example', 'body', 'icon', 'image']
        widgets = {
            'definition': forms.Textarea(attrs={'rows': 3}),
            'body': forms.Textarea(attrs={'rows': 8}),
        }
        help_texts = {
            'definition': 'Одно-два предложения: что это такое.',
            'example': 'Короткий пример из практики.',
            'body': 'Подробный текст. Оформление: «## Заголовок», «**жирный**», «- пункт списка», «> цитата». Рисунок или видео в нужном месте: отдельной строкой [рис 1] или [видео 1].',
            'image': 'Необязательно: только картинка (jpg, png, webp или gif до 5 МБ). Видео добавляется ниже. Если не загружать, будет значок.',
        }

    def clean_video_url(self):
        url = self.cleaned_data.get('video_url', '')
        if url and not embed_from_url(url):
            raise forms.ValidationError('Поддерживаются ссылки YouTube, RuTube и Vimeo.')
        return url

    def save_video(self, article, user):
        """Создаёт видео, привязанное к статье, если в форме указана ссылка или файл."""
        url = self.cleaned_data.get('video_url')
        f = self.cleaned_data.get('video_file')
        if url or f:
            Video.objects.create(title=f'{article.title}: видео', article=article,
                                 url=url or '', file=f or '', added_by=user)


class VideoForm(Styled, forms.ModelForm):
    class Meta:
        model = Video
        fields = ['title', 'article', 'url', 'file']
        help_texts = {
            'url': 'Ссылка на YouTube, RuTube или Vimeo.',
            'file': 'Файл mp4 или webm до 20 МБ. Для больших роликов используйте ссылку.',
        }


ImageFormSet = inlineformset_factory(
    Article, ArticleImage, fields=['image', 'caption'], extra=3, can_delete=True,
    widgets={
        'image': forms.FileInput(attrs={'class': 'input', 'accept': 'image/*'}),
        'caption': forms.TextInput(attrs={'class': 'input', 'placeholder': 'Подпись под рисунком (необязательно)'}),
    },
)
