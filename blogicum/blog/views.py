from django.shortcuts import get_object_or_404, render, redirect
from django.db.models.functions import Now
from django.db.models import Count
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.views.generic import CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.http import Http404
from django.utils import timezone
from django.conf import settings

from .models import Post, Category, Comment
from .forms import UserForm, PostForm, CommentForm


POSTS_LIMIT = settings.POSTS_LIMIT  # 10


User = get_user_model()


def posts_set(filters=False, annotate_order=False):
    post_objects = Post.objects.select_related(
        'category', 'author', 'location'
    )
    if filters:
        post_objects = post_objects.filter(
            is_published=True, pub_date__date__lte=Now(),
            category__is_published=True
        )
    if annotate_order:
        post_objects = post_objects.annotate(
            comment_count=Count('comments')
        ).order_by('-pub_date')
    return post_objects


def pagination(request, query_set, posts_limit=POSTS_LIMIT):
    paginator = Paginator(query_set, posts_limit)
    page_number = request.GET.get('page')
    return paginator.get_page(page_number)


def post_detail(request, pk):
    post = get_object_or_404(
        posts_set(filters=False, annotate_order=False), pk=pk
    )
    if ((post.author != request.user) and (
        not post.is_published or post.pub_date > timezone.now()
        or not post.category.is_published
    )):
        raise Http404
    context = {'post': post}
    context['form'] = CommentForm()
    context['comments'] = Comment.objects.select_related(
        'post', 'author'
    ).filter(post=post)
    return render(request, 'blog/detail.html', context)


def index(request):
    context = {'page_obj': pagination(
        request, posts_set(filters=True, annotate_order=True)
    )}
    return render(request, 'blog/index.html', context)


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category.objects.values('title', 'description', 'slug'),
        slug=category_slug, is_published=True
    )
    post_objects = posts_set(filters=True, annotate_order=True).filter(
        category__slug=category_slug
    )
    context = {'page_obj': pagination(request, post_objects),
               'category': category}
    return render(request, 'blog/category.html', context)


def profile(request, username):
    profile = get_object_or_404(User, username=username)
    post_objects = posts_set(
        filters=(profile != request.user), annotate_order=True
    ).filter(author=profile)
    context = {'page_obj': pagination(request, post_objects),
               'profile': profile}
    return render(request, 'blog/profile.html', context)


@login_required
def edit_profile(request):
    form = UserForm(
        request.POST or None,
        instance=request.user)

    context = {'form': form}
    if form.is_valid():
        form.save()
    return render(request, 'blog/user.html', context)


class PostMixin:
    model = Post
    template_name = 'blog/create.html'
    form_class = PostForm


class PostCreateView(LoginRequiredMixin, PostMixin, CreateView):

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('blog:profile', kwargs={'username': self.request.user})


class PostUpdateView(PostMixin, UpdateView):

    def dispatch(self, request, *args, **kwargs):
        object = self.get_object()
        if object.author != self.request.user:
            return redirect('blog:post_detail', pk=self.kwargs['pk'])
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        return reverse('blog:post_detail', kwargs={'pk': self.kwargs['pk']})


@login_required
def delete_post(request, pk):
    instance = get_object_or_404(Post, pk=pk)
    if instance.author != request.user:
        return redirect('blog:post_detail', pk=pk)
    form = PostForm(instance=instance)
    context = {'form': form}
    if request.method == 'POST':
        instance.delete()
        return redirect('blog:profile', request.user)
    return render(request, 'blog/create.html', context)


@login_required
def add_comment(request, pk):
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = get_object_or_404(Post, pk=pk)
        comment.save()
    return redirect('blog:post_detail', pk=pk)


class CommentMixin(UserPassesTestMixin):
    model = Comment
    template_name = 'blog/comment.html'
    pk_url_kwarg = 'comment_id'

    def get_object(self):
        return get_object_or_404(
            Comment, post_id=self.kwargs['pk'], id=self.kwargs['comment_id'])

    def test_func(self):
        object = self.get_object()
        return object.author == self.request.user

    def get_success_url(self):
        return reverse('blog:post_detail', kwargs={'pk': self.kwargs['pk']})

    def handle_no_permission(self):
        return redirect('blog:post_detail', pk=self.kwargs['pk'])


class CommentUpdateView(CommentMixin, UpdateView):
    form_class = CommentForm


class CommentDeleteView(CommentMixin, DeleteView):
    pass
