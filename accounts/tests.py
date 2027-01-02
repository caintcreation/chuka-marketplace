from io import BytesIO
from importlib import reload
from tempfile import TemporaryDirectory
from uuid import uuid4

from PIL import Image
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import clear_url_caches, reverse
from unittest.mock import patch

import config.urls as project_urls

from .forms import RegistrationForm, UserProfileForm
from .models import User, UserProfile


def make_profile_image(width=2, height=2, image_format='PNG'):
    image_data = BytesIO()
    Image.new('RGB', (width, height), color='green').save(
        image_data,
        format=image_format,
    )
    return SimpleUploadedFile(
        f'profile.{image_format.lower()}',
        image_data.getvalue(),
        content_type=f'image/{image_format.lower()}',
    )


class AccountTests(TestCase):

    def test_seller_registration_exposes_listing_actions(self):

        response = self.client.post(
            reverse('register'),
            {
                'username': 'testseller',
                'email': 'seller@example.com',
                'phone_number': '0712345678',
                'user_type': 'seller',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            User.objects.filter(
                email='seller@example.com',
                user_type='seller',
            ).exists()
        )

        self.assertTrue(
            UserProfile.objects.filter(
                user__email='seller@example.com'
            ).exists()
        )
        home_response = self.client.get(reverse('home'))
        self.assertContains(home_response, reverse('listing_create'))
        self.assertContains(home_response, reverse('my_listings'))

    def test_registration_rejects_an_existing_email(self):
        User.objects.create_user(
            username='existinguser',
            email='existing@example.com',
            password='StrongPass123!',
        )

        response = self.client.post(
            reverse('register'),
            {
                'username': 'newusername',
                'email': 'existing@example.com',
                'phone_number': '0712345678',
                'user_type': 'seller',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, 'An account with this email already exists')
        self.assertEqual(User.objects.filter(
            email='existing@example.com').count(), 1)

    def test_registration_handles_duplicate_email_at_save_time(self):
        registration_is_valid = RegistrationForm.is_valid

        def validate_then_create_competing_account(form):
            valid = registration_is_valid(form)
            if valid:
                User.objects.create_user(
                    username='competinguser',
                    email=form.cleaned_data['email'],
                    password='StrongPass123!',
                )
            return valid

        with patch.object(
            RegistrationForm,
            'is_valid',
            validate_then_create_competing_account,
        ):
            response = self.client.post(
                reverse('register'),
                {
                    'username': 'newusername',
                    'email': 'raced@example.com',
                    'phone_number': '0712345678',
                    'user_type': 'seller',
                    'password1': 'StrongPass123!',
                    'password2': 'StrongPass123!',
                }
            )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, 'An account with this email already exists')
        self.assertEqual(User.objects.filter(
            email='raced@example.com').count(), 1)

    def test_registration_rejects_invalid_phone_number(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'invalidphone',
                'email': 'invalid-phone@example.com',
                'phone_number': 'invalid',
                'user_type': 'buyer',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            User.objects.filter(email='invalid-phone@example.com').exists()
        )
        self.assertContains(response, 'Enter a valid phone number.')

    def test_user_login(self):

        User.objects.create_user(
            username='seller',
            email='seller@example.com',
            password='StrongPass123!',
            user_type='seller'
        )

        response = self.client.post(
            reverse('login'),
            {
                'username': 'seller@example.com',
                'password': 'StrongPass123!',
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            self.client.session.get('_auth_user_id')
        )
        home_response = self.client.get(reverse('home'))
        self.assertContains(home_response, reverse('listing_create'))
        self.assertContains(home_response, reverse('my_listings'))

    def test_invalid_login_renders_form_errors(self):
        response = self.client.post(
            reverse('login'),
            {
                'username': 'unknown@example.com',
                'password': 'wrong-password',
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'Please enter a correct email and password.'
        )

    def test_profile_requires_login(self):

        response = self.client.get(
            reverse('profile')
        )

        self.assertEqual(response.status_code, 302)

    def test_profile_form_accepts_valid_image(self):
        user = User.objects.create_user(
            username='profileuser',
            email='profile@example.com',
            password='StrongPass123!',
        )
        profile = UserProfile.objects.create(user=user)
        form = UserProfileForm(
            data={'location': 'Chuka', 'bio': ''},
            files={'profile_picture': make_profile_image()},
            instance=profile,
        )

        self.assertTrue(form.is_valid(), form.errors)

    
    def test_profile_form_rejects_unsupported_gif_images(self):
        user = User.objects.create_user(
            username='profileuser',
            email='profile@example.com',
            password='StrongPass123!',
        )

        profile = UserProfile.objects.create(user=user)

        form = UserProfileForm(
            data={'location': 'Chuka', 'bio': ''},
            files={
                'profile_picture': make_profile_image(
                    image_format='GIF'
                )
            },
            instance=profile,
        )

        self.assertFalse(form.is_valid())
        self.assertIn('profile_picture', form.errors)
        self.assertIn(
            'Only JPEG, PNG and WEBP images are allowed.',
            form.errors['profile_picture'],
        )


    def test_profile_form_rejects_invalid_image_content(self):
        user = User.objects.create_user(
            username='profileuser',
            email='profile@example.com',
            password='StrongPass123!',
        )
        profile = UserProfile.objects.create(user=user)
        form = UserProfileForm(
            data={'location': 'Chuka', 'bio': ''},
            files={
                'profile_picture': SimpleUploadedFile(
                    'profile.png',
                    b'<script>alert("not an image")</script>',
                    content_type='image/png',
                ),
            },
            instance=profile,
        )

        self.assertFalse(form.is_valid())
        self.assertIn('profile_picture', form.errors)

    def test_profile_form_rejects_oversized_image(self):
        user = User.objects.create_user(
            username='profileuser',
            email='profile@example.com',
            password='StrongPass123!',
        )
        profile = UserProfile.objects.create(user=user)
        with patch.object(UserProfileForm, 'MAX_PROFILE_IMAGE_SIZE', 1):
            form = UserProfileForm(
                data={'location': 'Chuka', 'bio': ''},
                files={'profile_picture': make_profile_image()},
                instance=profile,
            )

            self.assertFalse(form.is_valid())
            self.assertIn(
                'Image size must not exceed 5 MB.',
                form.errors['profile_picture'],
            )

    def test_profile_form_preserves_existing_image_when_not_replaced(self):
        user = User.objects.create_user(
            username='profileuser',
            email='profile@example.com',
            password='StrongPass123!',
        )
        profile = UserProfile.objects.create(user=user)
        profile.profile_picture.name = 'profiles/current.png'
        form = UserProfileForm(
            data={'location': 'Chuka', 'bio': 'Updated bio'},
            instance=profile,
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(
            form.cleaned_data['profile_picture'].name,
            'profiles/current.png',
        )

    def test_profile_view_saves_uploaded_image(self):
        user = User.objects.create_user(
            username='profileuser',
            email='profile@example.com',
            password='StrongPass123!',
        )
        self.client.force_login(user)

        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post(
                    reverse('profile'),
                    {
                        'username': user.username,
                        'phone_number': '',
                        'location': 'Chuka',
                        'bio': '',
                        'profile_picture': make_profile_image(),
                    },
                )

                self.assertEqual(response.status_code, 302)
                profile = UserProfile.objects.get(user=user)
                self.assertTrue(
                    profile.profile_picture.name.startswith('profiles/'))
                self.assertTrue(profile.profile_picture.storage.exists(
                    profile.profile_picture.name
                ))

    def test_profile_picture_is_displayed_and_served(self):
        user = User.objects.create_user(
            username='profileuser',
            email='profile@example.com',
            password='StrongPass123!'
        )
        profile = UserProfile.objects.create(user=user)
        self.client.force_login(user)

        profile.profile_picture.save(
            f'{uuid4().hex}.jpg',
            ContentFile(b'profile image'),
            save=True
        )
        original_debug = settings.DEBUG
        try:
            with override_settings(DEBUG=True):
                reload(project_urls)
                clear_url_caches()
                response = self.client.get(reverse('profile'))
                image_response = self.client.get(profile.profile_picture.url)

                self.assertContains(response, 'class="profile-avatar"')
                self.assertEqual(image_response.status_code, 200)
                self.assertEqual(
                    b''.join(image_response.streaming_content),
                    b'profile image'
                )
        finally:
            profile.profile_picture.delete(save=True)
            with override_settings(DEBUG=original_debug):
                reload(project_urls)
                clear_url_caches()

    def test_logout_requires_post(self):
        user = User.objects.create_user(
            username='logoutuser',
            email='logout@example.com',
            password='StrongPass123!'
        )
        self.client.force_login(user)

        response = self.client.get(reverse('logout'))

        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.client.session.get('_auth_user_id'))

    def test_post_logout_ends_session(self):
        user = User.objects.create_user(
            username='logoutuser2',
            email='logout2@example.com',
            password='StrongPass123!'
        )
        self.client.force_login(user)

        response = self.client.post(reverse('logout'))

        self.assertEqual(response.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_registration_cannot_create_admin_account(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'fakeadmin',
                'email': 'fakeadmin@example.com',
                'phone_number': '0712345678',
                'user_type': 'admin',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            User.objects.filter(email='fakeadmin@example.com').exists()
        )

    def test_login_rejects_external_redirect(self):
        User.objects.create_user(
            username='redirectuser',
            email='redirect@example.com',
            password='StrongPass123!'
        )

        response = self.client.post(
            reverse('login'),
            {
                'username': 'redirect@example.com',
                'password': 'StrongPass123!',
                'next': 'https://malicious-example.com',
            }
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('home'))

    def test_authenticated_user_cannot_register_again(self):
        user = User.objects.create_user(
            username='existinguser2',
            email='existing2@example.com',
            password='StrongPass123!'
        )
        self.client.force_login(user)

        response = self.client.get(reverse('register'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('home'))
