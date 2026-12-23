from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm
from .models import User, UserProfile


class CustomUserCreationForm(UserCreationForm):

    class Meta:
        model = User
        fields = (
            'username',
            'email',
            'phone_number',
            'user_type',
        )


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    model = User
    list_display = (
        'email',
        'username',
        'user_type',
        'is_staff',
        'is_active',
    )

    list_filter = ('user_type', 'is_staff', 'is_active')

    search_fields = ('email', 'username', 'phone_number')

    fieldsets = UserAdmin.fieldsets + (
        ('Marketplace Information', {
            'fields': ('user_type', 'phone_number')}),
    )
    add_form = CustomUserCreationForm
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username',
                'email',
                'phone_number',
                'user_type',
                'password1',
                'password2',
            ),
        }),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):

    list_display = ('user', 'location', 'created_at')

    search_fields = ('user__username', 'user__email')
