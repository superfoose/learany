from .views import has_active_subscription


def subscription_context(request):
    if request.user.is_authenticated:
        return {'has_active_subscription': has_active_subscription(request.user.email)}
    return {'has_active_subscription': False}
