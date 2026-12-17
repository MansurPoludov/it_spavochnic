from django.contrib import admin

from .models import Article, ArticleImage, Category, Choice, Question, QuizAttempt, Video

admin.site.site_header = 'ИТ-справочник: управление'
admin.site.site_title = 'ИТ-справочник'


class VideoInline(admin.TabularInline):
    model = Video
    extra = 0


class ArticleImageInline(admin.TabularInline):
    model = ArticleImage
    extra = 0


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 2


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'color', 'order')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'author', 'is_published', 'updated')
    list_filter = ('category', 'is_published')
    search_fields = ('title', 'definition')
    inlines = [ArticleImageInline, VideoInline]


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = ('title', 'article', 'url', 'added_by', 'created')


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('text', 'article')
    inlines = [ChoiceInline]


admin.site.register(QuizAttempt)
