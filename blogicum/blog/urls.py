from django.urls import path, include

from . import views

app_name = 'blog'

post_urls = [
    path('', views.post_detail, name='post_detail'),
    path('edit/', views.PostUpdateView.as_view(), name='edit_post'),
    path('delete/', views.delete_post, name='delete_post'),
    path('comment/', views.add_comment, name='add_comment'),
    path(
        'edit_comment/<int:comment_id>/',
        views.CommentUpdateView.as_view(),
        name='edit_comment'
    ),
    path(
        'delete_comment/<int:comment_id>/',
        views.CommentDeleteView.as_view(),
        name='delete_comment'
    ),
]

urlpatterns = [
    path('', views.index, name='index'),
    path('posts/create/', views.PostCreateView.as_view(), name='create_post'),
    path('posts/<int:pk>/', include(post_urls)),
    path('category/<slug:category_slug>/',
         views.category_posts, name='category_posts'),
    path('profile_edit/', views.edit_profile, name='edit_profile'),
    path('profile/<username>/', views.profile, name='profile'),
]
