from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db import IntegrityError, transaction
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import (
    RegistrationForm,
    ProfileUpdateForm,
    UserProfileForm
)

from .models import User, UserProfile


def register_view(request):

    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':

        form = RegistrationForm(request.POST)

        if form.is_valid():
            try:
                with transaction.atomic():
                    user = form.save()
                    UserProfile.objects.create(user=user)
            except IntegrityError:
                email = form.cleaned_data['email']
                if User.objects.filter(email__iexact=email).exists():
                    form.add_error(
                        'email',
                        'An account with this email already exists. Please log in.'
                    )
                else:
                    raise
            else:
                login(request, user)

                messages.success(
                    request,
                    'Your account has been created successfully.'
                )

                return redirect('home')

    else:
        form = RegistrationForm()

    return render(request, 'accounts/register.html', {
        'form': form
    })


def login_view(request):

    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':

        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():

            user = form.get_user()
            login(request, user)

            next_url = (
                request.POST.get('next')
                or request.GET.get('next', '')
            ).strip()
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)

            return redirect('home')

    else:
        form = AuthenticationForm(request)

    form.fields['username'].label = 'Email address'
    form.fields['username'].widget.attrs.update({
        'placeholder': 'Enter your email',
        'type': 'email'
    })

    return render(request, 'accounts/login.html', {
        'form': form
    })


@login_required
def logout_view(request):

    if request.method == 'POST':
        logout(request)
        return redirect('home')

    return redirect('home')


@login_required
def profile_view(request):

    profile, _ = UserProfile.objects.get_or_create(
        user=request.user
    )

    if request.method == 'POST':

        user_form = ProfileUpdateForm(
            request.POST,
            instance=request.user
        )

        profile_form = UserProfileForm(
            request.POST,
            request.FILES,
            instance=profile
        )

        if user_form.is_valid() and profile_form.is_valid():

            user_form.save()
            profile_form.save()

            messages.success(
                request,
                'Your profile has been updated.'
            )

            return redirect('profile')

    else:

        user_form = ProfileUpdateForm(instance=request.user)

        profile_form = UserProfileForm(instance=profile)

    return render(request, 'accounts/profile.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'profile': profile,
    })
