from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import F, Q
from django.forms import inlineformset_factory
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (
    EnquiryForm,
    EnquiryReplyForm,
    ListingForm,
    ListingImageForm,
    ListingReportForm,
)
from .models import (
    Category,
    Enquiry,
    Favorite,
    Listing,
    ListingImage,
    ListingReport,
    RecentlyViewedListing,
)


ListingImageFormSet = inlineformset_factory(
    Listing,
    ListingImage,
    form=ListingImageForm,
    extra=3,
    max_num=6,
    validate_max=True,
    can_delete=True,
)


def _safe_redirect(request, fallback):
    """Redirect to a validated ``next`` URL from POST data, or ``fallback``."""
    next_url = request.POST.get('next', '').strip()
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect(fallback)


def available_listings():
    return Listing.objects.filter(
        status__in=(Listing.Status.AVAILABLE, Listing.Status.ACTIVE)
    )


def home(request):
    query = request.GET.get('q', '').strip()
    listings = available_listings().select_related(
        'seller', 'category').prefetch_related('images')
    if query:
        listings = listings.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
            | Q(location__icontains=query)
        )
    return render(request, 'home.html', {
        'recent_listings': listings.order_by('-created_at')[:8],
        'search_query': query,
        'categories': Category.objects.filter(is_active=True),
    })


def _valid_price(value):
    """Return a valid non-negative Decimal, or None for an empty/invalid value."""
    if not value:
        return None
    try:
        price = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not price.is_finite() or price < 0:
        return None
    return price


