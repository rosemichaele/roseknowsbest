from datetime import timedelta

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from blog.models import Application, BlogContent, BlogEntry, BlogSection

# A 1x1 transparent GIF, enough for ImageField validation.
TINY_GIF = (b'GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00'
            b',\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;')


class BlogTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='writer', password='top_secret',
                                            first_name='Michael', last_name='Rose')

    @classmethod
    def make_entry(cls, name, active=True, age_days=0):
        entry = BlogEntry.objects.create(name=name, created_by=cls.user, modified_by=cls.user, active=active)
        if age_days:
            # created_date is auto_now_add, so backdate it with an update.
            BlogEntry.objects.filter(pk=entry.pk).update(created_date=timezone.now() - timedelta(days=age_days))
            entry.refresh_from_db()
        return entry

    @staticmethod
    def add_section(entry, order, name, content_type='text', text='', **content_kwargs):
        content = BlogContent.objects.create(name=name, content_type=content_type, content_text=text, **content_kwargs)
        return BlogSection.objects.create(name=name, order=order, blog=entry, content=content)


class TestIndexPage(TestCase):
    def test_home_page_renders(self):
        response = self.client.get(reverse('index'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'blog/index.html')

    def test_navigation_lists_only_routed_applications(self):
        Application.objects.create(name='Blog')
        Application.objects.create(name='Chess')  # no /chess/ route exists yet
        Application.objects.create(name='Hidden', active=False)
        response = self.client.get(reverse('index'))
        self.assertEqual([app.name for app in response.context['applications']], ['Blog'])
        self.assertContains(response, 'href="/blog/"')
        self.assertNotContains(response, 'href="/chess/"')


class TestBlogIndex(BlogTestCase):
    def test_lists_only_active_entries_newest_first(self):
        self.make_entry('Old post', age_days=10)
        self.make_entry('New post', age_days=1)
        self.make_entry('Draft post', active=False)
        response = self.client.get(reverse('blog:blog-index'))
        self.assertEqual([e.name for e in response.context['blog_entries']], ['New post', 'Old post'])
        self.assertNotContains(response, 'Draft post')

    def test_shows_at_most_ten_entries(self):
        for i in range(12):
            self.make_entry(f'Post {i}', age_days=12 - i)
        response = self.client.get(reverse('blog:blog-index'))
        names = [e.name for e in response.context['blog_entries']]
        self.assertEqual(len(names), 10)
        self.assertEqual(names[0], 'Post 11')

    def test_entry_links_need_no_redirect(self):
        entry = self.make_entry('Linked post')
        response = self.client.get(reverse('blog:blog-index'))
        self.assertContains(response, f'href="/blog/{entry.pk}/"')
        self.assertEqual(self.client.get(entry.get_absolute_url()).status_code, 200)

    def test_query_count_does_not_grow_with_entries(self):
        for i in range(5):
            self.make_entry(f'Post {i}')
        # Navigation applications, then the entries joined to their authors.
        with self.assertNumQueries(2):
            self.client.get(reverse('blog:blog-index'))

    def test_empty_state(self):
        self.assertContains(self.client.get(reverse('blog:blog-index')), 'There are no blog entries yet.')


class TestBlogEntry(BlogTestCase):
    def test_inactive_entry_is_not_found(self):
        entry = self.make_entry('Draft', active=False)
        response = self.client.get(entry.get_absolute_url())
        self.assertEqual(response.status_code, 404)

    def test_missing_entry_is_not_found(self):
        self.assertEqual(self.client.get(reverse('blog:blog-entry', args=[999999])).status_code, 404)

    def test_sections_render_in_order_with_line_breaks(self):
        entry = self.make_entry('Sectioned')
        self.add_section(entry, 2, 'Second', text='Last words.')
        self.add_section(entry, 1, 'First', text='Line one\nLine two\n\nNew paragraph')
        hidden = self.add_section(entry, 3, 'Hidden section', text='Not ready')
        hidden.active = False
        hidden.save()

        response = self.client.get(entry.get_absolute_url())
        html = response.content.decode()
        self.assertLess(html.index('First'), html.index('Second'))
        self.assertIn('<p>Line one<br>Line two</p>', html)
        self.assertIn('<p>New paragraph</p>', html)
        self.assertNotIn('Hidden section', html)

    def test_code_is_escaped_in_pre_block(self):
        entry = self.make_entry('Code post')
        self.add_section(entry, 1, 'Snippet', content_type='code', text='if a < b:\n    print("<hi>")')
        response = self.client.get(entry.get_absolute_url())
        self.assertContains(response, '<pre><code>if a &lt; b:\n    print(&quot;&lt;hi&gt;&quot;)</code></pre>', html=False)

    def test_image_content_renders(self):
        import tempfile
        with tempfile.TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            entry = self.make_entry('Photo post')
            self.add_section(entry, 1, 'Photo', content_type='image', text='A caption',
                             description='Alt text', image_file=SimpleUploadedFile('dot.gif', TINY_GIF, 'image/gif'))
            response = self.client.get(entry.get_absolute_url())
        self.assertContains(response, 'src="/media/blog/img/uploads/dot')
        self.assertContains(response, 'alt="Alt text"')
        self.assertContains(response, '<figcaption class="figure-caption">A caption</figcaption>', html=True)

    def test_query_count_does_not_grow_with_sections(self):
        entry = self.make_entry('Many sections')
        for i in range(5):
            self.add_section(entry, i, f'Section {i}', text='text')
        # Entry joined to its author, sections joined to their content, navigation applications.
        with self.assertNumQueries(3):
            self.client.get(entry.get_absolute_url())


class TestBlogEntryAdmin(TestCase):
    def test_admin_sets_author_and_editor(self):
        author = User.objects.create_superuser('author', password='pw', first_name='A', last_name='Author')
        editor = User.objects.create_superuser('editor', password='pw')
        self.client.force_login(author)
        response = self.client.post(reverse('admin:blog_blogentry_add'),
                                    {'name': 'From admin', 'active': 'on', 'description': '', 'topic': ''})
        self.assertEqual(response.status_code, 302)
        entry = BlogEntry.objects.get(name='From admin')
        self.assertEqual((entry.created_by, entry.modified_by), (author, author))

        self.client.force_login(editor)
        self.client.post(reverse('admin:blog_blogentry_change', args=[entry.pk]),
                         {'name': 'Edited', 'active': 'on', 'description': '', 'topic': ''})
        entry.refresh_from_db()
        self.assertEqual((entry.name, entry.created_by, entry.modified_by), ('Edited', author, editor))
