
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from openai import api_key

from learany import settings
from .models import Course, Chapter, Episode, Quiz, QuizQuestion, EpisodeTranscript, UserProfile, CourseProgress
from .services_optimized import OptimizedCourseGeneratorService as CourseGeneratorService
from .episode_service import EpisodeContentService  # UNCOMMENTED - Now using the service
import json
import stripe
from django.contrib.auth.decorators import login_required
from chargebee import Chargebee

stripe.api_key = settings.STRIPE_TEST_PUBLIC_KEY
from django.http import HttpResponse

from django.http import HttpResponse

def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /app/",
        "Disallow: /admin/",
        "Disallow: /accounts/",
        "Allow: /",
        "Sitemap: https://learany-production.up.railway.app/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")


def ads_txt(request):
    content = "google.com, pub-6260947986056554, DIRECT, f08c47fec0942fa0"
    return HttpResponse(content, content_type="text/plain")


def home(request):
    if request.user.is_authenticated:
        return redirect('course_generator_form')
    return render(request, 'landing.html')


# def get_or_create_stripe_customer(email):
#     # First, try to find an existing customer by email
#     customers = stripe.Customer.list(email=email)
#
#     if customers.data:
#         # If a customer is found, return the first match (you can assume it's the one you want)
#         return customers.data[0]




def get_or_create_stripe_customer(email):
    # First, try to find an existing customer by email
    customers = stripe.Customer.list(email=email)

    if customers.data:
        # If a customer is found, return the first match (you can assume it's the one you want)
        return customers.data[0]

def has_active_subscription(email):
    # Get Stripe customer (assuming you store or can retrieve it by email)
    customers = stripe.Customer.list(email=email).data
    if not customers:
        return False  # No Stripe customer found

    customer_id = customers[0].id

    # Get all subscriptions for that customer
    subscriptions = stripe.Subscription.list(customer=customer_id, status='all', expand=['data.default_payment_method'])

    for sub in subscriptions.auto_paging_iter():
        if sub.status in ['active', 'trialing']:
            return True

    return False  # No active or trialing subscription found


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
def create_checkout_session(request):
    if request.user.is_authenticated:
        user = request.user

        # Optional: get or create Stripe customer
        customers = stripe.Customer.list(email=user.email).data
        if customers:
            customer = customers[0]
        else:
            customer = stripe.Customer.create(email=user.email)

        # 🔥 This price ID must be a recurring monthly price from Stripe
        # MONTHLY_PRICE_ID = "price_1Qn0NU09VmIrPj9WCtzncpfC"  # <-- Replace this with your actual price ID
        MONTHLY_PRICE_ID = "price_1SfhOhPNb6wrfZNP1zbCe2Py"  # <-- Replace this with your actual price ID

        session = stripe.checkout.Session.create(
            customer=customer.id,
            payment_method_types=['card'],
            line_items=[
                {
                    'price': MONTHLY_PRICE_ID,
                    'quantity': 1,
                },
            ],
            mode='subscription',  # <-- THIS is what makes it monthly!
            success_url=request.build_absolute_uri('/success/'),
            cancel_url=request.build_absolute_uri('/cancel/'),
        )
        return redirect(session.url)
    else:
        return JsonResponse({'error': 'User not authenticated'}, status=403)


def success(request):
    return render(request, 'success.html')  # Show confirmation of success


def cancel(request):
    return render(request, 'cancel.html')  # Show cancellation message


from django.shortcuts import redirect

def post_login_redirect(request):
    if request.user.is_authenticated:
        return redirect('create_checkout_session')  # Redirect to the checkout session creation
    return redirect('login')  # Redirect to login if user is not authenticated


@login_required
def create_customer_portal_session(request):
    user = request.user

    # Find the user's Stripe customer
    customers = stripe.Customer.list(email=user.email).data
    if not customers:
        return JsonResponse({'error': 'Customer not found'}, status=404)

    customer_id = customers[0].id

    # Create the Stripe portal session
    session = stripe.billing_portal.Session.create(
        customer=customer_id,
        return_url=request.build_absolute_uri('/'),  # redirect after managing subscription
    )

    return redirect(session.url)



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




