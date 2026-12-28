from django.urls import reverse
from allauth.account.adapter import DefaultAccountAdapter


class FinoraAccountAdapter(DefaultAccountAdapter):

    def get_signup_redirect_url(self, request):
        if request.session.get('mobile_verification_pending'):
            return reverse('verify-mobile-otp')

        return reverse('mainpage')