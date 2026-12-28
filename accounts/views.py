import secrets
from datetime import timedelta
from .forms import SupportRequestForm
from django.utils import timezone
from django.contrib.auth.hashers import make_password, check_password
from django.core.mail import send_mail
from django.conf import settings

from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .models import UserProfile, PendingSignup, SupportRequest


# ==========================================
# GENERATE AND SEND EMAIL OTP
# ==========================================

def generate_and_send_otp(pending_signup):

    # Generate secure 6-digit OTP
    otp = f"{secrets.randbelow(1000000):06d}"

    # Hash OTP before storing
    pending_signup.otp_hash = make_password(otp)

    # OTP expires after 5 minutes
    pending_signup.expires_at = timezone.now() + timedelta(minutes=5)

    # Reset OTP attempts
    pending_signup.attempts = 0

    # Update last sent time
    pending_signup.last_sent_at = timezone.now()

    pending_signup.save()

    # Send OTP email
    send_mail(
        subject="FINORA - Email Verification OTP",
        message=(
            f"Hello {pending_signup.full_name},\n\n"
            f"Your FINORA verification OTP is: {otp}\n\n"
            "This OTP is valid for 5 minutes.\n"
            "Do not share this OTP with anyone.\n\n"
            "FINORA Team\n"
            "Your Money. Your Goals. Your Future."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[pending_signup.email],
        fail_silently=False,
    )


# ==========================================
# OTP PAGE CONTEXT
# ==========================================

def get_otp_page_context(email, pending):

    elapsed = (
        timezone.now() - pending.last_sent_at
    ).total_seconds()

    resend_wait_seconds = max(0, 30 - int(elapsed))

    return {
        'email': email,
        'expires_at': pending.expires_at.isoformat(),
        'resend_wait_seconds': resend_wait_seconds,
    }


# ==========================================
# HOME / SPLASH PAGE
# ==========================================

def home(request):
    return render(request, 'accounts/index.html')


# ==========================================
# WELCOME PAGE
# ==========================================

def welcome(request):

    if request.user.is_authenticated:
        return redirect('mainpage')

    return render(request, 'accounts/welcome.html')

# ==========================================
# LOGIN PAGE
# ==========================================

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


# ==========================================
# MAIN PAGE
# ==========================================

@login_required(login_url='login')
def mainpage(request):

    if request.session.get('mobile_verification_pending'):
        return redirect('verify-mobile-otp')

    return render(request, 'accounts/homepage.html')

# REGULAR FINORA HOMEPAGE
@login_required(login_url='login')
def homepage(request):
    return render(request, 'accounts/homepage.html')
# ==========================================
# LOGOUT
# ==========================================

@require_POST
def logout_view(request):

    auth_logout(request)

    return redirect('welcome')


# ==========================================
# SIGNUP PAGE
# ==========================================

def signup_page(request):

    if request.user.is_authenticated:
        return redirect('mainpage')

    if request.method == 'POST':

        fullname = request.POST.get('fullname', '').strip()
        email = request.POST.get('email', '').strip().lower()
        mobile = request.POST.get('mobile', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirmPassword', '')

        errors = []

        # 1. TERMS VALIDATION

        if request.POST.get('terms') != 'accepted':
            errors.append(
                "You must accept the Terms and Conditions and Privacy Policy."
            )

        # 2. FULL NAME VALIDATION

        if len(fullname) < 2 or len(fullname) > 150:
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

        # 5. MOBILE VALIDATION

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

        # 9. CHECK EXISTING PENDING REGISTRATION

        pending = PendingSignup.objects.filter(email=email).first()

        mobile_query = PendingSignup.objects.filter(mobile=mobile)

        if pending:
            mobile_query = mobile_query.exclude(pk=pending.pk)

        if mobile_query.exists():

            errors.append(
                "This mobile number is already used in another pending registration."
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

        # 10. STORE PENDING REGISTRATION AND SEND OTP

        try:

            if pending:

                pending.full_name = fullname
                pending.mobile = mobile
                pending.password_hash = make_password(password)

            else:

                pending = PendingSignup(
                    full_name=fullname,
                    email=email,
                    mobile=mobile,
                    password_hash=make_password(password),
                    otp_hash='',
                    expires_at=timezone.now()
                )

            generate_and_send_otp(pending)

        except Exception:

            messages.error(
                request,
                "Unable to send verification email. Please try again."
            )

            return render(
                request,
                'accounts/signup.html',
                {
                    'fullname': fullname,
                    'email': email,
                    'mobile': mobile
                }
            )

        # SAVE EMAIL IN SESSION

        request.session['pending_signup_email'] = email

        # REDIRECT TO OTP PAGE

        return redirect('verify_email_otp')

    return render(request, 'accounts/signup.html')


# ==========================================
# FORGOT PASSWORD PAGE
# ==========================================

def forgot_password(request):
    return render(request, 'accounts/forgot-password.html')


# ==========================================
# VERIFY EMAIL OTP
# ==========================================

def verify_email_otp(request):

    if request.user.is_authenticated:
        return redirect('mainpage')

    email = request.session.get('pending_signup_email')

    if not email:

        messages.error(request, "Please register first.")

        return redirect('signup')

    pending = PendingSignup.objects.filter(email=email).first()

    if not pending:

        request.session.pop('pending_signup_email', None)

        messages.error(
            request,
            "Registration session expired. Please register again."
        )

        return redirect('signup')

    # OTP VERIFICATION POST REQUEST

    if request.method == 'POST':

        otp = request.POST.get('otp', '').strip()

        # CHECK MAXIMUM ATTEMPTS

        if pending.attempts >= 5:

            pending.delete()

            request.session.pop('pending_signup_email', None)

            messages.error(
                request,
                "Too many incorrect attempts. Please register again."
            )

            return redirect('signup')

        # CHECK OTP EXPIRY

        if timezone.now() > pending.expires_at:

            messages.error(
                request,
                "Your OTP has expired. Please request a new OTP."
            )

            return render(
                request,
                'accounts/verify_email_otp.html',
                get_otp_page_context(email, pending)
            )

        # VERIFY OTP

        if not check_password(otp, pending.otp_hash):

            pending.attempts += 1

            pending.save(update_fields=['attempts'])

            if pending.attempts >= 5:

                pending.delete()

                request.session.pop('pending_signup_email', None)

                messages.error(
                    request,
                    "Too many incorrect attempts. Please register again."
                )

                return redirect('signup')

            messages.error(
                request,
                "Incorrect OTP. Please try again."
            )

            return render(
                request,
                'accounts/verify_email_otp.html',
                get_otp_page_context(email, pending)
            )

        # OTP IS CORRECT: CREATE ACCOUNT

        try:

            with transaction.atomic():

                pending = PendingSignup.objects.select_for_update().get(
                    pk=pending.pk
                )

                if User.objects.filter(email__iexact=email).exists():
                    raise IntegrityError("Email already registered.")

                if UserProfile.objects.filter(mobile=pending.mobile).exists():
                    raise IntegrityError("Mobile number already registered.")

                name_parts = pending.full_name.split()

                user = User(
                    username=email,
                    email=email,
                    first_name=name_parts[0],
                    last_name=" ".join(name_parts[1:]),
                    password=pending.password_hash
                )

                user.save()

                UserProfile.objects.create(
                    user=user,
                    mobile=pending.mobile
                )

                pending.delete()

        except (IntegrityError, PendingSignup.DoesNotExist):

            messages.error(
                request,
                "Registration could not be completed. Please try again."
            )

            return redirect('signup')

        # CLEAR SESSION

        request.session.pop('pending_signup_email', None)

        messages.success(
            request,
            "Your email has been verified and your FINORA account has been created. Please sign in."
        )

        return redirect('login')

    # DISPLAY OTP PAGE

    return render(
        request,
        'accounts/verify_email_otp.html',
        get_otp_page_context(email, pending)
    )


# ==========================================
# RESEND EMAIL OTP
# ==========================================

@require_POST
def resend_email_otp(request):


    email = request.session.get('pending_signup_email')

    if not email:

        messages.error(request, "Please register first.")

        return redirect('signup')

    pending = PendingSignup.objects.filter(email=email).first()

    if not pending:

        request.session.pop('pending_signup_email', None)

        messages.error(request, "Registration session expired.")

        return redirect('signup')

    # MAXIMUM 3 RESEND REQUESTS

    if pending.resend_count >= 3:

        pending.delete()

        request.session.pop('pending_signup_email', None)

        messages.error(
            request,
            "Maximum resend limit reached. Please register again."
        )

        return redirect('signup')

    # 30-SECOND COOLDOWN

    elapsed = (
        timezone.now() - pending.last_sent_at
    ).total_seconds()

    remaining_seconds = max(0, 30 - int(elapsed))

    if remaining_seconds > 0:

        messages.error(
            request,
            f"Please wait {remaining_seconds} seconds before requesting another OTP."
        )

        return redirect('verify_email_otp')

    # SEND NEW OTP

    try:

        generate_and_send_otp(pending)

        pending.resend_count += 1

        pending.save(update_fields=['resend_count'])

        messages.success(
            request,
            "A new verification OTP has been sent to your email."
        )

    except Exception:

        messages.error(
            request,
            "Unable to send a new OTP. Please try again later."
        )

    return redirect('verify_email_otp')


# ==========================================
# TERMS AND CONDITIONS PAGE
# ==========================================

def terms(request):
    return render(request, 'accounts/terms.html')


# ==========================================
# PRIVACY POLICY PAGE
# ==========================================

def privacy(request):
    return render(request, 'accounts/privacy.html')
def verify_mobile_otp(request):
    from .sms_service import verify_mobile_otp as check_mobile_otp

    if not request.user.is_authenticated:
        return redirect('login')

    if not request.session.get('mobile_verification_pending'):
        return redirect('mainpage')

    session_id = request.session.get('mobile_otp_session_id')

    if not session_id:
        return render(request, 'accounts/verify-mobile-otp.html', {
            'error': 'OTP session expired. Please restart registration.'
        })

    if request.method == 'POST':
        otp = request.POST.get('otp', '').strip()

        if not otp.isdigit() or len(otp) != 6:
            return render(request, 'accounts/verify-mobile-otp.html', {
                'error': 'Enter a valid 6-digit OTP.'
            })

        if check_mobile_otp(session_id, otp):
            profile = request.user.profile
            profile.mobile_verified = True
            profile.save(update_fields=['mobile_verified'])

            request.session.pop('mobile_verification_pending', None)
            request.session.pop('mobile_otp_session_id', None)

            return redirect('mainpage')

        return render(request, 'accounts/verify-mobile-otp.html', {
            'error': 'Incorrect OTP. Please try again.'
        })

    return render(request, 'accounts/verify-mobile-otp.html')
@require_POST
def resend_mobile_otp(request):
    from .sms_service import send_mobile_otp

    if not request.user.is_authenticated:
        return redirect('login')

    if not request.session.get('mobile_verification_pending'):
        return redirect('mainpage')

    try:
        mobile = request.user.profile.mobile
    except UserProfile.DoesNotExist:
        return redirect('login')

    result = send_mobile_otp(mobile)

    if result['success']:
        request.session['mobile_otp_session_id'] = result['session_id']
        return render(request, 'accounts/verify-mobile-otp.html', {
            'success': 'A new OTP has been sent to your mobile number.'
        })

    return render(request, 'accounts/verify-mobile-otp.html', {
        'error': 'Unable to send OTP. Please try again.'
    })
# ==========================================
# CONTACT SUPPORT
# ==========================================

@login_required(login_url='login')
def contact_support(request):

    if request.method == 'POST':
        form = SupportRequestForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():
            support_request = form.save(commit=False)
            support_request.user = request.user
            support_request.save()

            messages.success(
                request,
                'Your support request has been submitted successfully.'
            )

            return redirect('contact_support')

    else:
        form = SupportRequestForm()

    my_requests = SupportRequest.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(
        request,
        'accounts/contact_support.html',
        {
            'form': form,
            'my_requests': my_requests,
        }
    )