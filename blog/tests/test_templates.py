import json
from pathlib import Path

from django.contrib.staticfiles import finders
from django.test import TestCase, override_settings
from django.urls import reverse

from blog.models import Application


class TestBaseTemplate(TestCase):
    def setUp(self):
        Application.objects.create(name='Blog')

    def test_current_application_is_highlighted_server_side(self):
        blog_page = self.client.get(reverse('blog:blog-index'))
        self.assertContains(blog_page, 'class="nav-link active" href="/blog/" aria-current="page"', html=False)
        home_page = self.client.get(reverse('index'))
        self.assertNotContains(home_page, 'aria-current="page"')

    def test_no_third_party_scripts_by_default(self):
        response = self.client.get(reverse('index'))
        self.assertNotContains(response, '<script')
        self.assertNotContains(response, 'google-analytics.com')

    @override_settings(GA_MEASUREMENT_ID='G-TEST</script>')
    def test_ga4_tag_when_configured_and_id_is_escaped(self):
        response = self.client.get(reverse('index'))
        self.assertContains(response, 'googletagmanager.com/gtag/js?id=G-TEST%3C/script%3E')
        self.assertNotContains(response, 'G-TEST</script>')

    def test_stylesheets_are_served_locally(self):
        for path in ('blog/vendor/bootstrap-5.3.9/bootstrap.min.css', 'blog/css/site.css'):
            self.assertIsNotNone(finders.find(path), path)


class TestErrorPages(TestCase):
    def test_404_uses_site_template(self):
        response = self.client.get('/no-such-page/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')
        self.assertContains(response, 'Page not found', status_code=404)


class TestWebManifest(TestCase):
    def test_manifest_icons_exist_next_to_manifest(self):
        manifest_path = Path(finders.find('blog/img/manifest.json'))
        manifest = json.loads(manifest_path.read_text())
        self.assertEqual(manifest['name'], 'Rose Knows Best')
        for icon in manifest['icons']:
            self.assertTrue((manifest_path.parent / icon['src']).is_file(), icon['src'])
