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