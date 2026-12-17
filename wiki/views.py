import random

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ArticleForm, ImageFormSet, VideoForm
from .richtext import render_body
from .models import Article, Bookmark, Category, Learned, Question, QuizAttempt, Video


def published():
    return Article.objects.filter(is_published=True).select_related('category')


def learned_ids(user):
    if not user.is_authenticated:
        return set()
    return set(Learned.objects.filter(user=user).values_list('article_id', flat=True))


def can_edit(user, article):
    return user.is_authenticated and (user.is_staff or (article.author_id and article.author_id == user.id))


QUICK_TERMS = ('DNS', 'SSD', 'Фишинг', 'VPN', 'SQL', 'Нейросеть')


def home(request):
    cats = list(Category.objects.annotate(n=Count('articles', filter=Q(articles__is_published=True))).order_by('order', 'name'))
    arts = list(published().order_by('title'))
    by_cat = {}
    for a in arts:
        by_cat.setdefault(a.category_id, []).append(a)
    for i, c in enumerate(cats, 1):
        c.no = f'{i:02d}'
        c.top = by_cat.get(c.id, [])[:4]
    tod = None
    if arts:
        by_id = sorted(arts, key=lambda x: x.id)
        tod = by_id[timezone.localdate().toordinal() % len(by_id)]
    return render(request, 'wiki/home.html', {
        'cats': cats,
        'tod': tod,
        'total': len(arts),
        'qn': Question.objects.count(),
        'quick': [a for a in arts if a.title in QUICK_TERMS],
        'latest': published().order_by('-created', '-id')[:6],
        'videos': Video.objects.select_related('article')[:3],
    })


def category_detail(request, slug):
    cat = get_object_or_404(Category, slug=slug)
    items = sorted(published().filter(category=cat), key=lambda a: a.title.lower())
    groups = {}
    for a in items:
        groups.setdefault(a.title[0].upper(), []).append(a)
    return render(request, 'wiki/category.html', {
        'cat': cat, 'groups': list(groups.items()), 'count': len(items), 'learned': learned_ids(request.user),
    })


def article_detail(request, slug):
    a = get_object_or_404(Article.objects.select_related('category', 'author'), slug=slug)
    if not a.is_published and not can_edit(request.user, a):
        raise Http404
    marked = learned = False
    if request.user.is_authenticated:
        marked = Bookmark.objects.filter(user=request.user, article=a).exists()
        learned = Learned.objects.filter(user=request.user, article=a).exists()
    rich = render_body(a)
    return render(request, 'wiki/article.html', {
        'a': a,
        'body_html': rich['html'],
        'rest_images': rich['rest_images'],
        'rest_videos': rich['rest_videos'],
        'related': published().filter(category=a.category).exclude(pk=a.pk)[:4],
        'siblings': sorted(published().filter(category=a.category), key=lambda x: x.title.lower()),
        'learned': learned_ids(request.user),
        'marked': marked,
        'is_learned': learned,
        'can_edit': can_edit(request.user, a),
    })


@login_required
def article_create(request):
    form = ArticleForm(request.POST or None, request.FILES or None)
    formset = ImageFormSet(request.POST or None, request.FILES or None, prefix='img')
    if request.method == 'POST':
        ok = form.is_valid()
        ok = formset.is_valid() and ok
        if ok:
            a = form.save(commit=False)
            a.author = request.user
            a.save()
            formset.instance = a
            formset.save()
            form.save_video(a, request.user)
            messages.success(request, 'Статья добавлена.')
            return redirect(a)
    return render(request, 'wiki/article_form.html', {'form': form, 'formset': formset, 'title': 'Новая статья'})


@login_required
def article_edit(request, slug):
    a = get_object_or_404(Article, slug=slug)
    if not can_edit(request.user, a):
        raise PermissionDenied
    form = ArticleForm(request.POST or None, request.FILES or None, instance=a)
    formset = ImageFormSet(request.POST or None, request.FILES or None, instance=a, prefix='img')
    if request.method == 'POST':
        ok = form.is_valid()
        ok = formset.is_valid() and ok
        if ok:
            form.save()
            formset.save()
            form.save_video(a, request.user)
            messages.success(request, 'Изменения сохранены.')
            return redirect(a)
    return render(request, 'wiki/article_form.html', {'form': form, 'formset': formset, 'title': 'Изменить статью'})