def course_generator_form(request):
    """Landing page with form to input course parameters"""
    user = request.user
    if user.is_authenticated:
        user_courses = Course.objects.filter(user=user).order_by('-created_at')
        user_has_subscription = has_active_subscription(user.email)
        name = user.get_full_name() or user.first_name
        email = user.email
        username = user.username
    else:
        user_courses = []
        user_has_subscription = False
        name = ""
        email = ""
        username = ""

    context = {
        "name": name,
        "email": email,
        "username": username,
        "user_courses": user_courses,
        "has_active_subscription": user_has_subscription,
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
            # Generate AI title with relevance check
            from openai import OpenAI
            try:
                openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
                title_response = openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You generate short, catchy course titles. Respond with ONLY the title, nothing else. Keep it under 60 characters. The title MUST clearly relate to the topic the user asked about."},
                        {"role": "user", "content": f"Generate a catchy course title for a {level} level course about: {subject}"}
                    ]
                )
                ai_title = title_response.choices[0].message.content.strip().strip('"\'')

                # Relevance check - ask AI if the title matches the subject
                check_response = openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You check if a course title is relevant to the requested topic. Reply ONLY with 'YES' or 'NO'."},
                        {"role": "user", "content": f"Is this course title relevant to the topic?\nTopic: {subject}\nTitle: {ai_title}"}
                    ]
                )
                is_relevant = check_response.choices[0].message.content.strip().upper().startswith('YES')

                if not is_relevant:
                    # Regenerate with stricter prompt
                    title_response = openai_client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[
                            {"role": "system", "content": f"Generate a short course title (under 60 characters) that is DIRECTLY about '{subject}'. The title must contain words clearly related to '{subject}'. Respond with ONLY the title."},
                            {"role": "user", "content": f"Course title for {level} level course about: {subject}"}
                        ]
                    )
                    ai_title = title_response.choices[0].message.content.strip().strip('"\'')
            except Exception:
                ai_title = f"{subject} Course - {level} Level"

            # Create course instance associated with the current user
            course = Course.objects.create(
                user=request.user,
                title=ai_title,
                subject=subject,
                level=level,
                length=length,
                original_prompt=subject,
            )

            # Generate course structure
            service = CourseGeneratorService()
            service.generate_course_structure(course, subject, length, level)

            messages.success(request, 'Course generated successfully!')
            return redirect('course_detail', course_id=course.id)

        except (SystemExit, KeyboardInterrupt):
            # Gunicorn worker timeout — course may be partially created
            # Redirect to course detail if we have a course with content
            if course and course.chapters.exists():
                messages.warning(request, 'Course generation was interrupted but partial content is available.')
                return redirect('course_detail', course_id=course.id)
            messages.error(request, 'Course generation timed out. Please try again.')
            return redirect('course_generator_form')
        except Exception as e:
            import traceback
            traceback.print_exc()
            messages.error(request, f'Error generating course: {str(e)}')
            return redirect('course_generator_form')

    return redirect('course_generator_form')


