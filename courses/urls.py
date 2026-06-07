# # # # urls.py (app level)
# # # from django.urls import path
# # # from . import views
# # #
# # # urlpatterns = [
# # #     path('', views.course_generator_form, name='course_generator_form'),
# # #     path('generate/', views.generate_course, name='generate_course'),
# # #     path('course/<int:course_id>/', views.course_detail, name='course_detail'),
# # #     path('episode/<int:episode_id>/', views.episode_detail, name='episode_detail'),
# # # ]
# # #
# #
# # # urls.py - Add these new URL patterns to your existing urls.py
# # from django.urls import path
# # from . import views
# #
# # urlpatterns = [
# #     # Your existing URL patterns...
# #     path('', views.course_generator_form, name='course_generator_form'),
# #     path('generate/', views.generate_course, name='generate_course'),
# #     path('course/<int:course_id>/', views.course_detail, name='course_detail'),
# #     path('episode/<int:episode_id>/', views.episode_detail, name='episode_detail'),
# #
# #     # New AJAX endpoints for episode features
# #     path('episode/<int:episode_id>/generate-summary/', views.generate_episode_summary, name='generate_episode_summary'),
# #     path('episode/<int:episode_id>/generate-quiz/', views.generate_episode_quiz, name='generate_episode_quiz'),
# #     path('episode/<int:episode_id>/generate-notes/', views.generate_episode_notes, name='generate_episode_notes'),
# #     path('episode/<int:episode_id>/get-summary/', views.get_episode_summary, name='get_episode_summary'),
# #     path('episode/<int:episode_id>/get-quiz/', views.get_episode_quiz, name='get_episode_quiz'),
# # ]
#
#
# # courses/urls.py
# from django.urls import path
# from . import views
#
# urlpatterns = [
#     path('', views.course_generator_form, name='course_generator_form'),
#     path('landing/', views.landing_page, name='landing_page'),
#
#     path('generate/', views.generate_course, name='generate_course'),
#     path('course/<int:course_id>/', views.course_detail, name='course_detail'),
#     path('episode/<int:episode_id>/', views.episode_detail, name='episode_detail'),
#     path('course/<int:course_id>/delete/', views.delete_course, name='delete_course'),
#
#
#     path('create-checkout-session/', views.create_checkout_session, name='create_checkout_session'),
#     path('success/', views.success, name='success'),  # Success page after payment
#     path('cancel/', views.cancel, name='cancel'),
#     path('billing-portal/', views.create_customer_portal_session, name='billing_portal'),
#
#     # AJAX endpoints
#     path('episode/<int:episode_id>/generate-summary/', views.generate_episode_summary, name='generate_episode_summary'),
#     path('episode/<int:episode_id>/generate-quiz/', views.generate_episode_quiz, name='generate_episode_quiz'),
#     path('episode/<int:episode_id>/generate-notes/', views.generate_episode_notes, name='generate_episode_notes'),
#     path('episode/<int:episode_id>/get-summary/', views.get_episode_summary, name='get_episode_summary'),
#     path('episode/<int:episode_id>/get-quiz/', views.get_episode_quiz, name='get_episode_quiz'),
# ]


# courses/urls.py - Updated with terms acceptance routes
from django.urls import path
from . import views

urlpatterns = [
    # path('', views.course_generator_form, name='course_generator_form'),
    path('', views.home, name='home'),

    path('app/', views.course_generator_form, name='course_generator_form'),


    path('landing/', views.landing_page, name='landing_page'),
    path('about/', views.about_page, name='about_page'),
    path('contact/', views.contact_page, name='contact_page'),
    path('blog/', views.blog_index, name='blog_index'),
    path('blog/<slug:slug>/', views.blog_article, name='blog_article'),
    path('learn/', views.sample_courses, name='sample_courses'),
    path('sitemap.xml', views.sitemap_xml, name='sitemap'),

    # Terms and Privacy routes
    path('terms-of-use/', views.terms_of_use, name='terms_of_use'),
    path('privacy-policy/', views.privacy_policy, name='privacy_policy'),
    path('accept-terms/', views.accept_terms, name='accept_terms'),

    path('generate/', views.generate_course, name='generate_course'),
    path('course/<int:course_id>/', views.course_detail, name='course_detail'),
    path('episode/<int:episode_id>/', views.episode_detail, name='episode_detail'),
    path('course/<int:course_id>/delete/', views.delete_course, name='delete_course'),

    path('create-checkout-session/', views.create_checkout_session, name='create_checkout_session'),
    path('success/', views.success, name='success'),
    path('cancel/', views.cancel, name='cancel'),
    path('billing-portal/', views.create_customer_portal_session, name='billing_portal'),

    # AJAX endpoints
    path('episode/<int:episode_id>/generate-summary/', views.generate_episode_summary, name='generate_episode_summary'),
    path('episode/<int:episode_id>/generate-quiz/', views.generate_episode_quiz, name='generate_episode_quiz'),
    path('episode/<int:episode_id>/generate-notes/', views.generate_episode_notes, name='generate_episode_notes'),
    path('episode/<int:episode_id>/get-summary/', views.get_episode_summary, name='get_episode_summary'),
    path('episode/<int:episode_id>/get-quiz/', views.get_episode_quiz, name='get_episode_quiz'),

    # Share course
    path('course/<int:course_id>/share/', views.share_course, name='share_course'),
    path('shared/<uuid:share_token>/', views.shared_course_preview, name='shared_course_preview'),
    path('shared/<uuid:share_token>/clone/', views.clone_shared_course, name='clone_shared_course'),
]