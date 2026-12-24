from django.urls import path
from . import views

urlpatterns = [
    path('', views.listing_list, name='listing_list'),

    path('create/', views.listing_create, name='listing_create'),

    path('mine/', views.my_listings, name='my_listings'),

    path(
        '<slug:slug>/',
        views.listing_detail,
        name='listing_detail'
    ),

    path(
        '<slug:slug>/edit/',
        views.listing_update,
        name='listing_update'
    ),

    path(
        '<slug:slug>/delete/',
        views.listing_delete,
        name='listing_delete'
    ),

    path(
        '<slug:slug>/status/',
        views.update_listing_status,
        name='update_listing_status'
    ),
]
