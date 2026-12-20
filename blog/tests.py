from django.test import TestCase
from django.urls import reverse
from accounts.models import User
from blog.models import PostCategory, Post

class BlogTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='admin_author',
            email='admin_author@example.com',
            password='Password123!'
        )
        self.category = PostCategory.objects.create(
            name='Visa & Migration',
            slug='visa-migration',
            badge_color='bg-rose-50 text-rose-700 border-rose-200'
        )
        self.published_post = Post.objects.create(
            title="Portugal Migration Report 2025",
            author=self.user,
            category=self.category,
            summary="Key changes for students in Portugal under Law 62/2026.",
            content="This is the full report on Portugal migration policies with multiple words to test reading time calculation properly.",
            status='published',
            is_breaking_news=True,
            tags="Portugal, Visa, Students"
        )
        self.draft_post = Post.objects.create(
            title="Upcoming Draft Guide",
            author=self.user,
            category=self.category,
            summary="Draft content not yet published.",
            content="Work in progress.",
            status='draft'
        )

    def test_sitemap_contains_public_pages_and_published_post(self):
        response = self.client.get('/sitemap.xml', HTTP_HOST='leapatlas.org')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/xml')
        self.assertContains(response, '/opportunities/')
        self.assertContains(response, '/guides/')
        self.assertContains(response, '/blog/')
        self.assertContains(response, f'/guides/{self.published_post.slug}/')
        self.assertContains(response, 'leapatlas.org')

    def test_post_creation_and_slug_auto_generation(self):
        self.assertTrue(self.published_post.slug.startswith("portugal-migration-report-2025"))
        self.assertEqual(self.published_post.reading_time, 1)
        self.assertEqual(self.published_post.tag_list, ["Portugal", "Visa", "Students"])
        self.assertEqual(self.published_post.author_display_name, "Admin")

    def test_published_post_author_display_uses_admin_not_email(self):
        detail_url = reverse('blog:detail', kwargs={'slug': self.published_post.slug})
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Admin")
        self.assertNotContains(response, self.user.email)

        list_url = reverse('blog:list')
        list_response = self.client.get(list_url)
        self.assertEqual(list_response.status_code, 200)
        self.assertContains(list_response, "Admin")
        self.assertNotContains(list_response, self.user.email)

    def test_blog_list_view_renders_published_posts(self):
        response = self.client.get(reverse('blog:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Portugal Migration Report 2025")
        self.assertContains(response, "Breaking News")
        self.assertEqual(len(response.context['page_obj']), 1)
        self.assertNotContains(response, "No articles found")
        # Draft should NOT be in the response
        self.assertNotContains(response, "Upcoming Draft Guide")

    def test_category_filtering(self):
        response = self.client.get(reverse('blog:list') + '?category=visa-migration')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Portugal Migration Report 2025")

    def test_search_filtering(self):
        response = self.client.get(reverse('blog:list') + '?q=Portugal')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Portugal Migration Report 2025")

        # Irrelevant search
        empty_response = self.client.get(reverse('blog:list') + '?q=NonExistentSubjectXYZ')
        self.assertEqual(empty_response.status_code, 200)
        self.assertContains(empty_response, "No articles found")

    def test_blog_detail_view_increments_views(self):
        detail_url = reverse('blog:detail', kwargs={'slug': self.published_post.slug})
        initial_views = self.published_post.views_count
        
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Portugal Migration Report 2025")
        self.assertNotContains(response, "Executive Briefing")
        
        self.published_post.refresh_from_db()
        self.assertEqual(self.published_post.views_count, initial_views + 1)

    def test_detail_page_renders_cover_image_metadata(self):
        image_url = 'https://images.example.com/cover.jpg'
        self.published_post.featured_image_url = image_url
        self.published_post.save(update_fields=['featured_image_url'])

        response = self.client.get(reverse('blog:detail', kwargs={'slug': self.published_post.slug}))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'<meta property="og:image" content="{image_url}">', html=True)
        self.assertContains(response, f'<meta property="og:image:secure_url" content="{image_url}">', html=True)
        self.assertContains(response, f'<meta name="twitter:image" content="{image_url}">', html=True)

    def test_draft_post_returns_404_for_anonymous_user(self):
        draft_url = reverse('blog:detail', kwargs={'slug': self.draft_post.slug})
        response = self.client.get(draft_url)
        self.assertEqual(response.status_code, 404)

    def test_wysiwyg_html_content_rendering(self):
        html_post = Post.objects.create(
            title="Fulbright Scholarship 2026 Strategy",
            author=self.user,
            category=self.category,
            summary="Essential insights for the Fulbright Foreign Student Program.",
            content="<h2>Application Pillars</h2><p>Focus on your <strong>Study Objective</strong> statement.</p><ul><li>Leadership</li><li>Cultural Exchange</li></ul>",
            status='published'
        )
        self.assertTrue(html_post.has_html_content)
        self.assertEqual(html_post.reading_time, 1)

        detail_url = reverse('blog:detail', kwargs={'slug': html_post.slug})
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, 200)
        # Verify HTML tags are rendered as active HTML elements, not escaped entities
        self.assertContains(response, "<h2>Application Pillars</h2>")
        self.assertContains(response, "<strong>Study Objective</strong>")
        self.assertNotContains(response, "&lt;h2&gt;Application Pillars&lt;/h2&gt;")

    def test_escaped_html_content_auto_unescaped(self):
        # Even if content was accidentally saved with escaped HTML tags (e.g. from plain pasting)
        escaped_post = Post.objects.create(
            title="Poland NAWA Document Verification Guide",
            author=self.user,
            category=self.category,
            summary="New NAWA rules for students in Poland.",
            content="<p>&lt;h2&gt;Overview: Major Reforms in Poland&lt;/h2&gt;&lt;p&gt;If you are planning to study in Poland...&lt;/p&gt;</p>",
            status='published'
        )
        self.assertTrue(escaped_post.has_html_content)
        self.assertIn("<h2>Overview: Major Reforms in Poland</h2>", escaped_post.rendered_content)

        detail_url = reverse('blog:detail', kwargs={'slug': escaped_post.slug})
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<h2>Overview: Major Reforms in Poland</h2>")
        self.assertNotContains(response, "&lt;h2&gt;")

    def test_opportunities_and_guides_sections_isolation(self):
        fellowship_cat = PostCategory.objects.get(slug='fellowships')
        opp_post = Post.objects.create(
            title="Mandela Washington Fellowship 2027",
            author=self.user,
            section='opportunities',
            category=fellowship_cat,
            summary="Six-week leadership fellowship in the United States.",
            content="<p>Full leadership institute experience.</p>",
            opportunity_organizer="U.S. Department of State",
            opportunity_location="United States",
            opportunity_funding="Fully Funded",
            opportunity_apply_url="https://example.org/apply-mwf",
            status='published',
        )

        # Opportunities hub shows only opportunity posts & opportunity subcategories
        opp_list = self.client.get(reverse('opportunities_hub:list'))
        self.assertEqual(opp_list.status_code, 200)
        self.assertContains(opp_list, "Mandela Washington Fellowship 2027")
        self.assertContains(opp_list, "Fellowships")
        self.assertNotContains(opp_list, "Portugal Migration Report 2025")

        # Guides hub shows only guides & guide subcategories
        guides_list = self.client.get(reverse('guides:list'))
        self.assertEqual(guides_list.status_code, 200)
        self.assertContains(guides_list, "Portugal Migration Report 2025")
        self.assertNotContains(guides_list, "Mandela Washington Fellowship 2027")

        # Detail routes resolve properly & show opportunity quick facts
        opp_detail = self.client.get(reverse('opportunities_hub:detail', kwargs={'slug': opp_post.slug}))
        self.assertEqual(opp_detail.status_code, 200)
        self.assertContains(opp_detail, "U.S. Department of State")
        self.assertContains(opp_detail, "Apply on Official Portal")

        # Cross-section detail link redirects cleanly to canonical URL
        wrong_section = self.client.get(reverse('guides:detail', kwargs={'slug': opp_post.slug}))
        self.assertRedirects(wrong_section, opp_post.get_absolute_url())