@login_required
def course_detail(request, course_id):
    # Make sure user can only see their own courses
    course = get_object_or_404(Course, id=course_id, user=request.user)
    chapters = course.chapters.all()
    total_episodes = sum(chapter.episodes.count() for chapter in chapters)

    # Get saved progress
    progress = CourseProgress.objects.filter(user=request.user, course=course).first()
    continue_episode = progress.last_episode if progress else None

    # Calculate progress percentage
    if continue_episode and total_episodes > 0:
        all_episodes = []
        for ch in chapters:
            for ep in ch.episodes.all():
                all_episodes.append(ep)
        try:
            idx = all_episodes.index(continue_episode)
            progress_percentage = ((idx + 1) / len(all_episodes)) * 100
        except ValueError:
            progress_percentage = 0
    else:
        progress_percentage = 0

    context = {
        'course': course,
        'chapters': chapters,
        'total_episodes': total_episodes,
        'continue_episode': continue_episode,
        'progress_percentage': progress_percentage,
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

    # Save progress
    CourseProgress.objects.update_or_create(
        user=request.user,
        course=course,
        defaults={'last_episode': episode}
    )

    # Check subscription status
    user_has_subscription = has_active_subscription(request.user.email)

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


def about_page(request):
    return render(request, 'about.html')


def contact_page(request):
    return render(request, 'contact.html')


def blog_index(request):
    return render(request, 'blog_index.html')


BLOG_ARTICLES = {
    'how-to-learn-anything-faster': {
        'title': 'How to Learn Anything Faster: 7 Science-Backed Techniques',
        'subtitle': 'Proven methods from cognitive science to accelerate your learning',
        'meta_description': 'Discover 7 science-backed techniques to learn faster, including spaced repetition, active recall, interleaving, and more.',
        'content': '''
            <h2>Why Some People Learn Faster Than Others</h2>
            <p>Learning speed isn't about intelligence — it's about strategy. Research in cognitive science has identified specific techniques that dramatically improve how quickly and effectively we acquire new knowledge. The difference between a fast learner and a slow one often comes down to <em>how</em> they study, not how smart they are.</p>
            <p>Here are seven techniques backed by decades of research that you can start using today.</p>

            <h2>1. Spaced Repetition</h2>
            <p>Instead of cramming information in one long session, space your study over multiple days. The spacing effect, first documented by Hermann Ebbinghaus in 1885, shows that we remember information significantly better when we review it at increasing intervals.</p>
            <p>For example, if you learn a concept today, review it tomorrow, then again in 3 days, then in 7 days, then in 14 days. Each review session strengthens the memory trace and moves the information from short-term to long-term memory.</p>
            <p><strong>How to apply it:</strong> After completing a lesson, set reminders to review the key concepts at 1, 3, 7, and 14-day intervals. Even a 5-minute review session is effective.</p>

            <h2>2. Active Recall</h2>
            <p>Active recall means testing yourself on material rather than passively re-reading it. Research by Roediger and Butler (2011) demonstrated that students who practiced retrieval retained 80% more information than those who simply reviewed their notes.</p>
            <p>The effort of trying to remember something strengthens neural pathways far more effectively than passive exposure.</p>
            <p><strong>How to apply it:</strong> After watching a video lesson, close it and write down everything you can remember. Then compare your notes with the actual content. The gaps reveal exactly what you need to review.</p>

            <h2>3. The Feynman Technique</h2>
            <p>Named after Nobel Prize-winning physicist Richard Feynman, this technique involves explaining a concept in simple language as if teaching it to someone with no background knowledge. If you can't explain it simply, you don't understand it well enough.</p>
            <p>The act of simplifying forces you to identify gaps in your understanding and organize information into a coherent mental model.</p>
            <p><strong>How to apply it:</strong> After completing a chapter, try explaining the key concepts to a friend, family member, or even an imaginary student. Where you struggle to explain clearly, go back and study more.</p>

            <h2>4. Interleaving</h2>
            <p>Interleaving means mixing different types of problems or topics during a study session rather than focusing on one type at a time. A landmark study by Rohrer and Taylor (2007) found that interleaved practice improved test scores by 43% compared to blocked practice.</p>
            <p>While interleaving feels harder in the moment, it forces your brain to discriminate between different concepts and select the appropriate strategy.</p>
            <p><strong>How to apply it:</strong> Instead of studying one subject for 3 hours, study three subjects for 1 hour each, rotating between them.</p>

            <h2>5. Elaborative Interrogation</h2>
            <p>This technique involves asking "why" and "how" questions about the material you're learning. Research by Pressley et al. (1992) showed that students who asked elaborative questions performed significantly better on comprehension tests.</p>
            <p><strong>How to apply it:</strong> While watching a lesson, pause and ask yourself: Why does this work this way? How does this connect to what I already know?</p>

            <h2>6. Concrete Examples</h2>
            <p>Abstract concepts become much easier to understand and remember when connected to concrete examples. When you encounter a new concept, try to come up with your own examples.</p>
            <p><strong>How to apply it:</strong> For every abstract concept you learn, write down at least two real-world examples. If you're learning about database indexing, think about how a book's index works.</p>

            <h2>7. Focused and Diffuse Thinking</h2>
            <p>Neuroscience research has identified two distinct modes of thinking: focused mode (concentrated attention) and diffuse mode (relaxed, broad thinking). Both are essential for learning.</p>
            <p><strong>How to apply it:</strong> Study intensely for 25-50 minutes, then take a 5-10 minute break. This is the Pomodoro Technique, and it works because it leverages both thinking modes.</p>

            <h2>Putting It All Together</h2>
            <p>Start with one or two techniques that resonate with you and gradually incorporate more. The key insight is that <strong>how you study matters more than how long you study</strong>. Thirty minutes of active, strategic studying often beats three hours of passive reading.</p>
        '''
    },
    'maximize-youtube-learning': {
        'title': 'How to Maximize Learning from YouTube Videos',
        'subtitle': 'Turn passive video watching into active, effective learning',
        'meta_description': 'Learn how to transform passive YouTube watching into active learning with proven strategies for note-taking, comprehension, and retention.',
        'content': '''
            <h2>The YouTube Learning Problem</h2>
            <p>YouTube hosts over 800 million educational videos. Channels like 3Blue1Brown, Khan Academy, and Crash Course offer world-class instruction completely free. Yet most people who watch these videos retain very little.</p>
            <p>The problem isn't the content — it's the approach. Watching a video is passive by default. Here's how to change that.</p>

            <h2>Before You Press Play</h2>
            <h3>Set a Learning Objective</h3>
            <p>Before starting a video, write down what you want to learn from it. This primes your brain to filter for relevant information. "Understand the difference between supervised and unsupervised learning" gives your brain a specific target.</p>

            <h3>Preview the Structure</h3>
            <p>Scan the video's chapter markers or description. This creates a mental framework that helps you organize new information as you encounter it.</p>

            <h2>While Watching</h2>
            <h3>Take Cornell Notes</h3>
            <p>Divide your note page into three sections: a narrow left column for questions, a wide right column for notes, and a bottom section for summary. This format naturally supports active recall — cover the right column and test yourself using the questions.</p>

            <h3>Pause and Process</h3>
            <p>Every 5-10 minutes, pause the video and summarize what you just learned in your own words. This feels slow, but it's dramatically more effective than watching straight through.</p>

            <h3>Adjust Playback Speed Strategically</h3>
            <p>Speed up familiar content (1.5x-2x) and slow down for new concepts (0.75x-1x). Don't use high speed as a shortcut — if you're learning something new, normal speed with pauses beats 2x speed every time.</p>

            <h2>After the Video</h2>
            <h3>Immediate Review</h3>
            <p>Within 10 minutes of finishing, close your notes and write down everything you can remember. This free recall exercise reveals what stuck and what didn't.</p>

            <h3>Teach It</h3>
            <p>Explain the key concepts to someone else or even to yourself out loud. Teaching forces you to organize information logically and identify shaky areas.</p>

            <h3>Apply It</h3>
            <p>For technical subjects, immediately practice what you learned. If you watched a coding tutorial, write the code yourself without looking at the video.</p>

            <h2>Building a YouTube Learning System</h2>
            <h3>Curate, Don't Browse</h3>
            <p>YouTube's recommendation algorithm optimizes for watch time, not learning. Instead of browsing, curate a specific learning playlist or use a tool like Learnany that does AI-powered curation for you.</p>

            <h3>Follow a Structured Path</h3>
            <p>Random video watching produces random knowledge. A structured learning path ensures systematic knowledge building.</p>

            <h2>Common Mistakes to Avoid</h2>
            <ul>
                <li><strong>Tutorial hell:</strong> Watching tutorial after tutorial without practicing. After every 2-3 videos, stop and build something.</li>
                <li><strong>Speed-watching everything:</strong> 2x speed feels productive but often reduces comprehension.</li>
                <li><strong>Skipping fundamentals:</strong> Jumping to advanced content creates compounding knowledge gaps.</li>
                <li><strong>Not taking notes:</strong> Your memory is unreliable. Always write down key concepts.</li>
            </ul>
        '''
    },
    'self-taught-developer-guide': {
        'title': 'The Complete Guide to Becoming a Self-Taught Developer in 2025',
        'subtitle': 'A roadmap from zero to your first developer job',
        'meta_description': 'A comprehensive guide to becoming a self-taught software developer with a roadmap for languages, projects, and job preparation.',
        'content': '''
            <h2>Can You Really Become a Developer Without a Degree?</h2>
            <p>Yes. According to the 2024 Stack Overflow Developer Survey, over 40% of professional developers do not have a computer science degree. Companies increasingly hire based on demonstrated skills rather than credentials.</p>

            <h2>Phase 1: Foundation (Months 1-2)</h2>
            <h3>Choose Your First Language</h3>
            <ul>
                <li><strong>Python</strong> — Clean syntax, versatile (web, data science, AI). Best for data science or backend.</li>
                <li><strong>JavaScript</strong> — Runs everywhere, huge job market, immediate visual feedback. Best for web development.</li>
            </ul>
            <p>Don't agonize over this choice. Programming concepts transfer to any language. Pick one and commit for 3 months.</p>

            <h3>What to Learn First</h3>
            <p>Variables, control flow, functions, data structures, input/output, and error handling. Spend 1-2 hours daily with a 30/70 split of watching and coding.</p>

            <h2>Phase 2: Building Skills (Months 3-5)</h2>
            <h3>Web Development Path</h3>
            <p>HTML/CSS, responsive design, JavaScript DOM, React, backend basics (Node.js or Django), databases, and REST APIs.</p>

            <h3>Data Science Path</h3>
            <p>NumPy, Pandas, data visualization, statistics, machine learning with scikit-learn, and SQL.</p>

            <h2>Phase 3: Projects (Months 5-8)</h2>
            <p>Projects are the most important part. They prove you can build real things and teach debugging, architecture, and edge-case handling.</p>
            <h3>Project Progression</h3>
            <ol>
                <li><strong>Tutorial projects</strong> — Follow along to learn patterns</li>
                <li><strong>Modified projects</strong> — Add your own features to tutorial projects</li>
                <li><strong>Original projects</strong> — Build something from scratch</li>
                <li><strong>Collaborative projects</strong> — Contribute to open source</li>
            </ol>

            <h2>Phase 4: Job Preparation (Months 8-10)</h2>
            <h3>Build Your GitHub Profile</h3>
            <p>Pin your best projects with clear READMEs. Commit regularly to show consistency.</p>

            <h3>Practice Technical Interviews</h3>
            <p>Focus on arrays, hash maps, sorting, searching, and recursion. For junior roles, solid easy-to-medium problems are sufficient.</p>

            <h2>Realistic Expectations</h2>
            <p>With 2-3 hours daily practice, most people are job-ready in 8-12 months. You will feel confused regularly — this is normal. Progress isn't linear. Your first code will be ugly. You don't need to know everything — juniors learn on the job.</p>
        '''
    },
    'building-consistent-study-habit': {
        'title': 'Building a Consistent Study Habit: A Practical Framework',
        'subtitle': 'Stop relying on motivation — build a system instead',
        'meta_description': 'A practical framework for building a daily study habit based on behavioral psychology and the cue-routine-reward system.',
        'content': '''
            <h2>Why Motivation Fails</h2>
            <p>90% of people who set learning goals fail to follow through. The problem isn't willpower — it's strategy. Motivation is unreliable. Habits can be engineered.</p>

            <h2>The Habit Loop for Learning</h2>
            <p>Every habit follows: <strong>Cue → Routine → Reward</strong>. Design each component deliberately.</p>

            <h3>1. Design Your Cue</h3>
            <p>Tie studying to existing habits or specific times:</p>
            <ul>
                <li><strong>Time-based:</strong> "Every day at 7:00 AM, I study for 30 minutes"</li>
                <li><strong>Habit-stacked:</strong> "After I pour my morning coffee, I open my course"</li>
                <li><strong>Location-based:</strong> "When I sit at my desk, I study first"</li>
            </ul>

            <h3>2. Make the Routine Easy</h3>
            <p>Start with a minimum viable habit — so easy you can't say no. Watch one lesson, review notes for 5 minutes, or complete one quiz question. The goal is showing up consistently. Once that's automatic, increase duration.</p>

            <h3>3. Create a Reward</h3>
            <p>Track your streak, enjoy coffee only during study time, or check off a satisfying checkbox. The reward should be immediate.</p>

            <h2>The Two-Day Rule</h2>
            <p><strong>Never skip two days in a row.</strong> Missing one day is fine. Missing two creates a new pattern of not studying. If you miss a day, just do the minimum the next day.</p>

            <h2>Environment Design</h2>
            <ul>
                <li><strong>Remove friction:</strong> Keep your course bookmarked and ready</li>
                <li><strong>Add friction to distractions:</strong> Phone in another room, use website blockers</li>
                <li><strong>Create a study space:</strong> Even one corner of a room creates a location-based cue</li>
            </ul>

            <h2>When Progress Feels Slow</h2>
            <p>Learning follows the "plateau of latent potential." You study consistently but don't see results for weeks, then things suddenly click. Your brain builds neural pathways even when you can't see progress. Trust your system.</p>
        '''
    },
    'active-recall-and-spaced-repetition': {
        'title': 'Active Recall and Spaced Repetition: The Two Most Powerful Study Methods',
        'subtitle': 'The evidence-based techniques behind effective long-term learning',
        'meta_description': 'Learn how active recall and spaced repetition work and how to implement them for dramatically better retention.',
        'content': '''
            <h2>The Problem with How Most People Study</h2>
            <p>Re-reading, highlighting, and passive video watching are the least effective study methods. A meta-analysis by Dunlosky et al. (2013) rated them "low utility." The two highest-rated techniques? Active recall and spaced repetition.</p>

            <h2>What is Active Recall?</h2>
            <p>Active recall is testing yourself during learning instead of passively reviewing. The act of struggling to remember strengthens memory more than seeing information again — the "testing effect."</p>

            <h3>Practical Techniques</h3>
            <div class="card p-4 mb-3">
                <h5>Closed-Book Recall</h5>
                <p class="mb-0">After studying, close all materials and write everything you remember. The gaps reveal what to review.</p>
            </div>
            <div class="card p-4 mb-3">
                <h5>Question-Based Notes</h5>
                <p class="mb-0">Write questions instead of statements. Review by answering questions before checking notes.</p>
            </div>
            <div class="card p-4 mb-3">
                <h5>Practice Problems</h5>
                <p class="mb-0">Solving problems requires retrieving and applying concepts — the deepest form of recall.</p>
            </div>

            <h2>What is Spaced Repetition?</h2>
            <p>Review sessions spaced at increasing intervals. Without review, you forget 90% within a week. Each well-timed review flattens the forgetting curve.</p>

            <h3>Optimal Review Schedule</h3>
            <ol>
                <li>First review: 1 day after learning</li>
                <li>Second review: 3 days later</li>
                <li>Third review: 7 days later</li>
                <li>Fourth review: 14 days later</li>
                <li>Fifth review: 30 days later</li>
            </ol>

            <h2>Combining Both Techniques</h2>
            <p>The real power comes from combining them: actively test yourself on a schedule. This is the foundation of the most effective learning systems in the world.</p>
            <ol>
                <li><strong>Learn:</strong> Watch a lesson, take question-based notes</li>
                <li><strong>Recall:</strong> Immediately test yourself</li>
                <li><strong>Review Day 1:</strong> Test again, mark what you missed</li>
                <li><strong>Review Day 3:</strong> Test all, focus on missed items</li>
                <li><strong>Review Day 7+:</strong> Quick review of remaining difficult items</li>
            </ol>

            <h2>Start Small</h2>
            <p>After learning something new, close the source and recall the key points from memory. That single habit can dramatically improve your learning from day one.</p>
        '''
    },
    'ai-transforming-education': {
        'title': 'How AI is Transforming Online Education',
        'subtitle': 'The technologies reshaping how we learn in the digital age',
        'meta_description': 'Explore how AI is transforming online education through personalized learning paths, content curation, and intelligent assessment.',
        'content': '''
            <h2>The State of Online Education</h2>
            <p>The global e-learning market is projected to reach $400 billion by 2026. Yet online courses face persistent challenges: high dropout rates (often 90%+ for MOOCs), one-size-fits-all delivery, and limited feedback. AI is addressing each of these.</p>

            <h2>Personalized Learning Paths</h2>
            <p>Traditional online courses give every student the same content. AI changes this through:</p>
            <ul>
                <li><strong>Adaptive content selection:</strong> AI analyzes goals, knowledge level, and preferences to curate relevant content — the approach Learnany uses.</li>
                <li><strong>Dynamic difficulty:</strong> Increasing complexity as learners demonstrate mastery, providing support when they struggle.</li>
                <li><strong>Prerequisite mapping:</strong> Identifying knowledge gaps and recommending foundational material first.</li>
            </ul>

            <h2>Intelligent Content Curation</h2>
            <p>The internet has abundant educational content — the challenge is finding quality amid noise. Learnany's AI evaluates YouTube videos on engagement, channel authority, relevance, and educational value, analyzing in seconds what would take a human hours.</p>

            <h2>Automated Assessment</h2>
            <ul>
                <li><strong>Contextual quizzes:</strong> AI generates questions directly from lesson content</li>
                <li><strong>Immediate feedback:</strong> Instant results instead of waiting days for grading</li>
                <li><strong>Gap identification:</strong> Analyzing performance patterns to find weak areas</li>
            </ul>

            <h2>Natural Language Processing</h2>
            <ul>
                <li><strong>Automatic summarization:</strong> Concise summaries of long lectures</li>
                <li><strong>Transcript generation:</strong> Making video content searchable and accessible</li>
                <li><strong>AI tutoring:</strong> Answering questions in natural language</li>
            </ul>

            <h2>Challenges</h2>
            <p><strong>Quality assurance:</strong> AI can sometimes recommend engaging but inaccurate content. <strong>Human element:</strong> AI enhances but doesn't replace mentorship and inspiration. <strong>Equity:</strong> Those who could benefit most may have the least access to technology.</p>

            <h2>The Future</h2>
            <p>We can expect AI tutors that explain concepts multiple ways, auto-generated practice exercises for individual skill gaps, real-time translation of educational content, and collaborative AI for study groups. At Learnany, we're building toward this future.</p>
        '''
    },
}


def blog_article(request, slug):
    article = BLOG_ARTICLES.get(slug)
    if not article:
        from django.http import Http404
        raise Http404("Article not found")
    return render(request, 'blog_article.html', {'article': article})


def sitemap_xml(request):
    urls = [
        'https://learany-production.up.railway.app/',
        'https://learany-production.up.railway.app/landing/',
        'https://learany-production.up.railway.app/about/',
        'https://learany-production.up.railway.app/contact/',
        'https://learany-production.up.railway.app/blog/',
        'https://learany-production.up.railway.app/terms-of-use/',
        'https://learany-production.up.railway.app/privacy-policy/',
    ]
    for slug in BLOG_ARTICLES:
        urls.append(f'https://learany-production.up.railway.app/blog/{slug}/')

    xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
    xml += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for url in urls:
        xml += f'  <url><loc>{url}</loc></url>\n'
    xml += '</urlset>'
    return HttpResponse(xml, content_type='application/xml')


@login_required
def share_course(request, course_id):
    """Get share link for a course"""
    course = get_object_or_404(Course, id=course_id, user=request.user)
    share_url = request.build_absolute_uri(f'/shared/{course.share_token}/')
    return JsonResponse({'success': True, 'share_url': share_url})


def shared_course_preview(request, share_token):
    """Public preview of a shared course"""
    course = get_object_or_404(Course, share_token=share_token)
    chapters = course.chapters.all()
    total_episodes = sum(chapter.episodes.count() for chapter in chapters)

    # Check if user already has this course
    already_added = False
    if request.user.is_authenticated:
        already_added = Course.objects.filter(
            user=request.user, share_token=share_token
        ).exists() or course.user == request.user

    context = {
        'course': course,
        'chapters': chapters,
        'total_episodes': total_episodes,
        'share_token': share_token,
        'already_added': already_added,
        'is_owner': request.user == course.user if request.user.is_authenticated else False,
    }
    return render(request, 'shared_course.html', context)


@login_required
def clone_shared_course(request, share_token):
    """Clone a shared course into the current user's library"""
    if request.method == 'POST':
        original_course = get_object_or_404(Course, share_token=share_token)

        # Don't clone your own course
        if original_course.user == request.user:
            messages.info(request, 'This is already your course!')
            return redirect('course_detail', course_id=original_course.id)

        # Check if already cloned (by checking if user has a course with same title + subject)
        existing = Course.objects.filter(
            user=request.user,
            title=original_course.title,
            subject=original_course.subject,
        ).first()
        if existing:
            messages.info(request, 'You already have this course in your library!')
            return redirect('course_detail', course_id=existing.id)

        # Clone the course
        new_course = Course.objects.create(
            user=request.user,
            title=original_course.title,
            subject=original_course.subject,
            level=original_course.level,
            length=original_course.length,
            original_prompt=original_course.original_prompt,
        )

        # Clone chapters and episodes
        for chapter in original_course.chapters.all():
            new_chapter = Chapter.objects.create(
                course=new_course,
                title=chapter.title,
                order=chapter.order,
            )
            for episode in chapter.episodes.all():
                Episode.objects.create(
                    chapter=new_chapter,
                    title=episode.title,
                    youtube_search_query=episode.youtube_search_query,
                    youtube_video_id=episode.youtube_video_id,
                    youtube_video_title=episode.youtube_video_title,
                    youtube_video_url=episode.youtube_video_url,
                    view_count=episode.view_count,
                    like_count=episode.like_count,
                    order=episode.order,
                )

        messages.success(request, 'Course added to your library!')
        return redirect('course_detail', course_id=new_course.id)

    return redirect('home')










