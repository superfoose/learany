# # admin.py
# from django.contrib import admin
# from .models import Course, Chapter, Episode
#
#
# @admin.register(Course)
# class CourseAdmin(admin.ModelAdmin):
#     list_display = ['title', 'subject', 'level', 'length', 'created_at']
#     list_filter = ['level', 'created_at']
#     search_fields = ['title', 'subject']
#     readonly_fields = ['created_at']
#
#
# class EpisodeInline(admin.TabularInline):
#     model = Episode
#     extra = 0
#     fields = ['title', 'youtube_video_title', 'youtube_video_id', 'view_count', 'like_count', 'order']
#     readonly_fields = ['youtube_video_title', 'youtube_video_id', 'view_count', 'like_count']
#
#
# @admin.register(Chapter)
# class ChapterAdmin(admin.ModelAdmin):
#     list_display = ['title', 'course', 'order']
#     list_filter = ['course']
#     search_fields = ['title', 'course__title']
#     inlines = [EpisodeInline]
#
#
# @admin.register(Episode)
# class EpisodeAdmin(admin.ModelAdmin):
#     list_display = ['title', 'chapter', 'youtube_video_title', 'view_count', 'order']
#     list_filter = ['chapter__course', 'chapter']
#     search_fields = ['title', 'youtube_video_title', 'youtube_search_query']
#     readonly_fields = ['youtube_video_title', 'youtube_video_id', 'youtube_video_url', 'view_count', 'like_count']
#
#     fieldsets = (
#         ('Episode Information', {
#             'fields': ('chapter', 'title', 'order')
#         }),
#         ('YouTube Integration', {
#             'fields': ('youtube_search_query', 'youtube_video_title', 'youtube_video_id', 'youtube_video_url')
#         }),
#         ('Statistics', {
#             'fields': ('view_count', 'like_count')
#         }),
#     )


# Add this to your courses/admin.py file

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import UserProfile, Course, Chapter, Episode, EpisodeTranscript, Quiz, QuizQuestion


# UserProfile admin
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'has_accepted_terms', 'terms_accepted_at', 'created_at')
    list_filter = ('has_accepted_terms', 'created_at', 'terms_accepted_at')
    search_fields = ('user__username', 'user__email', 'user__first_name', 'user__last_name')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        (None, {
            'fields': ('user', 'has_accepted_terms', 'terms_accepted_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


# Optional: Inline UserProfile in User admin
class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    readonly_fields = ('created_at', 'updated_at')


# Extend User admin to include UserProfile
class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)


# Re-register UserAdmin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)