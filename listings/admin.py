from django.contrib import admin
from .models import Category, Listing, ListingImage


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
