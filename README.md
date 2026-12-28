# Chuka Marketplace

A web-based marketplace built with Python and Django,
designed to connect buyers, sellers and service providers
in Chuka, Kenya.

## Features

- User registration and authentication
- Product and service listings
- Search and filtering
- Saved listings for buyers
- Buyer enquiries and seller replies
- Seller dashboards
- Buyer and seller communication
- Marketplace administration

## Technology Stack

- Python
- Django
- HTML5
- CSS3
- JavaScript
- SQLite
- PostgreSQL

## Run locally (Windows PowerShell)

Open PowerShell in the project folder:

```powershell
cd C:\Users\user\chuka-marketplace
```

Create a virtual environment once (skip this if `venv` already exists), then
activate it and install the project dependencies:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, allow scripts for this terminal only and
activate again:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\venv\Scripts\Activate.ps1
```

Check the project, apply database migrations, and run the test suite:

```powershell
python manage.py check
python manage.py migrate
python manage.py test
```

Create an administrator account once if you need to manage categories through
the admin site:

```powershell
python manage.py createsuperuser
```

In the admin site, create at least one active category before publishing
listings. Sellers can then use **Create Listing** from the site navigation.

Start the development server:

```powershell
python manage.py runserver
```

Open <http://127.0.0.1:8000/> in your browser. The admin site is at
<http://127.0.0.1:8000/admin/>. Press `Ctrl+C` in PowerShell to stop the server.

## Project Status

Under active development.

## Developer

Caint Creation

GitHub: https://github.com/caintcreation

## Implemented Features

### User Management
- Custom user authentication
- Buyer and seller accounts
- User profile management

### Marketplace Listings
- Product, service and accommodation listings
- Category management
- Multiple listing photographs
- Listing creation and editing
- Listing deletion
- Listing status management
- Individual listing pages
- Listing view tracking
- Seller ownership permissions
- Saved listings and enquiries between buyers and sellers