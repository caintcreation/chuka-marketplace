from django.test import TestCase
from django.urls import reverse
from .models import User, UserProfile


class AccountTests(TestCase):

    def test_user_registration(self):

        response = self.client.post(
            reverse('register'),
            {
                'username': 'testbuyer',
                'email': 'buyer@example.com',
                'phone_number': '0712345678',
                'user_type': 'buyer',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            User.objects.filter(
                email='buyer@example.com'
            ).exists()
        )

        self.assertTrue(
            UserProfile.objects.filter(
                user__email='buyer@example.com'
            ).exists()
        )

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
