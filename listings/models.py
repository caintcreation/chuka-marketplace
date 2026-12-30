from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from django.utils import timezone


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return self.name


class Listing(models.Model):
    class ListingType(models.TextChoices):
        PRODUCT = 'product', 'Product'
        SERVICE = 'service', 'Service'
        PROPERTY = 'property', 'Property'

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        AVAILABLE = 'available', 'Available'
        ACTIVE = 'active', 'Active'
        SOLD = 'sold', 'Sold'
        INACTIVE = 'inactive', 'Inactive'
        ARCHIVED = 'archived', 'Archived'

    class Condition(models.TextChoices):
        NEW = 'new', 'New'
        USED = 'used', 'Used'
        REFURBISHED = 'refurbished', 'Refurbished'
        NOT_APPLICABLE = 'not applicable', 'Not applicable'

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=240, unique=True)
    description = models.TextField()
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='listings'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='listings'
    )
    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    listing_type = models.CharField(
        max_length=20,
        choices=ListingType.choices,
        default=ListingType.PRODUCT
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE
    )
    condition = models.CharField(
        max_length=20,
        choices=Condition.choices,
        default=Condition.NOT_APPLICABLE
    )
    location = models.CharField(max_length=150, default='Chuka')
    contact_phone = models.CharField(max_length=15, blank=True, default='')
    views = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or 'listing'
            slug = base_slug
            suffix = 1
            while Listing.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                suffix += 1
                slug = f'{base_slug}-{suffix}'
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def is_public(self):
        return self.status in (self.Status.AVAILABLE, self.Status.ACTIVE)

    @property
    def ordered_images(self):
        images = list(self.images.all())
        images.sort(key=lambda image: (not image.is_primary, image.created_at, image.pk))
        return images

    @property
    def primary_image(self):
        images = self.ordered_images
        return images[0] if images else None

    def get_absolute_url(self):
        return reverse('listing_detail', kwargs={'slug': self.slug})

    def get_recently_viewed(self, request):
        if request.user.is_authenticated and request.user.user_type == 'buyer':
            RecentlyViewedListing.objects.update_or_create(
                buyer=request.user,
                listing=self,
                defaults={'viewed_at': timezone.now()},
            )


class ListingImage(models.Model):
    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name='images'
    )
    image = models.ImageField(upload_to='listings/')
    alt_text = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Image for {self.listing}'


class Favorite(models.Model):
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='favorites',
    )
    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name='favorites',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)
        constraints = [
            models.UniqueConstraint(
                fields=('buyer', 'listing'),
                name='unique_buyer_listing_favorite',
            ),
        ]

    def __str__(self):
        return f'{self.buyer} saved {self.listing}'


class Enquiry(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        RESPONDED = 'responded', 'Responded'
        CLOSED = 'closed', 'Closed'

    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name='enquiries',
    )
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_enquiries',
    )
    message = models.TextField(max_length=2000)
    reply = models.TextField(max_length=2000, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    replied_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f'Enquiry from {self.buyer} about {self.listing}'

class RecentlyViewedListing(models.Model):
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='recently_viewed_listings',
    )
    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name='recently_viewed_by',
    )
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-viewed_at',)
        constraints = [
            models.UniqueConstraint(
                fields=('buyer', 'listing'),
                name='unique_buyer_listing_recently_viewed',
            ),
        ]

        indexes = [
            models.Index(fields=['buyer', 'viewed_at']),
        ]

    def __str__(self):
        return f'{self.buyer} recently viewed {self.listing}'


class Reason(models.TextChoices):
    SCAM = 'scam', 'Suspected Scam'
    MISLEADING = 'misleading', 'Misleading Information'
    INAPPROPRIATE = 'inappropriate', 'Inappropriate Content'
    DUPLICATE = 'duplicate', 'Duplicate Listing'
    WRONG_CATEGORY = 'wrong_category', 'Wrong Category'
    OTHER = 'other', 'Other'

class ListingReport(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        UNDER_REVIEW = 'under_review', 'Under Review'
        RESOLVED = 'resolved', 'Resolved'
        DISMISSED = 'dismissed', 'Dismissed'

    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reports',
    )

    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name='reports',
    )

    reason = models.CharField(
        max_length=30,
        choices=Reason.choices,
    )

    description = models.TextField(
        max_length=1000,
        blank=True,
        )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_reports',
    )

    admin_notes = models.TextField(blank=True)

    class Meta:
        ordering = ('-created_at',)

        constraints = [
            models.UniqueConstraint(
                fields=('buyer', 'listing'),
                name='unique_buyer_listing_report',
            ),
        ]

        indexes = [
            models.Index(fields=['buyer', 'created_at']),
        ]

    def __str__(self):
        return f'Report: {self.listing.title} by {self.buyer.username}'