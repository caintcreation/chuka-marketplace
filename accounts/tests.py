from importlib import reload
from uuid import uuid4

from django.core.files.base import ContentFile
from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import clear_url_caches, reverse
from unittest.mock import patch

import config.urls as project_urls

from .forms import RegistrationForm
from .models import User, UserProfile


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
        self.assertContains(response, 'An account with this email already exists')
        self.assertEqual(User.objects.filter(email='existing@example.com').count(), 1)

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
        self.assertContains(response, 'An account with this email already exists')
        self.assertEqual(User.objects.filter(email='raced@example.com').count(), 1)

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