def listing_list(request):
    """Public search and discovery page for available marketplace listings."""
    query = request.GET.get('q', '').strip()[:200]
    category_slug = request.GET.get('category', '').strip()
    listing_type = request.GET.get('type', '').strip()
    location = request.GET.get('location', '').strip()[:150]
    min_price_raw = request.GET.get('min_price', '').strip()
    max_price_raw = request.GET.get('max_price', '').strip()
    min_price = _valid_price(min_price_raw)
    max_price = _valid_price(max_price_raw)

    listings = available_listings().select_related(
        'seller', 'category'
    ).prefetch_related('images')

    if query:
        listings = listings.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    categories = Category.objects.filter(is_active=True)
    if category_slug:
        if categories.filter(slug=category_slug).exists():
            listings = listings.filter(category__slug=category_slug)
        else:
            category_slug = ''

    valid_listing_types = {value for value,
                           _label in Listing.ListingType.choices}
    if listing_type in valid_listing_types:
        listings = listings.filter(listing_type=listing_type)
    else:
        listing_type = ''

    if location:
        listings = listings.filter(location__icontains=location)

    if min_price is not None:
        listings = listings.filter(price__gte=min_price)
    if max_price is not None:
        listings = listings.filter(price__lte=max_price)

    sort_options = {
        'newest': ('-created_at', '-pk'),
        'oldest': ('created_at', 'pk'),
        'price_low': ('price', '-created_at'),
        'price_high': ('-price', '-created_at'),
    }
    sort = request.GET.get('sort', 'newest')
    if sort not in sort_options:
        sort = 'newest'
    listings = listings.order_by(*sort_options[sort])

    result_count = listings.count()
    paginator = Paginator(listings, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    # Keep active filters when moving between result pages.
    pagination_params = request.GET.copy()
    pagination_params.pop('page', None)

    return render(request, 'listings/listing_list.html', {
        'listings': page_obj.object_list,
        'page_obj': page_obj,
        'paginator': paginator,
        'result_count': result_count,
        'search_query': query,
        'categories': categories,
        'listing_type_choices': Listing.ListingType.choices,
        'selected_category': category_slug,
        'selected_type': listing_type,
        'location_query': location,
        'min_price': min_price_raw,
        'max_price': max_price_raw,
        'selected_sort': sort,
        'pagination_query': pagination_params.urlencode(),
        'has_filters': bool(
            query or category_slug or listing_type or location
            or min_price_raw or max_price_raw or request.GET.get('sort')
        ),
    })


def listing_detail(request, slug):
    listing = get_object_or_404(
        Listing.objects.select_related(
            'seller', 'category').prefetch_related('images'),
        slug=slug,
    )
    if listing.status not in (Listing.Status.AVAILABLE, Listing.Status.ACTIVE):
        if request.user != listing.seller:
            raise Http404
    Listing.objects.filter(pk=listing.pk).update(views=F('views') + 1)
    listing.refresh_from_db(fields=['views'])
    listing.get_recently_viewed(request)
    is_buyer = (
        request.user.is_authenticated
        and request.user.user_type == 'buyer'
    )
    is_favorited = (
        is_buyer
        and Favorite.objects.filter(buyer=request.user, listing=listing).exists()
    )
    enquiry_form = (
        EnquiryForm()
        if is_buyer and request.user.pk != listing.seller_id
        else None
    )
    return render(request, 'listings/listing_detail.html', {
        'listing': listing,
        'is_favorited': is_favorited,
        'is_favourite': is_favorited,
        'enquiry_form': enquiry_form,
    })


@login_required
@require_POST
def toggle_favorite(request, slug):
    listing = get_object_or_404(Listing, slug=slug)
    if request.user.user_type != 'buyer':
        messages.error(request, 'Only buyer accounts can save listings.')
        return redirect(listing.get_absolute_url())

    favorite = Favorite.objects.filter(
        buyer=request.user,
        listing=listing,
    ).first()
    if favorite:
        favorite.delete()
        messages.success(request, 'Listing removed from your saved listings.')
    elif (
        request.user.pk != listing.seller_id
        and listing.status in (Listing.Status.AVAILABLE, Listing.Status.ACTIVE)
    ):
        Favorite.objects.get_or_create(buyer=request.user, listing=listing)
        messages.success(request, 'Listing saved to your buyer dashboard.')
    else:
        messages.error(request, 'This listing cannot be saved.')

    return _safe_redirect(request, listing.get_absolute_url())


@login_required
@require_POST
def create_enquiry(request, slug):
    listing = get_object_or_404(
        Listing,
        slug=slug,
        status__in=(Listing.Status.AVAILABLE, Listing.Status.ACTIVE),
    )
    if request.user.user_type != 'buyer':
        messages.error(request, 'Only buyer accounts can send enquiries.')
        return redirect(listing.get_absolute_url())
    if request.user.pk == listing.seller_id:
        messages.error(request, 'You cannot enquire about your own listing.')
        return redirect(listing.get_absolute_url())

    form = EnquiryForm(request.POST)
    if form.is_valid():
        enquiry = form.save(commit=False)
        enquiry.buyer = request.user
        enquiry.listing = listing
        enquiry.save()
        messages.success(request, 'Your enquiry was sent to the seller.')
        return redirect('buyer_dashboard')

    messages.error(request, next(iter(form.errors.values()))[0])
    return redirect(listing.get_absolute_url())



@login_required
@require_POST
def reply_to_enquiry(request, pk):
    if request.user.user_type != 'seller':
        messages.error(request, 'Only sellers can reply to enquiries.')
        return redirect('home')

    with transaction.atomic():
        enquiry = get_object_or_404(
            Enquiry.objects.select_for_update().select_related(
                'listing', 'buyer'
            ),
            pk=pk,
            listing__seller=request.user,
        )

        if enquiry.status == Enquiry.Status.CLOSED:
            messages.error(
                request,
                'Closed enquiries cannot receive replies.'
            )
            return _safe_redirect(request, 'seller_enquiries')

        form = EnquiryReplyForm(request.POST, instance=enquiry)

        if form.is_valid():
            enquiry.reply = form.cleaned_data['reply']
            enquiry.replied_at = timezone.now()
            enquiry.status = Enquiry.Status.RESPONDED

            enquiry.save(update_fields=[
                'reply',
                'replied_at',
                'status',
            ])

            messages.success(request, 'Your reply was saved.')

        else:
            messages.error(request, next(iter(form.errors.values()))[0])

    return _safe_redirect(request, 'seller_enquiries')



@login_required
@require_POST
def update_enquiry_status(request, pk):

    if request.user.user_type != 'seller':
        messages.error(request, 'Only sellers can manage enquiries.')
        return redirect('home')

    with transaction.atomic():
        enquiry = get_object_or_404(
            Enquiry.objects.select_for_update(),
            pk=pk,
            listing__seller=request.user,
        )

        new_status = request.POST.get('status', '').strip()

        valid_statuses = {
            value for value, label in Enquiry.Status.choices
        }

        if new_status not in valid_statuses:
            messages.error(request, 'Invalid enquiry status.')
            return _safe_redirect(request, 'seller_enquiries')

        if enquiry.status == Enquiry.Status.CLOSED:
            messages.error(
                request,
                'Closed enquiries cannot be changed.'
            )
            return _safe_redirect(request, 'seller_enquiries')

        if (
            new_status == Enquiry.Status.PENDING
            and enquiry.status != Enquiry.Status.PENDING
        ):
            messages.error(
                request,
                'A responded enquiry cannot be changed back to pending.'
            )
            return _safe_redirect(request, 'seller_enquiries')

        if (
            new_status == Enquiry.Status.RESPONDED
            and not enquiry.reply.strip()
        ):
            messages.error(
                request,
                'Reply to the buyer before marking this enquiry as responded.'
            )
            return _safe_redirect(request, 'seller_enquiries')

        enquiry.status = new_status
        enquiry.save(update_fields=['status'])

        messages.success(
            request,
            'Enquiry status updated successfully.'
        )

    return _safe_redirect(request, 'seller_enquiries')

@login_required
def listing_create(request):
    if request.user.user_type != 'seller':
        messages.error(request, 'Only seller accounts can publish listings.')
        return redirect('home')

    if request.method == 'POST':
        form = ListingForm(request.POST)
        image_formset = ListingImageFormSet(
            request.POST, request.FILES, instance=Listing())
        if form.is_valid() and image_formset.is_valid():
            with transaction.atomic():
                listing = form.save(commit=False)
                listing.seller = request.user
                listing.save()
                image_formset.instance = listing
                image_formset.save()
            messages.success(request, 'Your listing has been published.')
            return redirect('listing_detail', slug=listing.slug)
    else:
        form = ListingForm()
        image_formset = ListingImageFormSet()

    return render(request, 'listings/listing_form.html', {
        'form': form,
        'image_formset': image_formset,
        'page_title': 'Create Listing',
    })


@login_required
def listing_update(request, slug):
    listing = get_object_or_404(
        Listing,
        slug=slug,
        seller=request.user,
    )

    if request.user.user_type != 'seller':
        messages.error(request, 'Only sellers can edit listings.')
        return redirect('home')

    if request.method == 'POST':
        form = ListingForm(request.POST, instance=listing)
        image_formset = ListingImageFormSet(
            request.POST, request.FILES, instance=listing)
        if form.is_valid() and image_formset.is_valid():
            with transaction.atomic():
                form.save()
                image_formset.save()
            messages.success(request, 'Your listing has been updated.')
            return redirect('listing_detail', slug=listing.slug)
    else:
        form = ListingForm(instance=listing)
        image_formset = ListingImageFormSet(instance=listing)

    return render(request, 'listings/listing_form.html', {
        'form': form,
        'image_formset': image_formset,
        'page_title': 'Edit Listing',
        'listing': listing,
    })


@login_required
def listing_delete(request, slug):
    listing = get_object_or_404(
        Listing,
        slug=slug,
        seller=request.user,
    )

    if request.user.user_type != 'seller':
        messages.error(request, 'Only sellers can delete listings.')
        return redirect('home')

    if request.method == 'POST':
        listing.delete()
        messages.success(request, 'Listing deleted successfully.')
        return redirect('my_listings')

    return render(
        request,
        'listings/listing_confirm_delete.html',
        {'listing': listing},
    )


@login_required
def my_listings(request):
    if request.user.user_type != 'seller':
        messages.error(request, 'Only seller accounts can manage listings.')
        return redirect('home')

    listings = Listing.objects.filter(seller=request.user).select_related(
        'category').prefetch_related('images').order_by('-created_at')
    return render(request, 'listings/my_listings.html', {
        'listings': listings,
        'status_choices': Listing.Status.choices,
    })



@login_required
@require_POST
def update_listing_status(request, slug):
    if request.user.user_type != 'seller':
        messages.error(
            request,
            'Only sellers can update listing status.'
        )
        return redirect('home')

    with transaction.atomic():
        listing = get_object_or_404(
            Listing.objects.select_for_update(),
            slug=slug,
            seller=request.user,
        )

        new_status = request.POST.get('status', '').strip()

        valid_statuses = {
            value for value, label in Listing.Status.choices
        }

        if new_status not in valid_statuses:
            messages.error(request, 'Invalid listing status.')
            return redirect('my_listings')

        if listing.status == Listing.Status.ARCHIVED:
            messages.error(
                request,
                'Archived listings cannot be changed.'
            )
            return redirect('my_listings')

        if listing.status == new_status:
            messages.info(
                request,
                'The listing already has this status.'
            )
            return redirect('my_listings')

        listing.status = new_status
        listing.save(update_fields=['status', 'updated_at'])

        messages.success(
            request,
            'Listing status updated successfully.'
        )

    return redirect('my_listings')


@login_required
def my_favorites(request):
    if request.user.user_type != 'buyer':
        messages.error(request, 'Only buyers can access saved listings.')
        return redirect('home')

    favorites = Favorite.objects.filter(
        buyer=request.user
    ).select_related(
        'listing',
        'listing__category',
        'listing__seller'
    ).prefetch_related(
        'listing__images'
    )

    return render(request, 'listings/my_favorites.html', {
        'favorites': favorites,
        'favourites': favorites,
    })


@login_required
def my_recently_viewed_listings(request):
    if request.user.user_type != 'buyer':
        messages.error(
            request, 'Only buyers can access recently viewed listings.')
        return redirect('home')

    recently_viewed = RecentlyViewedListing.objects.filter(
        buyer=request.user
    ).select_related(
        'listing',
        'listing__category',
        'listing__seller'
    ).prefetch_related(
        'listing__images'
    ).order_by('-viewed_at')

    return render(request, 'listings/my_recently_viewed.html', {
        'recently_viewed': recently_viewed,
    })


@login_required
def send_enquiry(request, slug):
    if request.user.user_type != 'buyer':
        messages.error(request, 'Only buyers can send enquiries.')
        return redirect('home')

    listing = get_object_or_404(
        Listing,
        slug=slug,
        status__in=[
            Listing.Status.AVAILABLE,
            Listing.Status.ACTIVE
        ]
    )

    if listing.seller_id == request.user.id:
        messages.error(request, 'You cannot enquire about your own listing.')
        return redirect('listing_detail', slug=slug)

    if request.method == 'POST':
        form = EnquiryForm(request.POST)
        if form.is_valid():
            enquiry = form.save(commit=False)
            enquiry.buyer = request.user
            enquiry.listing = listing
            enquiry.save()
            messages.success(
                request,
                'Your enquiry has been sent successfully.'
            )
            return redirect('my_enquiries')
    else:
        form = EnquiryForm()

    return render(request, 'listings/send_enquiry.html', {
        'form': form,
        'listing': listing,
    })


@login_required
def my_enquiries(request):

    if request.user.user_type != 'buyer':
        messages.error(request, 'This page is for buyers only.')
        return redirect('home')

    enquiries = Enquiry.objects.filter(
        buyer=request.user
    ).select_related(
        'listing',
        'listing__seller',
    )

    return render(request, 'listings/my_enquiries.html', {
        'enquiries': enquiries,
    })


@login_required
def my_listing_reports(request):
    if request.user.user_type != 'buyer':
        messages.error(request, 'This page is for buyers only.')
        return redirect('home')

    reports = ListingReport.objects.filter(
        buyer=request.user
    ).select_related(
        'listing',
        'listing__seller',
    )

    return render(request, 'listings/my_listing_reports.html', {
        'reports': reports,
        'total_reports': reports.count(),
        'pending_count': reports.filter(status=ListingReport.Status.PENDING).count(),
        'under_review_count': reports.filter(status=ListingReport.Status.UNDER_REVIEW).count(),
        'resolved_count': reports.filter(status=ListingReport.Status.RESOLVED).count(),
        'dismissed_count': reports.filter(status=ListingReport.Status.DISMISSED).count(),
    })


@login_required
def report_listing(request, slug):

    if request.user.user_type != 'buyer':
        messages.error(request, 'Only buyers can report listings.')
        return redirect('home')

    listing = get_object_or_404(Listing, slug=slug)

    if listing.seller_id == request.user.id:
        messages.error(request, 'You cannot report your own listing.')
        return redirect('listing_detail', slug=slug)

    if ListingReport.objects.filter(
        buyer=request.user,
        listing=listing,
    ).exists():
        messages.warning(request, 'You have already reported this listing.')
        return redirect('listing_detail', slug=slug)

    if request.method == 'POST':
        form = ListingReportForm(request.POST)

        if form.is_valid():
            try:
                with transaction.atomic():
                    ListingReport.objects.create(
                        buyer=request.user,
                        listing=listing,
                        reason=form.cleaned_data['reason'],
                        description=form.cleaned_data['description'],
                    )

                messages.success(
                    request,
                    'Your report has been submitted successfully.'
                )

                return redirect('my_listing_reports')

            except IntegrityError:
                messages.warning(
                    request,
                    'You have already reported this listing.'
                )
                return redirect('listing_detail', slug=slug)

    else:
        form = ListingReportForm()

    return render(
        request,
        'listings/report_listing.html',
        {
            'listing': listing,
            'form': form,
        },
    )
