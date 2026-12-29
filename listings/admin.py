from django.contrib import admin
from .models import Category, Enquiry, Favorite, Listing, ListingImage


class ListingImageInline(admin.TabularInline):
    model = ListingImage
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = ('name', 'slug', 'is_active', 'created_at')

    prepopulated_fields = {'slug': ('name',)}

    list_filter = ('is_active',)

    search_fields = ('name',)


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'seller',
        'category',
        'price',
        'listing_type',
        'status',
        'created_at',
    )

    list_filter = ('status', 'listing_type', 'category')

    search_fields = ('title', 'description', 'seller__username')

    readonly_fields = ('views', 'created_at', 'updated_at')

    inlines = [ListingImageInline]

@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ('buyer', 'listing', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('buyer__username', 'listing__title')


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ('listing', 'buyer', 'status', 'created_at', 'replied_at')
    list_filter = ('status', 'created_at', 'replied_at')
    search_fields = (
        'listing__title',
        'buyer__username',
        'message',
    )
    readonly_fields = ('created_at',)
