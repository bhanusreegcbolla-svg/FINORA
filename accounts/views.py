from django.contrib.auth import logout as auth_logout
from django.views.decorators.http import require_POST
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError

from .models import UserProfile


# HOME / SPLASH PAGE
def home(request):
    return render(request, 'accounts/index.html')


# WELCOME PAGE
def welcome(request):
    return render(request, 'accounts/welcome.html')


# LOGIN PAGE
def login_page(request):

    if request.user.is_authenticated:
        return redirect('mainpage')

    if request.method == 'POST':

        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        user = authenticate(
            request,
            username=email,
            password=password
        )

        if user is not None:
            auth_login(request, user)
            return redirect('mainpage')

        messages.error(request, 'Invalid email or password.')

    return render(request, 'accounts/login.html')


# MAIN PAGE (LOGIN REQUIRED)
@login_required(login_url='login')
def mainpage(request):
    return render(request, 'accounts/mainpage.html')

# LOGOUT
@require_POST
def logout_view(request):
    auth_logout(request)
    return redirect('welcome')
# SIGNUP PAGE
def signup_page(request):

    if request.user.is_authenticated:
        return redirect('mainpage')

    if request.method == 'POST':

        # GET FORM DATA
        fullname = request.POST.get('fullname', '').strip()
        email = request.POST.get('email', '').strip().lower()
        mobile = request.POST.get('mobile', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirmPassword', '')

        errors = []

        # 1. TERMS AND CONDITIONS VALIDATION
        if request.POST.get('terms') != 'accepted':
            errors.append(
                "You must accept the Terms and Conditions and Privacy Policy."
            )

        # 2. FULL NAME VALIDATION
        if len(fullname) < 2:
            errors.append("Enter a valid full name.")

        # 3. EMAIL VALIDATION
        try:
            validate_email(email)

            if len(email) > 150:
                errors.append(
                    "Email address must not exceed 150 characters."
                )

        except ValidationError:
            errors.append("Enter a valid email address.")

        # 4. DUPLICATE EMAIL VALIDATION
        if email and User.objects.filter(email__iexact=email).exists():
            errors.append(
                "An account with this email already exists."
            )

        # 5. MOBILE NUMBER VALIDATION
        if (
            len(mobile) != 10
            or not mobile.isdigit()
            or mobile[0] not in "6789"
        ):
            errors.append(
                "Enter a valid 10-digit mobile number."
            )

        # 6. DUPLICATE MOBILE VALIDATION
        if mobile and UserProfile.objects.filter(mobile=mobile).exists():
            errors.append(
                "This mobile number is already registered."
            )

        # 7. PASSWORD VALIDATION
        if (
            len(password) < 8
            or not any(c.isupper() for c in password)
            or not any(c.isdigit() for c in password)
            or not any(not c.isalnum() for c in password)
        ):
            errors.append(
                "Password must contain at least 8 characters, "
                "one uppercase letter, one number and one special character."
            )

        # 8. CONFIRM PASSWORD VALIDATION
        if password != confirm_password:
            errors.append("Passwords do not match.")

        # RETURN FORM WITH ERRORS
        if errors:
            return render(
                request,
                'accounts/signup.html',
                {
                    'errors': errors,
                    'fullname': fullname,
                    'email': email,
                    'mobile': mobile
                }
            )

        # SPLIT FULL NAME
        name_parts = fullname.split()

        first_name = name_parts[0]
        last_name = " ".join(name_parts[1:])

        # 9. CREATE USER AND PROFILE SAFELY
        try:

            with transaction.atomic():

                user = User.objects.create_user(
                    username=email,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name
                )

                UserProfile.objects.create(
                    user=user,
                    mobile=mobile
                )

        except IntegrityError:

            if User.objects.filter(email__iexact=email).exists():
                errors.append(
                    "An account with this email already exists."
                )

            elif UserProfile.objects.filter(mobile=mobile).exists():
                errors.append(
                    "This mobile number is already registered."
                )

            else:
                errors.append(
                    "Registration could not be completed. Please try again."
                )

            return render(
                request,
                'accounts/signup.html',
                {
                    'errors': errors,
                    'fullname': fullname,
                    'email': email,
                    'mobile': mobile
                }
            )

        # SUCCESS MESSAGE
        messages.success(
            request,
            "Your FINORA account has been created successfully. Please sign in."
        )

        return redirect('login')

    return render(request, 'accounts/signup.html')


# FORGOT PASSWORD PAGE
def forgot_password(request):
    return render(request, 'accounts/forgot-password.html')


# TERMS AND CONDITIONS PAGE
def terms(request):
    return render(request, 'accounts/terms.html')


# PRIVACY POLICY PAGE
def privacy(request):
    return render(request, 'accounts/privacy.html')