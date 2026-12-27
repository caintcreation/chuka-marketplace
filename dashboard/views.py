from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import redirect, render

from listings.models import Listing


@login_required
def dashboard(request):

    # only seller account can access dashboard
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

    context = {
        'total_listings': total_listings,
        'active_listings': active_listings,
        'sold_listings': sold_listings,
        'inactive_listings': inactive_listings,
        'total_views': total_views,
        'recent_listings': recent_listings,
    }

    return render(request, 'dashboard/seller_dashboard.html', context)
