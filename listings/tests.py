from io import BytesIO
import tempfile

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test.utils import override_settings
from django.urls import reverse

from accounts.models import User
from .forms import ListingImageForm
from .models import (
    Category,
    Enquiry,
    Favorite,
    Listing,
    ListingReport,
    RecentlyViewedListing,
)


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
            Image.new('RGB', (1, 1), color='red').save(
                image_data, format='PNG')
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
                self.assertContains(
                    detail_response, listing.images.first().image.url)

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
            reverse('update_listing_status', kwargs={
                    'slug': self.listing.slug}),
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

    def test_search_matches_title_and_description(self):
        response = self.client.get(reverse('listing_list'), {
                                   'q': 'good condition'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.listing.title)
        self.assertEqual(response.context['result_count'], 1)

    def test_search_matches_title(self):
        response = self.client.get(reverse('listing_list'), {'q': 'Laptop'})
        self.assertContains(response, 'Used Laptop')

    def test_category_filter(self):
        other_category = Category.objects.create(
            name='Test Fashion',
            slug='test-fashion',
        )
        Listing.objects.create(
            seller=self.seller, category=other_category, title='Running Shoes',
            description='Shoes in good condition', listing_type='product',
            price=1800, location='Chuka',
        )
        response = self.client.get(
            reverse('listing_list'),
            {'category': other_category.slug},
        )
        self.assertContains(response, 'Running Shoes')
        self.assertNotContains(response, 'Used Laptop')

    def test_listing_type_filter(self):
        self.listing.listing_type = Listing.ListingType.PRODUCT
        self.listing.save(update_fields=['listing_type'])
        response = self.client.get(reverse('listing_list'), {
                                   'type': Listing.ListingType.SERVICE})
        self.assertNotContains(response, self.listing.title)
        self.assertEqual(response.context['result_count'], 0)

    def test_location_and_price_filters(self):
        Listing.objects.create(
            seller=self.seller, category=self.category, title='Nairobi Laptop',
            description='Laptop in Nairobi', listing_type='product',
            price=50000, location='Nairobi',
        )
        response = self.client.get(reverse('listing_list'), {
            'location': 'Chuka', 'min_price': '20000', 'max_price': '30000',
        })
        self.assertContains(response, 'Used Laptop')
        self.assertNotContains(response, 'Nairobi Laptop')
        self.assertEqual(response.context['result_count'], 1)

    def test_sorting_by_lowest_price(self):
        cheaper = Listing.objects.create(
            seller=self.seller, category=self.category, title='Cheap Laptop',
            description='Affordable laptop', listing_type='product',
            price=5000, location='Chuka',
        )
        response = self.client.get(
            reverse('listing_list'), {'sort': 'price_low'})
        self.assertEqual(response.context['listings'][0], cheaper)

    def test_invalid_sort_uses_newest_default(self):
        response = self.client.get(reverse('listing_list'), {
                                   'sort': 'not-a-sort'})
        self.assertEqual(response.context['selected_sort'], 'newest')

    def test_pagination_preserves_search_filters(self):
        for number in range(13):
            Listing.objects.create(
                seller=self.seller, category=self.category,
                title=f'Chuka Item {number}', description='Pagination test item',
                listing_type='product', price=100 + number, location='Chuka',
            )
        response = self.client.get(reverse('listing_list'), {
                                   'q': 'Chuka', 'location': 'Chuka', 'page': '2'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['page_obj'].number, 2)
        self.assertIn('q=Chuka', response.context['pagination_query'])
        self.assertIn('location=Chuka', response.context['pagination_query'])

    def test_sold_listings_are_not_in_search_results(self):
        self.listing.status = Listing.Status.SOLD
        self.listing.save(update_fields=['status'])
        response = self.client.get(reverse('listing_list'), {'q': 'Laptop'})
        self.assertEqual(response.context['result_count'], 0)

    def test_invalid_price_filter_does_not_crash(self):
        response = self.client.get(reverse('listing_list'), {
                                   'min_price': 'not-a-number'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['result_count'], 1)

    def test_listing_status(self):

        self.listing.status = 'sold'
        self.listing.save()

        self.assertEqual(
            self.listing.status,
            'sold'
        )

    def test_buyer_can_save_and_remove_a_listing(self):
        self.client.force_login(self.buyer)
        favorite_url = reverse('toggle_favorite', kwargs={
                               'slug': self.listing.slug})

        response = self.client.post(favorite_url)

        self.assertRedirects(response, self.listing.get_absolute_url())
        self.assertTrue(
            Favorite.objects.filter(
                buyer=self.buyer,
                listing=self.listing,
            ).exists()
        )

        response = self.client.post(favorite_url)

        self.assertRedirects(response, self.listing.get_absolute_url())
        self.assertFalse(
            Favorite.objects.filter(
                buyer=self.buyer,
                listing=self.listing,
            ).exists()
        )

    def test_buyer_viewing_listing_is_recorded_once_and_refreshed(self):
        self.client.force_login(self.buyer)
        detail_url = reverse('listing_detail', kwargs={
                             'slug': self.listing.slug})

        self.client.get(detail_url)
        viewed = RecentlyViewedListing.objects.get(
            buyer=self.buyer,
            listing=self.listing,
        )
        first_viewed_at = viewed.viewed_at

        self.client.get(detail_url)

        viewed.refresh_from_db()
        self.assertEqual(
            RecentlyViewedListing.objects.filter(
                buyer=self.buyer,
                listing=self.listing,
            ).count(),
            1,
        )
        self.assertGreaterEqual(viewed.viewed_at, first_viewed_at)

    def test_buyer_can_access_saved_listings_page(self):
        Favorite.objects.create(buyer=self.buyer, listing=self.listing)
        self.client.force_login(self.buyer)

        for route_name in ('my_favorites', 'my_favourites'):
            with self.subTest(route_name=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, self.listing.title)

    def test_seller_cannot_save_or_enquire_about_own_listing(self):
        self.client.force_login(self.seller)

        favorite_response = self.client.post(
            reverse('toggle_favorite', kwargs={'slug': self.listing.slug})
        )
        enquiry_response = self.client.post(
            reverse('create_enquiry', kwargs={'slug': self.listing.slug}),
            {'message': 'Is this available?'},
        )

        self.assertRedirects(
            favorite_response, self.listing.get_absolute_url())
        self.assertRedirects(enquiry_response, self.listing.get_absolute_url())
        self.assertFalse(Favorite.objects.exists())
        self.assertFalse(Enquiry.objects.exists())

    def test_buyer_enquiry_can_be_replied_to_by_listing_seller(self):
        self.client.force_login(self.buyer)
        response = self.client.post(
            reverse('create_enquiry', kwargs={'slug': self.listing.slug}),
            {'message': 'Is this laptop still available?'},
        )

        self.assertRedirects(response, reverse('buyer_dashboard'))
        enquiry = Enquiry.objects.get(
            buyer=self.buyer,
            listing=self.listing,
        )
        self.assertEqual(enquiry.message, 'Is this laptop still available?')
        self.assertEqual(enquiry.status, Enquiry.Status.PENDING)
        self.assertContains(
            self.client.get(reverse('buyer_dashboard')),
            'Status: Pending',
        )

        self.client.force_login(self.seller)
        response = self.client.post(
            reverse('reply_to_enquiry', kwargs={'pk': enquiry.pk}),
            {'reply': 'Yes, it is available.'},
        )

        self.assertRedirects(response, reverse('seller_enquiries'))
        enquiry.refresh_from_db()
        self.assertEqual(enquiry.reply, 'Yes, it is available.')
        self.assertIsNotNone(enquiry.replied_at)
        self.assertEqual(enquiry.status, Enquiry.Status.RESPONDED)

    def test_buyer_dashboard_enquiry_count_increases_after_submission(self):
        self.client.force_login(self.buyer)
        dashboard_url = reverse('buyer_dashboard')

        self.assertEqual(
            self.client.get(dashboard_url).context['enquiries_count'],
            0,
        )
        self.client.post(
            reverse('create_enquiry', kwargs={'slug': self.listing.slug}),
            {'message': 'Is this laptop still available?'},
        )

        response = self.client.get(dashboard_url)
        self.assertEqual(response.context['enquiries_count'], 1)
        self.assertContains(response, 'Status: Pending')

    def test_buyer_cannot_reply_to_an_enquiry(self):
        enquiry = Enquiry.objects.create(
            listing=self.listing,
            buyer=self.buyer,
            message='Is this available?',
        )
        self.client.force_login(self.buyer)

        response = self.client.post(
            reverse('reply_to_enquiry', kwargs={'pk': enquiry.pk}),
            {'reply': 'Yes.'},
        )

        self.assertRedirects(response, reverse('home'))
        enquiry.refresh_from_db()
        self.assertEqual(enquiry.reply, '')

    def test_product_listing_preserves_selected_condition_and_service_is_not_applicable(self):
        self.client.force_login(self.seller)
        base_payload = {
            'category': str(self.category.pk),
            'description': 'Detailed listing description.',
            'price': '3000.00',
            'location': 'Chuka',
            'contact_phone': '0712345678',
            'images-TOTAL_FORMS': '0',
            'images-INITIAL_FORMS': '0',
            'images-MIN_NUM_FORMS': '0',
            'images-MAX_NUM_FORMS': '6',
        }

        self.client.post(reverse('listing_create'), {
            **base_payload,
            'title': 'Brand New Phone',
            'listing_type': Listing.ListingType.PRODUCT,
            'condition': Listing.Condition.NEW,
        })
        product = Listing.objects.get(title='Brand New Phone')
        self.assertEqual(product.condition, Listing.Condition.NEW)

        self.client.post(reverse('listing_create'), {
            **base_payload,
            'title': 'Laptop Repair Service',
            'listing_type': Listing.ListingType.SERVICE,
            'condition': Listing.Condition.NEW,
        })
        service = Listing.objects.get(title='Laptop Repair Service')
        self.assertEqual(service.condition, Listing.Condition.NOT_APPLICABLE)

    def test_primary_listing_image_is_selected_first(self):
        self.client.force_login(self.seller)

        def image_file(name):
            image_data = BytesIO()
            Image.new('RGB', (1, 1), color='blue').save(
                image_data, format='PNG')
            return SimpleUploadedFile(name, image_data.getvalue(), content_type='image/png')

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post(reverse('listing_create'), {
                    'title': 'Primary Photo Item',
                    'category': str(self.category.pk),
                    'listing_type': Listing.ListingType.PRODUCT,
                    'description': 'Testing primary image ordering.',
                    'condition': Listing.Condition.USED,
                    'price': '2000.00',
                    'location': 'Chuka',
                    'contact_phone': '0712345678',
                    'images-TOTAL_FORMS': '2',
                    'images-INITIAL_FORMS': '0',
                    'images-MIN_NUM_FORMS': '0',
                    'images-MAX_NUM_FORMS': '6',
                    'images-0-image': image_file('first-photo.png'),
                    'images-1-image': image_file('second-primary.png'),
                    'images-1-is_primary': 'on',
                })
                self.assertEqual(response.status_code, 302)
                listing = Listing.objects.get(title='Primary Photo Item')
                self.assertIn('second-primary',
                              listing.primary_image.image.name)

    def test_buyer_can_send_enquiry_via_dedicated_page_and_view_my_enquiries(self):
        self.client.force_login(self.buyer)
        send_url = reverse('send_enquiry', kwargs={'slug': self.listing.slug})

        get_response = self.client.get(send_url)
        self.assertEqual(get_response.status_code, 200)
        self.assertContains(get_response, self.listing.title)

        post_response = self.client.post(send_url, {
            'message': 'Please share the pickup location details.',
        })
        self.assertRedirects(post_response, reverse('my_enquiries'))

        enquiries_response = self.client.get(reverse('my_enquiries'))
        self.assertEqual(enquiries_response.status_code, 200)
        self.assertContains(enquiries_response,
                            'Please share the pickup location details.')
        self.assertContains(enquiries_response,
                            'Waiting for a reply from the seller.')

    def test_role_guards_on_my_listings_and_navbar_links(self):
        self.client.force_login(self.buyer)
        self.assertRedirects(self.client.get(
            reverse('my_listings')), reverse('home'))
        buyer_home = self.client.get(reverse('home'))
        self.assertContains(buyer_home, reverse('my_enquiries'))
        self.assertNotContains(buyer_home, reverse('seller_enquiries'))

        self.client.force_login(self.seller)
        self.assertRedirects(self.client.get(
            reverse('my_enquiries')), reverse('home'))
        seller_home = self.client.get(reverse('home'))
        self.assertContains(seller_home, reverse('seller_enquiries'))
        self.assertNotContains(seller_home, reverse('my_enquiries'))

    def test_removing_favorite_from_favourites_page_redirects_back_even_when_sold(self):
        Favorite.objects.create(buyer=self.buyer, listing=self.listing)
        self.listing.status = Listing.Status.SOLD
        self.listing.save(update_fields=['status'])

        self.client.force_login(self.buyer)
        favourites_page = self.client.get(reverse('my_favourites'))
        self.assertEqual(favourites_page.status_code, 200)
        self.assertContains(favourites_page, 'class="favourite-placeholder"')

        remove_response = self.client.post(
            reverse('toggle_favorite', kwargs={'slug': self.listing.slug}),
            {'next': reverse('my_favourites')},
        )
        self.assertRedirects(remove_response, reverse('my_favourites'))
        self.assertFalse(Favorite.objects.filter(
            buyer=self.buyer, listing=self.listing).exists())

    def test_buyer_can_report_listing_and_view_report_history(self):
        self.client.force_login(self.buyer)
        report_url = reverse(
            'report_listing',
            kwargs={'slug': self.listing.slug},
        )

        get_response = self.client.get(report_url)
        self.assertEqual(get_response.status_code, 200)

        post_response = self.client.post(report_url, {
            'reason': 'misleading',
            'description': 'The listing details appear inaccurate.',
        })
        self.assertRedirects(post_response, reverse('my_listing_reports'))

        report = ListingReport.objects.get(
            buyer=self.buyer,
            listing=self.listing,
        )
        self.assertEqual(report.status, ListingReport.Status.PENDING)

        history_response = self.client.get(reverse('my_listing_reports'))
        self.assertEqual(history_response.status_code, 200)
        self.assertContains(history_response, self.listing.title)
        self.assertContains(history_response, 'Misleading Information')

    def test_buyer_cannot_submit_duplicate_listing_report(self):
        ListingReport.objects.create(
            buyer=self.buyer,
            listing=self.listing,
            reason='scam',
        )
        self.client.force_login(self.buyer)

        response = self.client.post(
            reverse('report_listing', kwargs={'slug': self.listing.slug}),
            {
                'reason': 'other',
                'description': 'Another report.',
            },
        )

        self.assertRedirects(
            response,
            reverse('listing_detail', kwargs={'slug': self.listing.slug}),
        )
        self.assertEqual(ListingReport.objects.count(), 1)

    def test_listing_status_update_requires_post(self):
        self.client.force_login(self.seller)

        response = self.client.get(
            reverse(
                'update_listing_status',
                kwargs={'slug': self.listing.slug}
            )
        )

        self.assertEqual(response.status_code, 405)

        self.listing.refresh_from_db()
        self.assertEqual(
            self.listing.status,
            Listing.Status.AVAILABLE
        )

    def test_buyer_cannot_delete_listing(self):
        self.client.force_login(self.buyer)

        response = self.client.post(
            reverse(
                'listing_delete',
                kwargs={'slug': self.listing.slug}
            )
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            Listing.objects.filter(pk=self.listing.pk).exists()
        )

    def test_seller_cannot_modify_another_sellers_listing(self):
        another_seller = User.objects.create_user(
            username='another_seller',
            email='another@example.com',
            password='StrongPass123!',
            user_type='seller'
        )

        another_listing = Listing.objects.create(
            seller=another_seller,
            category=self.category,
            title='Another Seller Laptop',
            description='This belongs to another seller.',
            price=30000,
            location='Chuka'
        )

        self.client.force_login(self.seller)

        edit_response = self.client.post(
            reverse(
                'listing_update',
                kwargs={'slug': another_listing.slug}
            ),
            {'title': 'Unauthorized Change'}
        )

        delete_response = self.client.post(
            reverse(
                'listing_delete',
                kwargs={'slug': another_listing.slug}
            )
        )

        status_response = self.client.post(
            reverse(
                'update_listing_status',
                kwargs={'slug': another_listing.slug}
            ),
            {'status': Listing.Status.SOLD}
        )

        self.assertEqual(edit_response.status_code, 404)
        self.assertEqual(delete_response.status_code, 404)
        self.assertEqual(status_response.status_code, 404)

        another_listing.refresh_from_db()

        self.assertEqual(
            another_listing.title,
            'Another Seller Laptop'
        )

        self.assertEqual(
            another_listing.status,
            Listing.Status.AVAILABLE
        )

    def test_invalid_listing_status_is_rejected(self):
        self.client.force_login(self.seller)

        response = self.client.post(
            reverse(
                'update_listing_status',
                kwargs={'slug': self.listing.slug}
            ),
            {'status': 'fake_status'}
        )

        self.assertRedirects(
            response,
            reverse('my_listings')
        )

        self.listing.refresh_from_db()

        self.assertEqual(
            self.listing.status,
            Listing.Status.AVAILABLE
        )

    def test_listing_image_rejects_invalid_file(self):
        invalid_file = SimpleUploadedFile(
            'document.txt',
            b'This is not an image.',
            content_type='text/plain'
        )

        form = ListingImageForm(
            data={
                'alt_text': 'Invalid upload',
                'is_primary': False,
            },
            files={
                'image': invalid_file,
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn('image', form.errors)

    def test_seller_cannot_access_another_sellers_enquiry(self):
        another_seller = User.objects.create_user(
            username='seller_two',
            email='seller2@example.com',
            password='StrongPass123!',
            user_type='seller',
        )

        another_listing = Listing.objects.create(
            seller=another_seller,
            category=self.category,
            title='Another Laptop',
            description='Laptop belonging to another seller.',
            price=30000,
            location='Chuka',
        )

        enquiry = Enquiry.objects.create(
            listing=another_listing,
            buyer=self.buyer,
            message='Is this laptop available?',
        )

        self.client.force_login(self.seller)

        response = self.client.post(
            reverse('reply_to_enquiry', kwargs={'pk': enquiry.pk}),
            {'reply': 'Yes, available.'},
        )

        self.assertEqual(response.status_code, 404)

        enquiry.refresh_from_db()
        self.assertEqual(enquiry.reply, '')

    def test_buyer_cannot_access_another_buyers_enquiry(self):
        another_buyer = User.objects.create_user(
            username='buyer_two',
            email='buyer2@example.com',
            password='StrongPass123!',
            user_type='buyer',
        )

        enquiry = Enquiry.objects.create(
            listing=self.listing,
            buyer=another_buyer,
            message='Private buyer enquiry.',
        )

        self.client.force_login(self.buyer)

        response = self.client.get(reverse('my_enquiries'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Private buyer enquiry.')

        self.assertFalse(
            response.context['enquiries'].filter(
                pk=enquiry.pk
            ).exists()
        )

    def test_closed_enquiry_cannot_receive_reply(self):
        enquiry = Enquiry.objects.create(
            listing=self.listing,
            buyer=self.buyer,
            message='Is this laptop available?',
            status=Enquiry.Status.CLOSED,
        )

        self.client.force_login(self.seller)

        response = self.client.post(
            reverse('reply_to_enquiry', kwargs={'pk': enquiry.pk}),
            {'reply': 'Yes, available.'},
        )

        self.assertRedirects(response, reverse('seller_enquiries'))

        enquiry.refresh_from_db()

        self.assertEqual(enquiry.reply, '')
        self.assertEqual(enquiry.status, Enquiry.Status.CLOSED)

    def test_closed_enquiry_status_cannot_be_changed(self):
        enquiry = Enquiry.objects.create(
            listing=self.listing,
            buyer=self.buyer,
            message='Is this laptop available?',
            status=Enquiry.Status.CLOSED,
        )

        self.client.force_login(self.seller)

        response = self.client.post(
            reverse('update_enquiry_status', kwargs={'pk': enquiry.pk}),
            {'status': Enquiry.Status.PENDING},
        )

        self.assertRedirects(response, reverse('seller_enquiries'))

        enquiry.refresh_from_db()

        self.assertEqual(enquiry.status, Enquiry.Status.CLOSED)

    def test_responded_enquiry_cannot_return_to_pending(self):
        enquiry = Enquiry.objects.create(
            listing=self.listing,
            buyer=self.buyer,
            message='Is this laptop available?',
            reply='Yes, available.',
            status=Enquiry.Status.RESPONDED,
        )

        self.client.force_login(self.seller)

        response = self.client.post(
            reverse('update_enquiry_status', kwargs={'pk': enquiry.pk}),
            {'status': Enquiry.Status.PENDING},
        )

        self.assertRedirects(response, reverse('seller_enquiries'))

        enquiry.refresh_from_db()

        self.assertEqual(enquiry.status, Enquiry.Status.RESPONDED)

    def test_seller_cannot_submit_listing_report(self):
        self.client.force_login(self.seller)

        response = self.client.post(
            reverse(
                'report_listing',
                kwargs={'slug': self.listing.slug}
            ),
            {
                'reason': 'scam',
                'description': 'This listing is suspicious.',
            },
        )

        self.assertRedirects(response, reverse('home'))
        self.assertFalse(ListingReport.objects.exists())

    def test_buyer_cannot_report_own_listing(self):
        self.listing.seller = self.buyer
        self.listing.save(update_fields=['seller'])

        self.client.force_login(self.buyer)

        response = self.client.post(
            reverse(
                'report_listing',
                kwargs={'slug': self.listing.slug}
            ),
            {
                'reason': 'scam',
                'description': 'Reporting my own listing.',
            },
        )

        self.assertRedirects(
            response,
            reverse(
                'listing_detail',
                kwargs={'slug': self.listing.slug}
            ),
        )

        self.assertFalse(ListingReport.objects.exists())

    def test_buyer_can_only_see_own_listing_reports(self):
        another_buyer = User.objects.create_user(
            username='buyer_three',
            email='buyer3@example.com',
            password='StrongPass123!',
            user_type='buyer',
        )

        ListingReport.objects.create(
            buyer=self.buyer,
            listing=self.listing,
            reason='scam',
        )

        another_report = ListingReport.objects.create(
            buyer=another_buyer,
            listing=self.listing,
            reason='misleading',
            description='Private report belonging to another buyer.',
        )

        self.client.force_login(self.buyer)

        response = self.client.get(
            reverse('my_listing_reports')
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context['reports'].count(),
            1,
        )

        self.assertFalse(
            response.context['reports'].filter(
                pk=another_report.pk
            ).exists()
        )

        self.assertNotContains(
            response,
            'Private report belonging to another buyer.'
        )

    def test_seller_cannot_access_buyer_report_history(self):
        ListingReport.objects.create(
            buyer=self.buyer,
            listing=self.listing,
            reason='scam',
        )

        self.client.force_login(self.seller)

        response = self.client.get(
            reverse('my_listing_reports')
        )

        self.assertRedirects(response, reverse('home'))

    def test_non_staff_user_cannot_access_admin_dashboard(self):
        self.client.force_login(self.buyer)

        response = self.client.get('/admin/')

        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response.url)

    def test_archived_listing_cannot_be_reactivated_by_seller(self):
        self.listing.status = Listing.Status.ARCHIVED
        self.listing.save(update_fields=['status'])

        self.client.force_login(self.seller)

        response = self.client.post(
            reverse(
                'update_listing_status',
                kwargs={'slug': self.listing.slug},
            ),
            {'status': Listing.Status.AVAILABLE},
        )

        self.assertRedirects(
            response,
            reverse('my_listings'),
        )

        self.listing.refresh_from_db()

        self.assertEqual(
            self.listing.status,
            Listing.Status.ARCHIVED,
        )

    def test_seller_cannot_update_another_sellers_listing_status(self):
        another_seller = User.objects.create_user(
            username='status_owner',
            email='statusowner@example.com',
            password='StrongPass123!',
            user_type='seller',
        )

        another_listing = Listing.objects.create(
            seller=another_seller,
            category=self.category,
            title='Protected Listing',
            description='This listing belongs to another seller.',
            price=15000,
            location='Chuka',
        )

        self.client.force_login(self.seller)

        response = self.client.post(
            reverse(
                'update_listing_status',
                kwargs={'slug': another_listing.slug},
            ),
            {'status': Listing.Status.SOLD},
        )

        self.assertEqual(response.status_code, 404)

        another_listing.refresh_from_db()

        self.assertEqual(
            another_listing.status,
            Listing.Status.AVAILABLE,
        )

    def test_closed_enquiry_cannot_be_replied_to_after_locking(self):
        enquiry = Enquiry.objects.create(
            listing=self.listing,
            buyer=self.buyer,
            message='Is this laptop still available?',
            status=Enquiry.Status.CLOSED,
        )

        self.client.force_login(self.seller)

        response = self.client.post(
            reverse(
                'reply_to_enquiry',
                kwargs={'pk': enquiry.pk},
            ),
            {'reply': 'Yes, it is available.'},
        )

        self.assertEqual(response.status_code, 302)

        enquiry.refresh_from_db()

        self.assertEqual(
            enquiry.status,
            Enquiry.Status.CLOSED,
        )

        self.assertEqual(enquiry.reply, '')
        self.assertIsNone(enquiry.replied_at)

    def test_listing_status_cannot_be_changed_to_same_status(self):
        self.client.force_login(self.seller)

        response = self.client.post(
            reverse(
                'update_listing_status',
                kwargs={'slug': self.listing.slug},
            ),
            {'status': Listing.Status.AVAILABLE},
        )

        self.assertRedirects(
            response,
            reverse('my_listings'),
        )

        self.listing.refresh_from_db()

        self.assertEqual(
            self.listing.status,
            Listing.Status.AVAILABLE,
        )
