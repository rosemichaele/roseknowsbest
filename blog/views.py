from django.db.models import Prefetch
from django.views import generic

from blog.models import BlogEntry, BlogSection


class SiteIndexView(generic.TemplateView):
    template_name = 'blog/index.html'


class BlogIndexView(generic.ListView):
    template_name = 'blog/entry-list.html'
    context_object_name = 'blog_entries'

    def get_queryset(self):
        """Return the last ten published blog entries."""
        return (BlogEntry.objects
                .filter(active=True)
                .select_related('created_by')
                .order_by('-created_date')[:10])


class BlogEntryView(generic.DetailView):
    template_name = 'blog/entry.html'
    context_object_name = 'entry'

    def get_queryset(self):
        """Only published entries can be viewed; sections come pre-loaded in order with their content."""
        sections = BlogSection.objects.filter(active=True).select_related('content').order_by('order')
        return (BlogEntry.objects
                .filter(active=True)
                .select_related('created_by')
                .prefetch_related(Prefetch('blogsection_set', queryset=sections, to_attr='sections')))
