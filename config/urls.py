from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

from listings.views import home


urlpatterns = [
    path('', home, name='home'),

    path('admin/', admin.site.urls),

    path(
        'accounts/',
        include('accounts.urls')
    ),

    path(
        'listings/',
        include('listings.urls')
    ),

    path(
        'dashboard/',
        include('dashboard.urls')
    ),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
