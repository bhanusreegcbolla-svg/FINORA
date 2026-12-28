from django.db import models
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator


# ==========================================
# USER PROFILE
# ==========================================

class UserProfile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    mobile = models.CharField(max_length=10, unique=True)
    mobile_verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username


# ==========================================
# PENDING SIGNUP
# ==========================================

class PendingSignup(models.Model):

    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    mobile = models.CharField(max_length=10, unique=True)

    password_hash = models.CharField(max_length=128)
    otp_hash = models.CharField(max_length=128)

    expires_at = models.DateTimeField()

    attempts = models.PositiveIntegerField(default=0)
    resend_count = models.PositiveIntegerField(default=0)
    last_sent_at = models.DateTimeField(auto_now_add=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email


# ==========================================
# CONTACT SUPPORT
# ==========================================

class SupportRequest(models.Model):

    CATEGORY_CHOICES = [
        ('login', 'Login & Registration'),
        ('money', 'My Money'),
        ('statement', 'Upload Statement'),
        ('budget', 'Budget & Goals'),
        ('calendar', 'Financial Calendar'),
        ('reports', 'Reports & Analytics'),
        ('account', 'Account & Settings'),
        ('other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='support_requests'
    )

    subject = models.CharField(max_length=200)

    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES
    )

    description = models.TextField()

    attachment = models.FileField(
        upload_to='support_attachments/',
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['jpg', 'jpeg', 'png']
            )
        ]
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='open'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.subject} - {self.user.username}"