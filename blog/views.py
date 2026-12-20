from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator
from django.db.models import Q, F, Count
from django.urls import reverse
from .models import Post, PostCategory
from opportunities.models import Opportunity


SECTION_META = {
    'opportunities': {
        'key': 'opportunities',
        'badge': 'Global Opportunities',
        'title': 'Opportunities & Programmes',
        'subtitle': 'Fellowships, training & bootcamps, internships, conferences, competitions, grants, and exchange programmes open to apply.',
        'search_placeholder': 'Search opportunities...',
        'breadcrumb': 'Opportunities',
        'list_url_name': 'opportunities_hub:list',
        'detail_url_name': 'opportunities_hub:detail',
        'empty_title': 'No opportunities found',
        'meta_title': 'Opportunities, Fellowships & Bootcamps | LeapAtlas',
        'meta_description': 'Explore fellowships, internships, training bootcamps, conferences, competitions, grants, and exchange programmes curated on LeapAtlas.',
    },
    'guides': {
        'key': 'guides',
        'badge': 'Resources & Guides',
        'title': 'Resources & Guides',
        'subtitle': 'Student visa walkthroughs, immigration policy updates, scholarship tips, SOP guides, and country study resources.',
        'search_placeholder': 'Search guides...',
        'breadcrumb': 'Resources & Guides',
        'list_url_name': 'guides:list',
        'detail_url_name': 'guides:detail',
        'empty_title': 'No guides found',
        'meta_title': 'Resources & Study Abroad Guides | LeapAtlas',
        'meta_description': 'Student visa application guides, immigration policy updates, SOP tips, document verification walkthroughs, and country study guides.',
    },
    None: {
        'key': 'all',
        'badge': 'Read Our Blog',
        'title': 'Browse Our Resources',
        'subtitle': 'Verified migration reports, global opportunities, and expert postgraduate strategies. For real.',
        'search_placeholder': 'Search blog...',
        'breadcrumb': 'Resources',
        'list_url_name': 'blog:list',
        'detail_url_name': 'blog:detail',
        'empty_title': 'No articles found',
        'meta_title': 'Browse Our Resources | Insights & News | LeapAtlas',
        'meta_description': 'Browse expert scholarship guides, immigration policy updates, and winning application strategies curated for international postgraduate applicants.',
    },
}


def _section_list_url(section):
    if section == 'opportunities':
        return reverse('opportunities_hub:list')
    if section == 'guides':
        return reverse('guides:list')
    return reverse('blog:list')


def blog_list_view(request, section=None):
    """
    Public listing of editorial posts filtered by section ('opportunities', 'guides', or all).
    """
    meta = SECTION_META.get(section, SECTION_META[None])
    posts = Post.objects.filter(status='published').select_related('category', 'author')
    categories = PostCategory.objects.all()

    if section in ('opportunities', 'guides'):
        posts = posts.filter(section=section)
        categories = categories.filter(section=section)

    categories = categories.annotate(
        published_posts_count=Count(
            'posts',
            filter=Q(posts__status='published') & (Q(posts__section=section) if section in ('opportunities', 'guides') else Q())
        )
    )
    total_published_count = posts.count()

    # Search query
    query = request.GET.get('q', '').strip()
    if query:
        posts = posts.filter(
            Q(title__icontains=query) |
            Q(summary__icontains=query) |
            Q(content__icontains=query) |
            Q(tags__icontains=query) |
            Q(opportunity_organizer__icontains=query) |
            Q(opportunity_location__icontains=query)
        )

    # Category filter
    category_slug = request.GET.get('category', '').strip()
    selected_category = None
    if category_slug:
        selected_category = get_object_or_404(PostCategory, slug=category_slug)
        if section in ('opportunities', 'guides') and selected_category.section != section:
            return redirect(f"{_section_list_url(selected_category.section)}?category={selected_category.slug}")
        posts = posts.filter(category=selected_category)

    # Tag filter
    tag = request.GET.get('tag', '').strip()
    if tag:
        posts = posts.filter(tags__icontains=tag)

    # Highlighted / Breaking news post (first breaking or pinned post on page 1 without filters)
    featured_post = None
    page_number = request.GET.get('page', '1')
    if not query and not category_slug and not tag and page_number == '1':
        featured_post = posts.filter(Q(is_breaking_news=True) | Q(is_pinned=True)).first()

    # Pagination: 9 articles per page
    paginator = Paginator(posts, 9)
    page_obj = paginator.get_page(page_number)

    # Active scholarships highlight
    featured_opportunities = Opportunity.objects.filter(status='active')[:3]

    context = {
        'page_obj': page_obj,
        'featured_post': featured_post,
        'categories': categories,
        'total_published_count': total_published_count,
        'selected_category': selected_category,
        'query': query,
        'active_tag': tag,
        'featured_opportunities': featured_opportunities,
        'section_meta': meta,
        'current_section': section,
        'section_list_url': _section_list_url(section),
        'hide_app_shell': not request.user.is_authenticated,
    }
    return render(request, 'blog/list.html', context)


def blog_detail_view(request, slug, section=None):
    """
    Full reading page for both Opportunities and Resources & Guides posts.
    """
    post_qs = Post.objects.select_related('category', 'author')
    if not request.user.is_staff:
        post_qs = post_qs.filter(status='published')

    post = get_object_or_404(post_qs, slug=slug)
    if section in ('opportunities', 'guides') and post.section != section:
        return redirect(post.get_absolute_url())

    # Increment view counter atomically
    Post.objects.filter(pk=post.pk).update(views_count=F('views_count') + 1)
    post.refresh_from_db(fields=['views_count'])

    # Related articles in same section & category
    related_base = Post.objects.filter(status='published', section=post.section).exclude(pk=post.pk)
    related_posts = related_base.filter(category=post.category)[:3] if post.category else related_base[:3]
    if not related_posts:
        related_posts = related_base[:3]

    # Matching scholarships to link editorial knowledge with application workspaces
    matching_opportunities = Opportunity.objects.filter(status='active')[:4]

    effective_section = post.section if section is None else section
    meta = SECTION_META.get(effective_section, SECTION_META[None])

    context = {
        'post': post,
        'related_posts': related_posts,
        'matching_opportunities': matching_opportunities,
        'section_meta': meta,
        'section_list_url': _section_list_url(post.section),
        'hide_app_shell': not request.user.is_authenticated,
    }
    return render(request, 'blog/detail.html', context)


def opportunities_list_view(request):
    return blog_list_view(request, section='opportunities')


def opportunities_detail_view(request, slug):
    return blog_detail_view(request, slug, section='opportunities')


def guides_list_view(request):
    return blog_list_view(request, section='guides')


def guides_detail_view(request, slug):
    return blog_detail_view(request, slug, section='guides')
