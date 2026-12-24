from django.db import migrations, models
from django.utils.text import slugify


def populate_listing_slugs(apps, schema_editor):
    Listing = apps.get_model('listings', 'Listing')
    for listing in Listing.objects.all():
        base = slugify(listing.title) or f'listing-{listing.pk}'
        slug = base
        suffix = 1
        while Listing.objects.filter(slug=slug).exclude(pk=listing.pk).exists():
            suffix += 1
            slug = f'{base}-{suffix}'
        listing.slug = slug
        listing.save(update_fields=['slug'])


class Migration(migrations.Migration):
    dependencies = [
        ('listings', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='listing',
            name='slug',
            field=models.SlugField(blank=True, max_length=240, null=True),
        ),
        migrations.AddField(
            model_name='listing',
            name='condition',
            field=models.CharField(choices=[('new', 'New'), ('used', 'Used'), ('refurbished', 'Refurbished'), ('not applicable', 'Not applicable')], default='not applicable', max_length=20),
        ),
        migrations.AddField(
            model_name='listing',
            name='location',
            field=models.CharField(default='Chuka', max_length=150),
        ),
        migrations.AddField(
            model_name='listing',
            name='contact_phone',
            field=models.CharField(blank=True, default='', max_length=15),
        ),
        migrations.AddField(
            model_name='listingimage',
            name='alt_text',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='listingimage',
            name='is_primary',
            field=models.BooleanField(default=False),
        ),
        migrations.AlterField(
            model_name='listing',
            name='status',
            field=models.CharField(choices=[('draft', 'Draft'), ('available', 'Available'), ('active', 'Active'), ('sold', 'Sold'), ('inactive', 'Inactive'), ('archived', 'Archived')], default='available', max_length=20),
        ),
        migrations.RunPython(populate_listing_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='listing',
            name='slug',
            field=models.SlugField(max_length=240, unique=True),
        ),
    ]
