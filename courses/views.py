
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from openai import api_key

from learany import settings
from .models import Course, Chapter, Episode, Quiz, QuizQuestion, EpisodeTranscript, UserProfile
from .services_optimized import OptimizedCourseGeneratorService as CourseGeneratorService
from .episode_service import EpisodeContentService  # UNCOMMENTED - Now using the service
import json
import stripe
from django.contrib.auth.decorators import login_required
from chargebee import Chargebee

# stripe.api_key = settings.STRIPE_TEST_PUBLIC_KEY
import chargebee

# chargebee.api_key = settings.CHARGEBEE_API_KEY
# chargebee.site = settings.CHARGEBEE_SITE
# site = settings.CHARGEBEE_SITE


# API_KEY = "test_lGdyHSHLVDa8a2mXJdTSAG6GaLm5fw5A"  # Replace with your actual API key
# SITE = "realize-test"
API_KEY = "live_VJ2oIcdonruTcuLUin4qWN3Zu3cuHJ4cdDxo"
SITE = "realize"



# def get_or_create_stripe_customer(email):
#     # First, try to find an existing customer by email
#     customers = stripe.Customer.list(email=email)
#
#     if customers.data:
#         # If a customer is found, return the first match (you can assume it's the one you want)
#         return customers.data[0]


def get_customer_id_by_email(api_key, site, email):
    """Get customer ID by email address"""

    # Initialize Chargebee client
    cb_client = Chargebee(api_key=api_key, site=site)

    try:
        # Search for customer by email
        customers_response = cb_client.Customer.list(
            cb_client.Customer.ListParams(
                email={"is": email}
            )
        )

        # Check if customer found
        if customers_response.list:
            customer = customers_response.list[0].customer
            print(f"Customer found: {customer.id}")
            return customer.id
        else:
            print("No customer found with that email.")
            return None

    except Exception as e:
        print(f"Error searching for customer: {e}")
        return None


def has_active_subscription(api_key, site, email):
    """Get customer ID by email address"""

    # Initialize Chargebee client
    cb_client = Chargebee(api_key=api_key, site=site)

    try:
        # Search for customer by email
        customers_response = cb_client.Customer.list(
            cb_client.Customer.ListParams(
                email={"is": email}
            )
        )

        # Check if customer found
        print(customers_response.list)
        if customers_response.list:
            customer = customers_response.list[0].customer
            print(f"Customer found: {customer.id}")
            return True
        else:
            print("No customer found with that email.")
            return False

    except Exception as e:
        print(f"Error searching for customer: {e}")
        return False


# def has_active_subscription(email):
#     # Get Stripe customer (assuming you store or can retrieve it by email)
#     customers = stripe.Customer.list(email=email).data
#     if not customers:
#         return False  # No Stripe customer found
#
#     customer_id = customers[0].id
#
#     # Get all subscriptions for that customer
#     subscriptions = stripe.Subscription.list(customer=customer_id, status='all', expand=['data.default_payment_method'])
#
#     for sub in subscriptions.auto_paging_iter():
#         if sub.status in ['active', 'trialing']:
#             return True
#
#     return False  # No active or trialing subscription found



# def create_checkout_session(request):
#     if request.user.is_authenticated:
#         user = request.user
#
#         # Optional: get or create Stripe customer
#         customers = stripe.Customer.list(email=user.email).data
#         if customers:
#             customer = customers[0]
#         else:
#             customer = stripe.Customer.create(email=user.email)
#
#         # 🔥 This price ID must be a recurring monthly price from Stripe
#         MONTHLY_PRICE_ID = "price_1Qn0NU09VmIrPj9WCtzncpfC"  # <-- Replace this with your actual price ID
#
#         session = stripe.checkout.Session.create(
#             customer=customer.id,
#             payment_method_types=['card'],
#             line_items=[
#                 {
#                     'price': MONTHLY_PRICE_ID,
#                     'quantity': 1,
#                 },
#             ],
#             mode='subscription',  # <-- THIS is what makes it monthly!
#             success_url=request.build_absolute_uri('/success/'),
#             cancel_url=request.build_absolute_uri('/cancel/'),
#         )
#         return redirect(session.url)
#     else:
#         return JsonResponse({'error': 'User not authenticated'}, status=403)


