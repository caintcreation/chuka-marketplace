
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from .validators import normalize_kenyan_phone_number
from .forms import RegistrationForm, ProfileUpdateForm
from .models import User

from listings.forms import ListingForm
from listings.models import Category, Listing


class KenyanPhoneNumberValidatorTests(SimpleTestCase):

    def test_normalizes_local_mobile_numbers(self):
        test_cases = {
            '0712345678': '+254712345678',
            '0112345678': '+254112345678',
            '0700123456': '+254700123456',
        }

        for entered, expected in test_cases.items():
            with self.subTest(phone=entered):
                self.assertEqual(
                    normalize_kenyan_phone_number(entered),
                    expected,
                )

    def test_accepts_international_formats(self):
        test_cases = [
            '+254712345678',
            '254712345678',
        ]

        for entered in test_cases:
            with self.subTest(phone=entered):
                self.assertEqual(
                    normalize_kenyan_phone_number(entered),
                    '+254712345678',
                )

    def test_accepts_common_separators(self):
        self.assertEqual(
            normalize_kenyan_phone_number('+254 712 345 678'),
            '+254712345678',
        )

        self.assertEqual(
            normalize_kenyan_phone_number('0712-345-678'),
            '+254712345678',
        )

        self.assertEqual(
            normalize_kenyan_phone_number('(0712) 345 678'),
            '+254712345678',
        )

    def test_rejects_invalid_numbers(self):
        invalid_numbers = [
            '123456',
            '071234567',
            '07123456789',
            '0812345678',
            '+1234567890',
            '254812345678',
            'phone number',
            '071234567a',
        ]

        for phone in invalid_numbers:
            with self.subTest(phone=phone):
                with self.assertRaises(ValidationError):
                    normalize_kenyan_phone_number(phone)

    def test_empty_number_is_allowed(self):
        self.assertEqual(
            normalize_kenyan_phone_number(''),
            '',
        )


class KenyanPhoneNumberFormTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='phoneuser',
            email='phoneuser@example.com',
            password='StrongPass123!',
            phone_number='0712345678',
        )

        self.category, _created = Category.objects.get_or_create(
            slug='electronics',
            defaults={
                'name': 'Electronics',
                'is_active': True,
            },
        )

    def test_registration_normalizes_phone_number(self):
        form = RegistrationForm(data={
            'username': 'newphoneuser',
            'email': 'newphone@example.com',
            'phone_number': '0712345678',
            'user_type': 'buyer',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })

        self.assertTrue(form.is_valid(), form.errors)

        self.assertEqual(
            form.cleaned_data['phone_number'],
            '+254712345678',
        )

    def test_profile_update_normalizes_phone_number(self):
        form = ProfileUpdateForm(
            data={
                'username': self.user.username,
                'phone_number': '0112345678',
            },
            instance=self.user,
        )

        self.assertTrue(form.is_valid(), form.errors)

        self.assertEqual(
            form.cleaned_data['phone_number'],
            '+254112345678',
        )

    def test_listing_form_normalizes_contact_phone(self):
        form = ListingForm(data={
            'title': 'Samsung Smartphone',
            'category': self.category.pk,
            'listing_type': Listing.ListingType.PRODUCT,
            'description': 'A smartphone in excellent condition.',
            'condition': Listing.Condition.USED,
            'price': '15000',
            'location': 'Chuka',
            'contact_phone': '0712345678',
        })

        self.assertTrue(form.is_valid(), form.errors)

        self.assertEqual(
            form.cleaned_data['contact_phone'],
            '+254712345678',
        )

    def test_listing_form_rejects_invalid_contact_phone(self):
        form = ListingForm(data={
            'title': 'Samsung Smartphone',
            'category': self.category.pk,
            'listing_type': Listing.ListingType.PRODUCT,
            'description': 'A smartphone in excellent condition.',
            'condition': Listing.Condition.USED,
            'price': '15000',
            'location': 'Chuka',
            'contact_phone': '123456',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('contact_phone', form.errors)
