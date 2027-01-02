
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.files.uploadedfile import UploadedFile

from config.image_validation import validate_image_upload

from .models import User, UserProfile
from .validators import normalize_kenyan_phone_number


class RegistrationForm(UserCreationForm):

    email = forms.EmailField(required=True)

    user_type = forms.ChoiceField(
        choices=[
            ('buyer', 'Buyer'),
            ('seller', 'Seller'),
        ]
    )

    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'phone_number',
            'user_type',
            'password1',
            'password2',
        ]

    def clean_email(self):
        email = self.cleaned_data['email'].lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'An account with this email already exists.'
            )

        return email

    def clean_phone_number(self):
        return normalize_kenyan_phone_number(
            self.cleaned_data.get('phone_number', '')
        )


class ProfileUpdateForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ['username', 'phone_number']

    def clean_phone_number(self):
        return normalize_kenyan_phone_number(
            self.cleaned_data.get('phone_number', '')
        )


class UserProfileForm(forms.ModelForm):

    MAX_PROFILE_IMAGE_SIZE = 5 * 1024 * 1024
    MAX_PROFILE_IMAGE_PIXELS = 20_000_000

    class Meta:
        model = UserProfile
        fields = [
            'profile_picture',
            'location',
            'bio',
        ]

    def clean_profile_picture(self):
        image = self.cleaned_data.get('profile_picture')

        if not isinstance(image, UploadedFile):
            return image

        return validate_image_upload(
            image,
            max_size=self.MAX_PROFILE_IMAGE_SIZE,
            max_pixels=self.MAX_PROFILE_IMAGE_PIXELS,
        )