def create_hosted_page_checkout(api_key, site):
    """Create a hosted page checkout and return the response"""

    # Initialize Chargebee client
    cb_client = Chargebee(api_key=api_key, site=site)

    # Create checkout for new subscription with items
    # Replace these item_price_ids with actual ones from your Chargebee catalog
    response = cb_client.HostedPage.checkout_new_for_items(
        cb_client.HostedPage.CheckoutNewForItemsParams(
            subscription_items=[
                cb_client.HostedPage.CheckoutNewForItemsSubscriptionItemParams(
                    item_price_id="premium-USD-Monthly",  # Replace with real item price ID
                    quantity=1
                )
                # Add more items as needed
            ]
        )
    )

    return response


def get_hosted_page_url(api_key, site):
    """Get the hosted page URL from the response"""
    response = create_hosted_page_checkout(api_key, site)
    hosted_page = response.hosted_page
    return hosted_page.url


def create_checkout_session(request):
    if request.user.is_authenticated:


        url = get_hosted_page_url(API_KEY, SITE)



        return redirect(url)
    else:
        return JsonResponse({'error': 'User not authenticated'}, status=403)

def success(request):
    return render(request, 'success.html')  # Show confirmation of success


def cancel(request):
    return render(request, 'cancel.html')  # Show cancellation message

def create_portal_session(api_key, site, customer_id):
    """Create a customer portal session and return the response"""

    # Initialize Chargebee client
    cb_client = Chargebee(api_key=api_key, site=site)

    # Create portal session for existing customer - use dictionary instead of Params object
    response = cb_client.PortalSession.create({
        'customer': {
            'id': customer_id
        }
    })

    return response


def get_portal_session_url(api_key, site, customer_id):
    """Get the portal session URL from the response"""
    response = create_portal_session(api_key, site, customer_id)
    portal_session = response.portal_session
    return portal_session.access_url


@login_required
def create_customer_portal_session(request):
    user = request.user

    url = get_portal_session_url(API_KEY, SITE, get_customer_id_by_email(API_KEY, SITE, user.email))

    return redirect(url)


# @login_required
# def create_customer_portal_session(request):
#     user = request.user
#
#     # Find the user's Stripe customer
#     customers = stripe.Customer.list(email=user.email).data
#     if not customers:
#         return JsonResponse({'error': 'Customer not found'}, status=404)
#
#     customer_id = customers[0].id
#
#     # Create the Stripe portal session
#     session = stripe.billing_portal.Session.create(
#         customer=customer_id,
#         return_url=request.build_absolute_uri('/'),  # redirect after managing subscription
#     )
#
#     return redirect(session.url)




@login_required
def course_generator_form(request):
    """Landing page with form to input course parameters"""
    user = request.user
    # Get all courses for this user for the sidebar
    user_courses = Course.objects.filter(user=user).order_by('-created_at')

    # Check subscription status using your existing function
    user_has_subscription = has_active_subscription(API_KEY, SITE, user.email)

    context = {
        "name": user.get_full_name() or user.first_name,
        "email": user.email,
        "username": user.username,
        "user_courses": user_courses,
        "has_active_subscription": user_has_subscription,  # This was missing
    }
    return render(request, 'generator_form.html', context)


# Add these views to your views.py file

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import json


def terms_of_use(request):
    """Display Terms of Use page"""
    return render(request, 'terms_of_use.html')


def privacy_policy(request):
    """Display Privacy Policy page"""
    return render(request, 'privacy_policy.html')


@login_required
def accept_terms(request):
    """Handle terms acceptance for first-time users"""
    # Check if user has already accepted terms
    if hasattr(request.user, 'profile') and request.user.profile.has_accepted_terms:
        return redirect('course_generator_form')

    if request.method == 'POST':
        # Check if both terms and privacy policy are accepted
        terms_accepted = request.POST.get('accept_terms') == 'on'
        privacy_accepted = request.POST.get('accept_privacy') == 'on'

        if terms_accepted and privacy_accepted:
            # Update user profile
            profile, created = UserProfile.objects.get_or_create(user=request.user)
            profile.has_accepted_terms = True
            profile.terms_accepted_at = timezone.now()
            profile.save()

            messages.success(request, 'Thank you for accepting our Terms of Use and Privacy Policy!')
            return redirect('course_generator_form')
        else:
            messages.error(request, 'You must accept both Terms of Use and Privacy Policy to continue.')

    return render(request, 'accept_terms.html')


