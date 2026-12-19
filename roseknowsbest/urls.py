"""roseknowsbest URL configuration: https://docs.djangoproject.com/en/5.2/topics/http/urls/"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from blog import views

urlpatterns = [
    path("", views.SiteIndexView.as_view(), name="index"),
    path("blog/", include("blog.urls")),
    path("admin/doc/", include("django.contrib.admindocs.urls")),
    path("admin/", admin.site.urls),
]

# Serve uploaded files from the development server only; in production the web server serves MEDIA_ROOT.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
