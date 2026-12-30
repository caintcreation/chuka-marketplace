from django.urls import path
from . import views

urlpatterns = [
    path('', views.listing_list, name='listing_list'),

    path('create/', views.listing_create, name='listing_create'),

    path('mine/', views.my_listings, name='my_listings'),

    path(
        'recently-viewed/',
        views.my_recently_viewed_listings,
        name='my_recently_viewed_listings',
    ),

    path(
        'favourites/',
        views.my_favorites,
        name='my_favourites',
    ),

    path(
        'favorites/',
        views.my_favorites,
        name='my_favorites',
    ),

    path(
        'my-reports/',
        views.my_listing_reports,
        name='my_listing_reports',
    ),

    path(
        'enquiries/',
        views.my_enquiries,
        name='my_enquiries',
    ),

    path(
        'enquiries/<int:pk>/status/',
        views.update_enquiry_status,
        name='update_enquiry_status',
    ),

    path(
        'enquiries/<int:pk>/reply/',
        views.reply_to_enquiry,
        name='reply_to_enquiry',
    ),

    path(
        '<slug:slug>/enquiries/',
        views.send_enquiry,
        name='send_enquiry',
    ),

    path(
        '<slug:slug>/report/',
        views.report_listing,
        name='report_listing',
    ),

    path(
        '<slug:slug>/favorite/',
        views.toggle_favorite,
        name='toggle_favorite',
    ),

    path(
        '<slug:slug>/enquire/',
        views.create_enquiry,
        name='create_enquiry',
    ),

    path(
        '<slug:slug>/',
        views.listing_detail,
        name='listing_detail',
    ),

    path(
        '<slug:slug>/edit/',
        views.listing_update,
        name='listing_update',
    ),

    path(
        '<slug:slug>/delete/',
        views.listing_delete,
        name='listing_delete',
    ),

    path(
        '<slug:slug>/status/',
        views.update_listing_status,
        name='update_listing_status',
    ),
]