def check_terms_acceptance_required(user):
    """Check if user needs to accept terms"""
    if not user.is_authenticated:
        return False

    if not hasattr(user, 'profile'):
        return True

    return not user.profile.has_accepted_terms


# Middleware to check terms acceptance
class TermsAcceptanceMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        # Paths that don't require terms acceptance
        self.exempt_paths = [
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

            if check_terms_acceptance_required(request.user):
                return redirect('accept_terms')

        response = self.get_response(request)
        return response



def landing_page(request):
    return render(request, 'landing.html')

@login_required
def generate_course(request):
    """Generate course structure using ChatGPT and YouTube API"""
    if request.method == 'POST':
        subject = request.POST.get('subject')
        length = request.POST.get('length')
        level = request.POST.get('level')

        try:
            # Create course instance associated with the current user
            course = Course.objects.create(
                user=request.user,  # Associate with current user
                title=f"{subject} Course - {level} Level",
                subject=subject,
                level=level,
                length=length
            )

            # Generate course structure
            service = CourseGeneratorService()
            service.generate_course_structure(course, subject, length, level)

            messages.success(request, 'Course generated successfully!')
            return redirect('course_detail', course_id=course.id)

        except Exception as e:
            messages.error(request, f'Error generating course: {str(e)}')
            return redirect('course_generator_form')

    return redirect('course_generator_form')


@login_required
def course_detail(request, course_id):
    # Make sure user can only see their own courses
    course = get_object_or_404(Course, id=course_id, user=request.user)
    chapters = course.chapters.all()
    total_episodes = sum(chapter.episodes.count() for chapter in chapters)

    context = {
        'course': course,
        'chapters': chapters,
        'total_episodes': total_episodes,
    }
    return render(request, 'course_detail.html', context)



@login_required
def episode_detail(request, episode_id):
    episode = get_object_or_404(Episode, id=episode_id)
    # Make sure user can only see episodes from their own courses
    if episode.chapter.course.user != request.user:
        return redirect('course_generator_form')

    chapter = episode.chapter
    course = chapter.course

    # Check subscription status - ADD THIS LINE
    user_has_subscription = has_active_subscription(API_KEY, SITE, request.user.email)

    # Get all episodes in the course for navigation
    all_episodes = []
    for ch in course.chapters.all():
        for ep in ch.episodes.all():
            all_episodes.append(ep)

    current_index = all_episodes.index(episode)
    next_episode = all_episodes[current_index + 1] if current_index + 1 < len(all_episodes) else None
    prev_episode = all_episodes[current_index - 1] if current_index > 0 else None

    # Calculate progress percentage
    progress_percentage = ((current_index + 1) / len(all_episodes)) * 100 if all_episodes else 0

    # Get episode content (transcript, quiz, notes) - NOW ENABLED
    content_service = EpisodeContentService()

    # Check if transcript exists
    has_transcript = hasattr(episode, 'transcript') and episode.transcript.summary if hasattr(episode,
                                                                                              'transcript') else False

    # Check if quiz exists
    has_quiz = hasattr(episode, 'quiz') and episode.quiz.questions.exists() if hasattr(episode, 'quiz') else False

    context = {
        'episode': episode,
        'chapter': chapter,
        'course': course,
        'next_episode': next_episode,
        'prev_episode': prev_episode,
        'all_episodes': all_episodes,
        'current_index': current_index + 1,
        'total_episodes': len(all_episodes),
        'progress_percentage': progress_percentage,
        'has_transcript': has_transcript,
        'has_quiz': has_quiz,
        'has_active_subscription': user_has_subscription,  # ADD THIS LINE
    }
    return render(request, 'episode_detail.html', context)


@login_required
def delete_course(request, course_id):
    """Delete a course (only if it belongs to the current user)"""
    course = get_object_or_404(Course, id=course_id, user=request.user)
    course_title = course.title
    course.delete()
    messages.success(request, f'Course "{course_title}" has been deleted successfully!')
    return redirect('course_generator_form')


# FEATURE 1: EPISODE SUMMARY - NOW FULLY ENABLED
@login_required
@csrf_exempt
def generate_episode_summary(request, episode_id):
    """AJAX endpoint to generate episode summary"""
    if request.method == 'POST':
        episode = get_object_or_404(Episode, id=episode_id)
        # Check if user owns this episode
        if episode.chapter.course.user != request.user:
            return JsonResponse({'success': False, 'error': 'Unauthorized'})

        content_service = EpisodeContentService()  # NOW USING THE SERVICE

        try:
            summary = content_service.generate_transcript_summary(episode)  # NOW WORKING
            if summary:
                return JsonResponse({
                    'success': True,
                    'summary': summary
                })
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Could not generate summary. Video may not have transcript available.'
                })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })

    return JsonResponse({'success': False, 'error': 'Invalid request method'})


