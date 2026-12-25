from django.db import migrations
from django.utils.text import slugify


DEFAULT_CATEGORIES = (
    'Electronics',
    'Fashion',
    'Furniture',
    'Accommodation',
    'Services',
    'Other',
)


def create_default_categories(apps, schema_editor):
    Category = apps.get_model('listings', 'Category')
    categories = Category.objects.using(schema_editor.connection.alias)

    for name in DEFAULT_CATEGORIES:
        if categories.filter(name=name).exists():
            continue

        base_slug = slugify(name)
        slug = base_slug
        suffix = 2
        while categories.filter(slug=slug).exists():
            slug = f'{base_slug}-{suffix}'
            suffix += 1

        categories.create(name=name, slug=slug, is_active=True)


class Migration(migrations.Migration):

    dependencies = [
        ('listings', '0002_listing_market_fields'),
    ]

    operations = [
        migrations.RunPython(
            create_default_categories,
            migrations.RunPython.noop,
        ),
    ]