@login_required
def article_delete(request, slug):
    a = get_object_or_404(Article, slug=slug)
    if not can_edit(request.user, a):
        raise PermissionDenied
    if request.method == 'POST':
        a.delete()
        messages.success(request, 'Статья удалена.')
        return redirect('home')
    return render(request, 'wiki/confirm_delete.html', {'obj': a})


def random_article(request):
    a = published().order_by('?').first()
    return redirect(a) if a else redirect('home')


def search_view(request):
    q = request.GET.get('q', '').strip()
    results = []
    if q:
        ql = q.lower()
        found = list(published().filter(search_text__contains=ql))
        results = sorted(found, key=lambda a: (not a.title.lower().startswith(ql), ql not in a.title.lower(), a.title.lower()))
    return render(request, 'wiki/search.html', {'q': q, 'results': results, 'learned': learned_ids(request.user)})


@login_required
@require_POST
def toggle_bookmark(request, slug):
    a = get_object_or_404(Article, slug=slug)
    obj, created = Bookmark.objects.get_or_create(user=request.user, article=a)
    if not created:
        obj.delete()
    return redirect(a)


@login_required
@require_POST
def toggle_learned(request, slug):
    a = get_object_or_404(Article, slug=slug)
    obj, created = Learned.objects.get_or_create(user=request.user, article=a)
    if not created:
        obj.delete()
    return redirect(a)


def videos(request):
    return render(request, 'wiki/videos.html', {'videos': Video.objects.select_related('article')})


@login_required
def video_add(request):
    initial = {}
    aid = request.GET.get('article', '')
    if aid.isdigit():
        initial['article'] = int(aid)
    form = VideoForm(request.POST or None, request.FILES or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        v = form.save(commit=False)
        v.added_by = request.user
        v.save()
        messages.success(request, 'Видео добавлено.')
        return redirect('videos')
    return render(request, 'wiki/video_form.html', {'form': form})


@login_required
@require_POST
def video_delete(request, pk):
    v = get_object_or_404(Video, pk=pk)
    if not (request.user.is_staff or v.added_by_id == request.user.id):
        raise PermissionDenied
    v.delete()
    messages.success(request, 'Видео удалено.')
    return redirect('videos')


def quiz(request):
    if request.method == 'POST':
        ids = [int(i) for i in request.POST.getlist('qid') if i.isdigit()]
        found = {q.id: q for q in Question.objects.filter(id__in=ids).prefetch_related('choices').select_related('article')}
        rows, score = [], 0
        for i in ids:
            q = found.get(i)
            if not q:
                continue
            picked = request.POST.get(f'q{i}')
            options = list(q.choices.all())
            chosen = next((c for c in options if str(c.id) == picked), None)
            ok = bool(chosen and chosen.is_correct)
            score += ok
            rows.append({'q': q, 'chosen': chosen, 'ok': ok, 'right': next((c for c in options if c.is_correct), None)})
        total = len(rows)
        if total and request.user.is_authenticated:
            QuizAttempt.objects.create(user=request.user, score=score, total=total)
        return render(request, 'wiki/quiz_result.html', {
            'rows': rows, 'score': score, 'total': total, 'percent': round(100 * score / total) if total else 0,
        })
    questions = list(Question.objects.prefetch_related('choices'))
    random.shuffle(questions)
    questions = questions[:10]
    for q in questions:
        opts = list(q.choices.all())
        random.shuffle(opts)
        q.shuffled = opts
    return render(request, 'wiki/quiz.html', {'questions': questions})


@login_required
def profile(request):
    done = Learned.objects.filter(user=request.user).select_related('article__category')
    return render(request, 'wiki/profile.html', {
        'bookmarks': Bookmark.objects.filter(user=request.user).select_related('article__category'),
        'learned_n': done.count(),
        'total': Article.objects.filter(is_published=True).count(),
        'attempts': QuizAttempt.objects.filter(user=request.user)[:10],
        'mine': Article.objects.filter(author=request.user).select_related('category'),
    })


def register(request):
    form = UserCreationForm(request.POST or None)
    for f in form.fields.values():
        f.widget.attrs.setdefault('class', 'input')
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Добро пожаловать! Аккаунт создан.')
        return redirect('home')
    return render(request, 'registration/register.html', {'form': form})
