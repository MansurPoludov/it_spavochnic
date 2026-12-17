from .models import Category


def nav(request):
    return {'nav_cats': Category.objects.all()}
