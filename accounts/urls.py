from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('welcome/', views.welcome, name='welcome'),

    path('login/', views.login_page, name='login'),

    path('signup/', views.signup_page, name='signup'),
    path(
    'verify-email-otp/',
    views.verify_email_otp,
    name='verify_email_otp'
),
    path(
    'verify_mobile_otp/',
    views.verify_mobile_otp,
    name='verify_mobile_otp'
),
path(
    'resend-mobile-otp/',
    views.resend_mobile_otp,
    name='resend-mobile-otp'
),
    path(
    'resend-email-otp/',
    views.resend_email_otp,
    name='resend_email_otp'
),
    # FORGOT PASSWORD
    path(
        'forgot-password/',
        auth_views.PasswordResetView.as_view(
            template_name='accounts/forgot-password.html',
            email_template_name='accounts/password_reset_email.html',
            subject_template_name='accounts/password_reset_subject.txt',
            success_url=reverse_lazy('password_reset_done')
        ),
        name='forgot_password'
    ),

    # EMAIL SENT CONFIRMATION
    path(
        'forgot-password/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='accounts/password_reset_done.html'
        ),
        name='password_reset_done'
    ),

    # SET NEW PASSWORD
    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='accounts/password_reset_confirm.html',
            success_url=reverse_lazy('password_reset_complete')
        ),
        name='password_reset_confirm'
    ),

    # PASSWORD RESET COMPLETE
    path(
        'reset/done/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='accounts/password_reset_complete.html'
        ),
        name='password_reset_complete'
    ),

    path('terms/', views.terms, name='terms'),

    path('privacy/', views.privacy, name='privacy'),

    path('mainpage/', views.mainpage, name='mainpage'),
    path('homepage/', views.homepage, name='homepage'),
    path('contact-support/', views.contact_support, name='contact_support'),
    path('logout/', views.logout_view, name='logout'),
]