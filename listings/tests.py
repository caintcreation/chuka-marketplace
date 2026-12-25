from io import BytesIO
import tempfile

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test.utils import override_settings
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
            name='Test Electronics',
            slug='test-electronics',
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
        self.assertContains(response, self.listing.title)
        self.assertContains(response, self.listing.description)
        self.assertContains(response, 'KSh 25000.00')

    def test_seller_can_create_listing_with_multiple_photos(self):
        self.client.force_login(self.seller)

        def image_file(name):
            image_data = BytesIO()
            Image.new('RGB', (1, 1), color='red').save(image_data, format='PNG')
            return SimpleUploadedFile(
                name,
                image_data.getvalue(),
                content_type='image/png',
            )

        data = {
            'title': 'New Camera',
            'category': str(self.category.pk),
            'listing_type': Listing.ListingType.PRODUCT,
            'description': 'A camera for sale.',
            'condition': Listing.Condition.USED,
            'price': '1250.00',
            'location': 'Chuka',
            'contact_phone': '0712345678',
            'images-TOTAL_FORMS': '3',
            'images-INITIAL_FORMS': '0',
            'images-MIN_NUM_FORMS': '0',
            'images-MAX_NUM_FORMS': '6',
            'images-0-image': image_file('camera-front.png'),
            'images-1-image': image_file('camera-back.png'),
        }

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post(reverse('listing_create'), data)
                self.assertEqual(response.status_code, 302)

                listing = Listing.objects.get(title='New Camera')
                self.assertEqual(listing.images.count(), 2)
                detail_response = self.client.get(
                    reverse('listing_detail', kwargs={'slug': listing.slug})
                )
                self.assertContains(detail_response, listing.title)
                self.assertContains(detail_response, 'KSh 1250.00')
                self.assertContains(detail_response, listing.images.first().image.url)

    def test_active_listing_appears_in_public_listing_pages(self):
        self.listing.status = Listing.Status.ACTIVE
        self.listing.save(update_fields=['status'])

        for page in ('home', 'listing_list'):
            with self.subTest(page=page):
                response = self.client.get(reverse(page))
                self.assertContains(response, self.listing.title)

    def test_seller_can_edit_own_listing(self):
        self.client.force_login(self.seller)
        response = self.client.post(
            reverse('listing_update', kwargs={'slug': self.listing.slug}),
            {
                'title': 'Updated Laptop',
                'category': str(self.category.pk),
                'listing_type': self.listing.listing_type,
                'description': self.listing.description,
                'condition': self.listing.condition,
                'price': str(self.listing.price),
                'location': self.listing.location,
                'contact_phone': self.listing.contact_phone,
                'images-TOTAL_FORMS': '0',
                'images-INITIAL_FORMS': '0',
                'images-MIN_NUM_FORMS': '0',
                'images-MAX_NUM_FORMS': '6',
            },
        )

        self.assertEqual(response.status_code, 302)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.title, 'Updated Laptop')

    def test_seller_can_delete_own_listing(self):
        self.client.force_login(self.seller)
        response = self.client.post(
            reverse('listing_delete', kwargs={'slug': self.listing.slug})
        )

        self.assertRedirects(response, reverse('my_listings'))
        self.assertFalse(Listing.objects.filter(pk=self.listing.pk).exists())

    def test_sold_listing_is_hidden_from_public_pages(self):
        self.client.force_login(self.seller)
        response = self.client.post(
            reverse('update_listing_status', kwargs={'slug': self.listing.slug}),
            {'status': Listing.Status.SOLD},
        )
        self.assertRedirects(response, reverse('my_listings'))

        self.listing.refresh_from_db()
        self.assertEqual(self.listing.status, Listing.Status.SOLD)
        for page in ('home', 'listing_list'):
            with self.subTest(page=page):
                public_response = self.client.get(reverse(page))
                self.assertNotContains(public_response, self.listing.title)

        self.client.force_login(self.buyer)
        detail_response = self.client.get(
            reverse('listing_detail', kwargs={'slug': self.listing.slug})
        )
        self.assertEqual(detail_response.status_code, 404)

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
        self.assertContains(response, 'Electronics')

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
