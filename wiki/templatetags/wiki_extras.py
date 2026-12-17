from django import template
from django.utils.safestring import mark_safe

from wiki.icons import svg

register = template.Library()


@register.simple_tag
def icon(key, size=48):
    return mark_safe(svg(key or 'file', size))
