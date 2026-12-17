"""Безопасное оформление текста статьи.

Разметка (каждый элемент с новой строки):
  ## Заголовок        ### Подзаголовок
  **жирный**          `код`
  - пункт списка      1. пункт нумерованного списка
  > цитата
  [рис 1]             вставить рисунок номер 1 (из загруженных к статье)
  [видео 1]           вставить видео номер 1 (из прикреплённых к статье)
Весь остальной текст экранируется, HTML вставить нельзя.
"""
import re

from django.utils.html import escape
from django.utils.safestring import mark_safe

IMG_RE = re.compile(r'^\[(?:рис|рисунок|img)\.?\s*(\d+)\]$', re.I)
VID_RE = re.compile(r'^\[(?:видео|video)\s*(\d+)\]$', re.I)
UL_RE = re.compile(r'^[-*]\s+')
OL_RE = re.compile(r'^\d+[.)]\s+')


def inline(text):
    t = escape(text)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
    return t


def figure_html(image, number):
    url = escape(image.image.url)
    cap = f'Рис. {number}' + (f'. {escape(image.caption)}' if image.caption else '')
    return (f'<figure class="art-fig"><a href="{url}" target="_blank" rel="noopener" title="Открыть в полном размере">'
            f'<img src="{url}" alt="{escape(image.caption)}" loading="lazy"></a><figcaption>{cap}</figcaption></figure>')


def video_html(video):
    title = escape(video.title)
    if video.file:
        inner = f'<video controls preload="metadata" src="{escape(video.file.url)}"></video>'
    elif video.embed_url:
        inner = (f'<iframe src="{escape(video.embed_url)}" title="{title}" loading="lazy" allowfullscreen '
                 f'referrerpolicy="strict-origin-when-cross-origin"></iframe>')
    else:
        return ''
    return f'<div class="art-vid">{inner}</div>'


def render_body(article):
    """Возвращает html текста и списки рисунков и видео, которые не вставлены в текст."""
    images = list(article.images.order_by('id'))
    videos = list(article.videos.order_by('created', 'id'))
    used_i, used_v = set(), set()
    out, buf, kind = [], [], None

    def flush():
        nonlocal buf, kind
        if not buf:
            return
        if kind == 'ul':
            out.append('<ul>' + ''.join(f'<li>{inline(UL_RE.sub("", l))}</li>' for l in buf) + '</ul>')
        elif kind == 'ol':
            out.append('<ol>' + ''.join(f'<li>{inline(OL_RE.sub("", l))}</li>' for l in buf) + '</ol>')
        elif kind == 'quote':
            out.append('<blockquote><p>' + '<br>'.join(inline(l[1:].strip()) for l in buf) + '</p></blockquote>')
        else:
            out.append('<p>' + '<br>'.join(inline(l) for l in buf) + '</p>')
        buf, kind = [], None

    for raw in (article.body or '').replace('\r\n', '\n').split('\n'):
        s = raw.strip()
        if not s:
            flush()
            continue
        if s.startswith('### '):
            flush(); out.append(f'<h3>{inline(s[4:])}</h3>'); continue
        if s.startswith('## '):
            flush(); out.append(f'<h2>{inline(s[3:])}</h2>'); continue
        m = IMG_RE.match(s)
        if m:
            flush()
            n = int(m.group(1))
            if 1 <= n <= len(images):
                used_i.add(n - 1)
                out.append(figure_html(images[n - 1], n))
            continue
        m = VID_RE.match(s)
        if m:
            flush()
            n = int(m.group(1))
            if 1 <= n <= len(videos):
                used_v.add(n - 1)
                out.append(video_html(videos[n - 1]))
            continue
        k = 'quote' if s.startswith('>') else 'ul' if UL_RE.match(s) else 'ol' if OL_RE.match(s) else 'p'
        if k != kind:
            flush()
            kind = k
        buf.append(s)
    flush()
    return {
        'html': mark_safe(''.join(out)),
        'rest_images': [(i + 1, im) for i, im in enumerate(images) if i not in used_i],
        'rest_videos': [v for i, v in enumerate(videos) if i not in used_v],
    }
