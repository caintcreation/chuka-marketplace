from django import forms
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from PIL import Image

from .models import (
    Category,
    Enquiry,
    Listing,
    ListingImage,
    ListingReport,
)

class ListingForm(forms.ModelForm):

    class Meta:
        model = Listing

        fields = [
            'title',
            'category',
            'listing_type',
            'description',
            'condition',
            'price',
            'location',
            'contact_phone',
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'Enter listing title',
            }),

            'description': forms.Textarea(attrs={
                'rows': 5,
                'placeholder': 'Describe your product or service',
            }),

            'price': forms.NumberInput(attrs={
                'min': '0.01',
                'step': '0.01',
            }),

            'location': forms.TextInput(attrs={
                'placeholder': 'e.g. Chuka Town',
            }),

            'contact_phone': forms.TextInput(attrs={
                'placeholder': 'e.g. 0712345678',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['category'].queryset = Category.objects.filter(
            is_active=True
        )

    def clean_title(self):
        title = self.cleaned_data.get('title', '').strip()

        if len(title) < 3:
            raise ValidationError(
                'Listing title must contain at least 3 characters.'
            )

        return title

    def clean_description(self):
        description = self.cleaned_data.get(
            'description', ''
        ).strip()

        if len(description) < 10:
            raise ValidationError(
                'Description must contain at least 10 characters.'
            )

        return description

    def clean_price(self):
        price = self.cleaned_data.get('price')

        if price is not None and price <= 0:
            raise ValidationError(
                'Price must be greater than zero.'
            )

        return price

    def clean(self):
        cleaned_data = super().clean()

        if cleaned_data.get('listing_type') != Listing.ListingType.PRODUCT:
            cleaned_data['condition'] = (
                Listing.Condition.NOT_APPLICABLE
            )

        return cleaned_data

class ListingImageForm(forms.ModelForm):

    ALLOWED_FORMATS = {'JPEG', 'PNG', 'WEBP'}
    MAX_IMAGE_SIZE = 5 * 1024 * 1024

    class Meta:
        model = ListingImage
        fields = ['image', 'alt_text', 'is_primary']

    def clean_image(self):
        image = self.cleaned_data.get('image')

        if isinstance(image, UploadedFile):

            if image.size > self.MAX_IMAGE_SIZE:
                raise ValidationError(
                    'Image size must not exceed 5MB.'
                )

            try:
                with Image.open(image) as img:
                    image_format = img.format
                    img.verify()

                if image_format not in self.ALLOWED_FORMATS:
                    raise ValidationError(
                        'Only JPEG, PNG and WEBP images are allowed.'
                    )

            except ValidationError:
                raise

            except Exception as exc:
                raise ValidationError(
                    'Upload a valid image file.'
                ) from exc

            finally:
                image.seek(0)

        return image

class EnquiryForm(forms.ModelForm):

    class Meta:
        model = Enquiry
        fields = ['message']

        widgets = {
            'message': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Ask the seller about this listing',
            }),
        }

    def clean_message(self):
        message = self.cleaned_data.get('message', '').strip()

        if len(message) < 10:
            raise ValidationError(
                'Your enquiry message is too short. '
                'Please provide more details.'
            )

        return message

class EnquiryReplyForm(forms.ModelForm):

    reply = forms.CharField(
        max_length=2000,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'Write a reply to the buyer',
        }),
    )

    class Meta:
        model = Enquiry
        fields = ['reply']

    def clean_reply(self):
        reply = self.cleaned_data.get('reply', '').strip()

        if not reply:
            raise ValidationError(
                'Please enter a reply before submitting.'
            )

        return reply

class ListingReportForm(forms.ModelForm):

    class Meta:
        model = ListingReport

        fields = ['reason', 'description']

        widgets = {
            'reason': forms.Select(attrs={
                'class': 'form-select',
            }),

            'description': forms.Textarea(attrs={
                'rows': 4,
                'maxlength': 1000,
                'placeholder': (
                    'Provide additional details about the issue (optional)'
                ),
                'class': 'form-control',
            }),
        }

        labels = {
            'reason': 'Reason for reporting',
            'description': 'Additional details (optional)',
        }

    def clean_description(self):
        return self.cleaned_data.get('description', '').strip()