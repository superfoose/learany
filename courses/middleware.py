# courses/middleware.py - Create this new file
from django.shortcuts import redirect
from django.urls import reverse
from .models import UserProfile


class TermsAcceptanceMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        # Paths that don't require terms acceptance
        # self.exempt_paths = [
        #     '/accounts/',
        #     '/landing/',
        #     '/terms-of-use/',
        #     '/privacy-policy/',
        #     '/accept-terms/',
        #     '/admin/',
        #     '/static/',
        #     '/media/',
        #     '/favicon.ico',
        # ]
        self.exempt_paths = [
            '/',
            '/accounts/',
            '/landing/',
            '/terms-of-use/',
            '/privacy-policy/',
            '/accept-terms/',
            '/admin/',
            '/static/',
            '/media/',
        ]

    def __call__(self, request):
        # Check if user needs to accept terms
        if (request.user.is_authenticated and
                not any(request.path.startswith(path) for path in self.exempt_paths)):

            # Check if user has a profile and has accepted terms
            try:
                profile = request.user.profile
                if not profile.has_accepted_terms:
                    return redirect('accept_terms')
            except UserProfile.DoesNotExist:
                # Create profile if it doesn't exist and redirect to terms
                UserProfile.objects.create(user=request.user)
                return redirect('accept_terms')

        response = self.get_response(request)
        return response