from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('search/', views.search_view, name='search'),
    path('random/', views.random_article, name='random'),
    path('category/<slug:slug>/', views.category_detail, name='category'),
    path('article/new/', views.article_create, name='article_create'),
    path('article/<str:slug>/', views.article_detail, name='article'),
    path('article/<str:slug>/edit/', views.article_edit, name='article_edit'),
    path('article/<str:slug>/delete/', views.article_delete, name='article_delete'),
    path('article/<str:slug>/bookmark/', views.toggle_bookmark, name='bookmark'),
    path('article/<str:slug>/learned/', views.toggle_learned, name='learned'),
    path('videos/', views.videos, name='videos'),
    path('videos/add/', views.video_add, name='video_add'),
    path('videos/<int:pk>/delete/', views.video_delete, name='video_delete'),
    path('quiz/', views.quiz, name='quiz'),
    path('me/', views.profile, name='profile'),
    path('register/', views.register, name='register'),
]
