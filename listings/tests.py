from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from .models import Category, Listing


class ListingTests(TestCase):

    def setUp(self):

        self.seller = User.objects.create_user(
            username='testseller',
            email='seller@example.com',
            password='StrongPass123!',
            user_type='seller'
        )

        self.buyer = User.objects.create_user(
            username='testbuyer',
            email='buyer@example.com',
            password='StrongPass123!',
            user_type='buyer'
        )

        self.category = Category.objects.create(
            name='Electronics'
        )

        self.listing = Listing.objects.create(
            seller=self.seller,
            category=self.category,
            title='Used Laptop',
            description='A laptop in good condition.',
            listing_type='product',
            condition='used',
            price=25000,
            location='Chuka',
            contact_phone='0712345678'
        )

    def test_listing_creation(self):

        self.assertEqual(
            Listing.objects.count(),
            1
        )

        self.assertEqual(
            self.listing.seller,
            self.seller
        )

    def test_listing_slug_generation(self):

        self.assertTrue(self.listing.slug)

    def test_listing_detail_page(self):

        response = self.client.get(
            reverse(
                'listing_detail',
                kwargs={'slug': self.listing.slug}
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_listing_view_count(self):

        self.client.get(
            reverse(
                'listing_detail',
                kwargs={'slug': self.listing.slug}
            )
        )

        self.listing.refresh_from_db()

        self.assertEqual(self.listing.views, 1)

    def test_buyer_cannot_create_listing(self):

        self.client.force_login(self.buyer)

        response = self.client.get(
            reverse('listing_create')
        )

        self.assertRedirects(response, reverse('home'))

    def test_seller_can_access_create_page(self):

        self.client.force_login(self.seller)

        response = self.client.get(
            reverse('listing_create')
        )

        self.assertEqual(response.status_code, 200)

    def test_buyer_cannot_edit_sellers_listing(self):

        self.client.force_login(self.buyer)

        response = self.client.get(
            reverse(
                'listing_update',
                kwargs={'slug': self.listing.slug}
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_listing_status(self):

        self.listing.status = 'sold'
        self.listing.save()

        self.assertEqual(
            self.listing.status,
            'sold'
        )
