from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap

from django.http import HttpResponse
from .sitemaps import StaticViewSitemap, PostSitemap, OpportunitySitemap

def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /dashboard/",
        "Disallow: /portal-admin/",
        "Disallow: /admin/",
        "Allow: /",
        "Sitemap: https://leapatlas.org/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")

urlpatterns = [
    path('robots.txt', robots_txt, name='robots_txt'),
    path(
        'sitemap.xml',
        sitemap,
        {
            'sitemaps': {
                'static': StaticViewSitemap,
                'posts': PostSitemap,
                'opportunities': OpportunitySitemap,
            }
        },
        name='sitemap',
    ),
    path('admin/', admin.site.urls),
    path('', include('accounts.urls')),
    path('scholarships/', include('opportunities.urls')),
    path('opportunities/', include('blog.urls_opportunities')),
    path('guides/', include('blog.urls_guides')),
    path('blog/', include('blog.urls')),
    path('assistance/', include('assistance.urls')),
    path('subscriptions/', include('subscriptions.urls')),

    # Dedicated Platform Admin Portal (Separated from User Dashboard)
    path('portal-admin/', include('platform_admin.urls')),

    # User Dashboard & Private Workspaces
    path('dashboard/', include('dashboard.urls')),
    path('dashboard/applications/', include('applications.urls')),
    path('dashboard/documents/', include('documents.urls')),
    path('dashboard/stories/', include('stories.urls')),
    path('dashboard/profile/', include('applicants.urls')),
    path('dashboard/agent/', include('agent_hub.urls')),
    path('dashboard/notifications/', include('notifications.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
