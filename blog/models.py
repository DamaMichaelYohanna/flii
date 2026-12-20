import math
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.utils.text import slugify
from django.urls import reverse

CONTENT_SECTIONS = [
    ('guides', 'Resources & Guides'),
    ('opportunities', 'Opportunities'),
]


class PostCategory(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    section = models.CharField(
        max_length=20,
        choices=CONTENT_SECTIONS,
        default='guides',
        db_index=True,
        help_text="Top-level content pillar this subcategory belongs to",
    )
    description = models.TextField(blank=True)
    badge_color = models.CharField(max_length=100, default='bg-blue-50 text-blue-700 border-blue-200', help_text="Tailwind styling classes")
    icon = models.CharField(max_length=50, default='file-text', help_text="Lucide icon identifier")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Post Categories"
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)[:100]
            if not base_slug:
                base_slug = "category"
            slug = base_slug
            counter = 1
            while PostCategory.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)


class Post(models.Model):
    STATUS_CHOICES = [
        ('published', 'Published (Live)'),
        ('draft', 'Draft (Admin Only)'),
        ('archived', 'Archived'),
    ]

    SECTION_CHOICES = CONTENT_SECTIONS

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='blog_posts')
    section = models.CharField(
        max_length=20,
        choices=CONTENT_SECTIONS,
        default='guides',
        db_index=True,
        help_text="Top-level content pillar: Opportunities or Resources & Guides",
    )
    category = models.ForeignKey(PostCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='posts')
    summary = models.TextField(help_text="Key summary / teaser for previews and cards")
    content = models.TextField(help_text="Full article body. Supports structured text, bullet points, and headers.")
    featured_image = models.ImageField(
        upload_to='blog/covers/%Y/%m/',
        blank=True,
        null=True,
        help_text="Optional uploaded cover image (stored in Cloudinary in production)"
    )
    featured_image_url = models.URLField(max_length=500, blank=True, help_text="Optional external cover image URL")
    # Optional quick metadata when section == 'opportunities'
    opportunity_organizer = models.CharField(max_length=200, blank=True, help_text="Hosting organization or provider")
    opportunity_location = models.CharField(max_length=150, blank=True, help_text="Location or format (e.g. Remote, Berlin, Hybrid)")
    opportunity_funding = models.CharField(max_length=150, blank=True, help_text="Funding or compensation (e.g. Fully Funded, Paid, Free)")
    opportunity_deadline = models.DateField(null=True, blank=True, help_text="Optional application deadline")
    opportunity_apply_url = models.URLField(max_length=500, blank=True, help_text="Optional official application link")
    is_breaking_news = models.BooleanField(default=False, help_text="Display prominent Breaking News badge and hero banner")
    is_pinned = models.BooleanField(default=False, help_text="Pin to top of blog homepage")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='published')
    published_at = models.DateTimeField(default=timezone.now)
    views_count = models.PositiveIntegerField(default=0)
    tags = models.CharField(max_length=255, blank=True, help_text="Comma-separated keywords, e.g. Portugal, Visa, AIMA, Students")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_pinned', '-is_breaking_news', '-published_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.category_id and getattr(self.category, 'section', None):
            self.section = self.category.section
        if not self.slug:
            base_slug = slugify(self.title)[:200]
            if not base_slug:
                base_slug = "post"
            slug = base_slug
            counter = 1
            while Post.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        if self.section == 'opportunities':
            return reverse('opportunities_hub:detail', kwargs={'slug': self.slug})
        return reverse('guides:detail', kwargs={'slug': self.slug})

    @property
    def has_opportunity_meta(self):
        return any([
            self.opportunity_organizer,
            self.opportunity_location,
            self.opportunity_funding,
            self.opportunity_deadline,
            self.opportunity_apply_url,
        ])

    @property
    def cover_image_url(self):
        """Return the uploaded cover image URL if present, otherwise the external URL."""
        if self.featured_image:
            try:
                return self.featured_image.url
            except Exception:
                pass
        return self.featured_image_url or ''

    @property
    def reading_time(self):
        """Calculates estimated reading time in minutes assuming 200 words/min."""
        from django.utils.html import strip_tags
        clean_text = strip_tags(self.rendered_content or "")
        total_words = len(clean_text.split())
        return max(1, math.ceil(total_words / 200))

    @property
    def author_display_name(self):
        """
        Returns author display name. For every published blog post, uses 'Admin'
        and never the email of the poster.
        """
        return "Admin"

    @property
    def has_html_content(self):
        """Checks if content contains HTML tags (raw or escaped) typically generated by WYSIWYG editors."""
        if not self.content:
            return False
        import re
        if bool(re.search(r'<(?:p|div|h[1-6]|ul|ol|li|blockquote|pre|code|span|strong|em|b|i|a|img|table|hr|br)[^>]*>', self.content, re.IGNORECASE)):
            return True
        if bool(re.search(r'&lt;(?:p|div|h[1-6]|ul|ol|li|blockquote|pre|code|span|strong|em|b|i|a|img|table|hr|br)[^&]*&gt;', self.content, re.IGNORECASE)):
            return True
        return False

    @property
    def rendered_content(self):
        """
        Returns safely formatted HTML content.
        If content was saved with escaped or double-escaped HTML tags (e.g. &lt;h2&gt; or &amp;lt;h2&gt;),
        automatically unescapes them so the browser renders rich HTML elements instead of raw tags.
        """
        content = self.content or ""
        import html, re
        for _ in range(4):
            if '&lt;' in content or '&amp;lt;' in content:
                new_content = html.unescape(content)
                if new_content == content:
                    break
                content = new_content
            else:
                break
        content = re.sub(r'<p>\s*(<(?:h[1-6]|ul|ol|blockquote|div|pre)[^>]*>)', r'\1', content)
        content = re.sub(r'(</(?:h[1-6]|ul|ol|blockquote|div|pre)>)\s*</p>', r'\1', content)
        return content.strip()

    @property
    def tag_list(self):
        if not self.tags:
            return []
        return [t.strip() for t in self.tags.split(',') if t.strip()]

    @property
    def clean_content(self):
        """Returns body content stripped of markdown symbols (hashes, asterisks, rule lines)."""
        import re
        text = self.content or ""
        # Remove headers like ### or ##
        text = re.sub(r'^[ \t]*#{1,6}[ \t]*', '', text, flags=re.MULTILINE)
        # Remove horizontal rules (--- or *** or ___)
        text = re.sub(r'^[ \t]*[-*_]{3,}[ \t]*$', '', text, flags=re.MULTILINE)
        # Remove bold / italic markdown markers (**text**, *text*, __text__, _text_)
        text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
        text = re.sub(r'\*(.*?)\*', r'\1', text)
        text = re.sub(r'__(.*?)__', r'\1', text)
        return text.strip()
