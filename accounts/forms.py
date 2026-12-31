from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.files.uploadedfile import UploadedFile
from PIL import Image, UnidentifiedImageError

from .models import User, UserProfile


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


class ProfileUpdateForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ['username', 'phone_number']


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

        if image.size > self.MAX_PROFILE_IMAGE_SIZE:
            raise forms.ValidationError(
                'Profile image must not exceed 5 MB.'
            )

        try:
            with Image.open(image) as uploaded_image:
                pixel_count = uploaded_image.width * uploaded_image.height
                if pixel_count > self.MAX_PROFILE_IMAGE_PIXELS:
                    raise forms.ValidationError(
                        'Profile image dimensions are too large.'
                    )

                uploaded_image.verify()
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
            raise forms.ValidationError(
                'Upload a valid image file.'
            ) from exc
        finally:
            image.seek(0)

        return image
