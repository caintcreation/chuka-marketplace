from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from listings.models import Category, Listing


class SellerDashboardTests(TestCase):

    def setUp(self):

        self.seller = User.objects.create_user(
            username='seller1',
            email='seller1@example.com',
            password='StrongPass123!',
            user_type='seller'
        )

        self.other_seller = User.objects.create_user(
            username='seller2',
            email='seller2@example.com',
            password='StrongPass123!',
            user_type='seller'
        )

        self.buyer = User.objects.create_user(
            username='buyer1',
            email='buyer1@example.com',
            password='StrongPass123!',
            user_type='buyer'
        )

        self.category, _ = Category.objects.get_or_create(
            slug='electronics',
            defaults={'name': 'Electronics'},
        )

        self.active_listing = Listing.objects.create(
            seller=self.seller,
            category=self.category,
            title='My Active Laptop',
            description='Laptop for sale',
            price=25000,
            listing_type='product',
            status=Listing.Status.AVAILABLE,
            views=20
        )

        self.sold_listing = Listing.objects.create(
            seller=self.seller,
            category=self.category,
            title='My Sold Phone',
            description='Phone sold',
            price=10000,
            listing_type='product',
            status=Listing.Status.SOLD,
            views=10
        )

        self.inactive_listing = Listing.objects.create(
            seller=self.seller,
            category=self.category,
            title='My Draft Product',
            description='Draft listing',
            price=5000,
            listing_type='product',
            status=Listing.Status.DRAFT,
            views=0
        )

        self.other_listing = Listing.objects.create(
            seller=self.other_seller,
            category=self.category,
            title='Another Seller Product',
            description='Private seller listing',
            price=15000,
            listing_type='product',
            views=100
        )

    def test_seller_can_access_dashboard(self):

        self.client.force_login(self.seller)

        response = self.client.get(
            reverse('seller_dashboard')
        )

        self.assertEqual(response.status_code, 200)

    def test_buyer_cannot_access_seller_dashboard(self):

        self.client.force_login(self.buyer)

        response = self.client.get(
            reverse('seller_dashboard')
        )

        self.assertRedirects(
            response,
            reverse('home')
        )

    def test_anonymous_user_is_redirected_to_login(self):

        response = self.client.get(
            reverse('seller_dashboard')
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_dashboard_statistics_are_correct(self):

        self.client.force_login(self.seller)

        response = self.client.get(
            reverse('seller_dashboard')
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context['total_listings'],
            3
        )

        self.assertEqual(
            response.context['active_listings'],
            1
        )

        self.assertEqual(
            response.context['sold_listings'],
            1
        )

        self.assertEqual(
            response.context['inactive_listings'],
            1
        )

        self.assertEqual(
            response.context['total_views'],
            30
        )

    def test_dashboard_only_displays_own_listings(self):

        self.client.force_login(self.seller)

        response = self.client.get(
            reverse('seller_dashboard')
        )

        self.assertContains(response, 'My Active Laptop')

        self.assertNotContains(
            response,
            'Another Seller Product'
        )

    def test_dashboard_displays_account_information(self):

        self.client.force_login(self.seller)

        response = self.client.get(
            reverse('seller_dashboard')
        )

        self.assertContains(
            response,
            'seller1@example.com'
        )
