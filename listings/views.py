from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F, Q
from django.forms import inlineformset_factory
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ListingForm, ListingImageForm
from .models import Listing, ListingImage


ListingImageFormSet = inlineformset_factory(
    Listing,
    ListingImage,
    form=ListingImageForm,
    extra=3,
    max_num=6,
    validate_max=True,
    can_delete=True,
)


def available_listings():
    return Listing.objects.filter(
        status__in=(Listing.Status.AVAILABLE, Listing.Status.ACTIVE)
    )


def home(request):
    query = request.GET.get('q', '').strip()
    listings = available_listings().select_related('seller', 'category').prefetch_related('images')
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
    })


def listing_list(request):
    query = request.GET.get('q', '').strip()
    listings = available_listings().select_related('seller', 'category').prefetch_related('images')
    if query:
        listings = listings.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
            | Q(location__icontains=query)
        )
    return render(request, 'listings/listing_list.html', {
        'listings': listings.order_by('-created_at'),
        'search_query': query,
    })


def listing_detail(request, slug):
    listing = get_object_or_404(
        Listing.objects.select_related('seller', 'category').prefetch_related('images'),
        slug=slug,
    )
    if listing.status not in (Listing.Status.AVAILABLE, Listing.Status.ACTIVE):
        if request.user != listing.seller:
            raise Http404
    Listing.objects.filter(pk=listing.pk).update(views=F('views') + 1)
    listing.refresh_from_db(fields=['views'])
    return render(request, 'listings/listing_detail.html', {'listing': listing})


@login_required
def listing_create(request):
    if request.user.user_type != 'seller':
        messages.error(request, 'Only seller accounts can publish listings.')
        return redirect('home')

    if request.method == 'POST':
        form = ListingForm(request.POST)
        image_formset = ListingImageFormSet(request.POST, request.FILES, instance=Listing())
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
    listing = get_object_or_404(Listing, slug=slug, seller=request.user)
    if request.method == 'POST':
        form = ListingForm(request.POST, instance=listing)
        image_formset = ListingImageFormSet(request.POST, request.FILES, instance=listing)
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
    listing = get_object_or_404(Listing, slug=slug, seller=request.user)
    if request.method == 'POST':
        listing.delete()
        messages.success(request, 'Listing deleted successfully.')
        return redirect('my_listings')
    return render(request, 'listings/listing_confirm_delete.html', {'listing': listing})


@login_required
def my_listings(request):
    listings = Listing.objects.filter(seller=request.user).select_related('category').prefetch_related('images').order_by('-created_at')
    return render(request, 'listings/my_listings.html', {
        'listings': listings,
        'status_choices': Listing.Status.choices,
    })


@login_required
def update_listing_status(request, slug):
    listing = get_object_or_404(Listing, slug=slug, seller=request.user)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        valid_statuses = {choice[0] for choice in Listing.Status.choices}
        if new_status in valid_statuses:
            listing.status = new_status
            listing.save(update_fields=['status', 'updated_at'])
            messages.success(request, 'Listing status updated successfully.')
    return redirect('my_listings')