from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.shortcuts import redirect, render

from listings.models import Enquiry, Favorite, Listing, RecentlyViewedListing


@login_required
def dashboard(request):

    # Only sellers can access the seller dashboard.
    if request.user.user_type != 'seller':
        return redirect('home')

    seller_listings = Listing.objects.filter(
        seller=request.user
    )

    total_listings = seller_listings.count()

    active_listings = seller_listings.filter(
        status__in=[
            Listing.Status.AVAILABLE,
            Listing.Status.ACTIVE
        ]
    ).count()

    sold_listings = seller_listings.filter(
        status=Listing.Status.SOLD
    ).count()

    inactive_listings = seller_listings.exclude(
        status__in=[
            Listing.Status.AVAILABLE,
            Listing.Status.ACTIVE,
            Listing.Status.SOLD,
        ]
    ).count()

    total_views = seller_listings.aggregate(
        total_views=Sum('views')
    )['total_views'] or 0

    recent_listings = seller_listings.select_related(
        'category'
    ).prefetch_related(
        'images'
    ).order_by('-updated_at')[:6]
    seller_enquiries = Enquiry.objects.filter(
        listing__seller=request.user
    ).select_related(
        'buyer',
        'listing',
    )

    context = {
        'total_listings': total_listings,
        'active_listings': active_listings,
        'sold_listings': sold_listings,
        'inactive_listings': inactive_listings,
        'total_views': total_views,
        'recent_listings': recent_listings,
        'enquiries_count': seller_enquiries.count(),
        'recent_enquiries': seller_enquiries[:6],
    }

    return render(
        request,
        'dashboard/seller_dashboard.html',
        context
    )


@login_required
def buyer_dashboard(request):

    # Only buyers can access this dashboard.
    if request.user.user_type != 'buyer':
        return redirect('home')

    available_listings = Listing.objects.filter(
        status__in=[
            Listing.Status.AVAILABLE,
            Listing.Status.ACTIVE
        ]
    ).select_related(
        'category',
        'seller'
    ).prefetch_related(
        'images'
    ).order_by('-created_at')

    recent_listings = available_listings[:6]
    saved_favorites = Favorite.objects.filter(
        buyer=request.user
    ).select_related(
        'listing',
        'listing__category',
    ).prefetch_related(
        'listing__images'
    )
    buyer_enquiries = Enquiry.objects.filter(
        buyer=request.user
    ).select_related(
        'listing',
        'listing__seller',
    )
    recently_viewed = RecentlyViewedListing.objects.filter(
        buyer=request.user
    ).select_related(
        'listing',
        'listing__category',
    ).prefetch_related(
        'listing__images'
    ).order_by('-viewed_at')[:6]

    context = {
        'recent_listings': recent_listings,
        'total_available_listings': available_listings.count(),
        'favourites_count': saved_favorites.count(),
        'saved_favorites': saved_favorites[:6],
        'enquiries_count': buyer_enquiries.count(),
        'recent_enquiries': buyer_enquiries[:6],
        'recently_viewed': recently_viewed,
    }

    return render(
        request,
        'dashboard/buyer_dashboard.html',
        context
    )


@login_required
def seller_enquiries(request):
    if request.user.user_type != 'seller':
        return redirect('home')

    seller_enquiries = Enquiry.objects.filter(
        listing__seller=request.user
    )
    selected_status = request.GET.get('status', '').strip()
    valid_statuses = set(Enquiry.Status.values)

    if selected_status and selected_status not in valid_statuses:
        return redirect('seller_enquiries')

    enquiries = seller_enquiries.select_related(
        'buyer',
        'listing',
        'listing__category',
    ).order_by('-created_at')
    if selected_status:
        enquiries = enquiries.filter(status=selected_status)

    status_counts = seller_enquiries.aggregate(
        total=Count('pk'),
        pending=Count('pk', filter=Q(status=Enquiry.Status.PENDING)),
        responded=Count('pk', filter=Q(status=Enquiry.Status.RESPONDED)),
        closed=Count('pk', filter=Q(status=Enquiry.Status.CLOSED)),
    )

    context = {
        'enquiries': enquiries,
        'selected_status': selected_status,
        'status_choices': Enquiry.Status.choices,
        'total_enquiries': status_counts['total'],
        'pending_count': status_counts['pending'],
        'responded_count': status_counts['responded'],
        'closed_count': status_counts['closed'],
    }

    return render(
        request,
        'dashboard/seller_enquiries.html',
        context,
    )