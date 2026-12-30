from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from listings.models import Category, Enquiry, Favorite, Listing, RecentlyViewedListing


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

    def test_buyer_dashboard_shows_saved_listing_and_enquiry_counts(self):
        Favorite.objects.create(
            buyer=self.buyer,
            listing=self.active_listing,
        )
        Enquiry.objects.create(
            buyer=self.buyer,
            listing=self.active_listing,
            message='Is this laptop available?',
        )
        self.client.force_login(self.buyer)

        response = self.client.get(reverse('buyer_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['favourites_count'], 1)
        self.assertEqual(response.context['enquiries_count'], 1)
        self.assertContains(response, 'My Active Laptop')
        self.assertContains(response, 'Is this laptop available?')

    def test_buyer_dashboard_shows_recently_viewed_listing(self):
        RecentlyViewedListing.objects.create(
            buyer=self.buyer,
            listing=self.active_listing,
        )
        self.client.force_login(self.buyer)

        response = self.client.get(reverse('buyer_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Recently Viewed')
        self.assertContains(response, 'My Active Laptop')
        self.assertContains(response, 'Viewed:')
        self.assertEqual(
            list(response.context['recently_viewed']),
            [RecentlyViewedListing.objects.get(
                buyer=self.buyer,
                listing=self.active_listing,
            )],
        )

    def test_seller_dashboard_shows_received_enquiries(self):
        Enquiry.objects.create(
            buyer=self.buyer,
            listing=self.active_listing,
            message='Can I collect this today?',
        )
        self.client.force_login(self.seller)

        response = self.client.get(reverse('seller_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['enquiries_count'], 1)
        self.assertContains(response, 'Can I collect this today?')
        self.assertContains(response, 'buyer1')

    def test_seller_enquiries_dashboard_counts_and_filters_all_statuses(self):
        Enquiry.objects.create(
            buyer=self.buyer,
            listing=self.active_listing,
            message='Is this item available?',
            status=Enquiry.Status.PENDING,
        )
        Enquiry.objects.create(
            buyer=self.buyer,
            listing=self.active_listing,
            message='Can you provide more details?',
            reply='Yes, here are the details.',
            status=Enquiry.Status.RESPONDED,
        )
        closed_enquiry = Enquiry.objects.create(
            buyer=self.buyer,
            listing=self.active_listing,
            message='I am no longer interested.',
            status=Enquiry.Status.CLOSED,
        )
        self.client.force_login(self.seller)

        response = self.client.get(reverse('seller_enquiries'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_enquiries'], 3)
        self.assertEqual(response.context['pending_count'], 1)
        self.assertEqual(response.context['responded_count'], 1)
        self.assertEqual(response.context['closed_count'], 1)
        self.assertContains(response, 'Closed')

        response = self.client.get(
            reverse('seller_enquiries'),
            {'status': Enquiry.Status.CLOSED},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context['enquiries']),
            [closed_enquiry],
        )

    def test_buyer_cannot_access_seller_enquiries_dashboard(self):
        self.client.force_login(self.buyer)

        response = self.client.get(reverse('seller_enquiries'))

        self.assertRedirects(response, reverse('home'))

    def test_seller_can_close_owned_enquiry(self):
        enquiry = Enquiry.objects.create(
            buyer=self.buyer,
            listing=self.active_listing,
            message='I am no longer interested.',
        )
        self.client.force_login(self.seller)

        response = self.client.post(
            reverse('update_enquiry_status', kwargs={'pk': enquiry.pk}),
            {'status': Enquiry.Status.CLOSED},
        )

        self.assertRedirects(response, reverse('seller_enquiries'))
        enquiry.refresh_from_db()
        self.assertEqual(enquiry.status, Enquiry.Status.CLOSED)

    def test_seller_reply_from_seller_enquiries_preserves_page_and_filter(self):
        enquiry = Enquiry.objects.create(
            buyer=self.buyer,
            listing=self.active_listing,
            message='Is delivery available in Chuka?',
        )
        self.client.force_login(self.seller)
        next_url = f"{reverse('seller_enquiries')}?status={Enquiry.Status.PENDING}"

        response = self.client.post(
            reverse('reply_to_enquiry', kwargs={'pk': enquiry.pk}),
            {
                'reply': 'Yes, free delivery within Chuka town.',
                'next': next_url,
            },
        )

        self.assertRedirects(response, next_url)
        enquiry.refresh_from_db()
        self.assertEqual(enquiry.status, Enquiry.Status.RESPONDED)
        self.assertEqual(enquiry.reply, 'Yes, free delivery within Chuka town.')
