from django.urls import path
from . import views

urlpatterns = [
    path(
        '',
        views.dashboard,
        name='seller_dashboard',
    ),
    path(
        'buyer/',
        views.buyer_dashboard,
        name='buyer_dashboard',
    ),
]