# FEATURE 2: EPISODE QUIZ - NOW FULLY ENABLED
@login_required
@csrf_exempt
def generate_episode_quiz(request, episode_id):
    """AJAX endpoint to generate episode quiz"""
    if request.method == 'POST':
        episode = get_object_or_404(Episode, id=episode_id)
        # Check if user owns this episode
        if episode.chapter.course.user != request.user:
            return JsonResponse({'success': False, 'error': 'Unauthorized'})

        content_service = EpisodeContentService()  # NOW USING THE SERVICE

        try:
            quiz = content_service.generate_quiz(episode)  # NOW WORKING
            if quiz:
                questions_data = []
                for question in quiz.questions.all():
                    questions_data.append({
                        'id': question.id,
                        'question': question.question_text,
                        'answers': question.get_all_answers_shuffled()
                    })

                return JsonResponse({
                    'success': True,
                    'quiz': {
                        'id': quiz.id,
                        'questions': questions_data
                    }
                })
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Could not generate quiz. Video may not have transcript available.'
                })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })

    return JsonResponse({'success': False, 'error': 'Invalid request method'})


# FEATURE 3: EPISODE NOTES - NOW FULLY ENABLED
@login_required
@csrf_exempt
def generate_episode_notes(request, episode_id):
    """AJAX endpoint to generate episode notes"""
    if request.method == 'POST':
        episode = get_object_or_404(Episode, id=episode_id)
        # Check if user owns this episode
        if episode.chapter.course.user != request.user:
            return JsonResponse({'success': False, 'error': 'Unauthorized'})

        content_service = EpisodeContentService()  # NOW USING THE SERVICE

        try:
            notes = content_service.get_episode_notes(episode)  # NOW WORKING
            if notes:
                return JsonResponse({
                    'success': True,
                    'notes': notes
                })
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Could not generate notes. Video may not have transcript available.'
                })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })

    return JsonResponse({'success': False, 'error': 'Invalid request method'})


@login_required
def get_episode_summary(request, episode_id):
    """Get existing episode summary"""
    episode = get_object_or_404(Episode, id=episode_id)
    # Check if user owns this episode
    if episode.chapter.course.user != request.user:
        return JsonResponse({'success': False, 'error': 'Unauthorized'})

    if hasattr(episode, 'transcript') and episode.transcript.summary:
        return JsonResponse({
            'success': True,
            'summary': episode.transcript.summary
        })
    else:
        return JsonResponse({
            'success': False,
            'error': 'No summary available'
        })


@login_required
def get_episode_quiz(request, episode_id):
    """Get existing episode quiz"""
    episode = get_object_or_404(Episode, id=episode_id)
    # Check if user owns this episode
    if episode.chapter.course.user != request.user:
        return JsonResponse({'success': False, 'error': 'Unauthorized'})

    if hasattr(episode, 'quiz') and episode.quiz.questions.exists():
        questions_data = []
        for question in episode.quiz.questions.all():
            questions_data.append({
                'id': question.id,
                'question': question.question_text,
                'answers': question.get_all_answers_shuffled()
            })

        return JsonResponse({
            'success': True,
            'quiz': {
                'id': episode.quiz.id,
                'questions': questions_data
            }
        })
    else:
        return JsonResponse({
            'success': False,
            'error': 'No quiz available'
        })













