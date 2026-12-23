from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, UserProfile


class RegistrationForm(UserCreationForm):

    email = forms.EmailField(required=True)

    phone_number = forms.CharField(
        max_length=15,
        required=False
    )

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

    class Meta:
        model = UserProfile
        fields = ['profile_picture', 'location', 'bio']
