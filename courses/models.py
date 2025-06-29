# # models.py
# from django.db import models
#
#
# class Course(models.Model):
#     title = models.CharField(max_length=200)
#     subject = models.CharField(max_length=100)
#     level = models.CharField(max_length=20, choices=[
#         ('Intro', 'Introduction'),
#         ('Advanced', 'Advanced')
#     ])
#     length = models.CharField(max_length=50)
#     created_at = models.DateTimeField(auto_now_add=True)
#
#     def __str__(self):
#         return self.title
#
#
# class Chapter(models.Model):
#     course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='chapters')
#     title = models.CharField(max_length=200)
#     order = models.PositiveIntegerField()
#
#     class Meta:
#         ordering = ['order']
#
#     def __str__(self):
#         return f"{self.course.title} - {self.title}"
#
#
# class Episode(models.Model):
#     chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name='episodes')
#     title = models.CharField(max_length=200)
#     youtube_search_query = models.CharField(max_length=200)
#     youtube_video_id = models.CharField(max_length=50, blank=True, null=True)
#     youtube_video_title = models.CharField(max_length=200, blank=True, null=True)
#     youtube_video_url = models.URLField(blank=True, null=True)
#     view_count = models.BigIntegerField(blank=True, null=True)
#     like_count = models.BigIntegerField(blank=True, null=True)
#     order = models.PositiveIntegerField()
#
#
#
#
#     class Meta:
#         ordering = ['order']
#
#     def __str__(self):
#         return f"{self.chapter.title} - {self.title}"
#
#
# # Add these new models to your existing models.py
#
# from django.db import models
#
# # Your existing models...
#
# class EpisodeTranscript(models.Model):
#     episode = models.OneToOneField(Episode, on_delete=models.CASCADE, related_name='transcript')
#     raw_transcript = models.TextField(blank=True, null=True)
#     summary = models.TextField(blank=True, null=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
#
#     def __str__(self):
#         return f"Transcript for {self.episode.title}"
#
# class Quiz(models.Model):
#     episode = models.OneToOneField(Episode, on_delete=models.CASCADE, related_name='quiz')
#     created_at = models.DateTimeField(auto_now_add=True)
#
#     def __str__(self):
#         return f"Quiz for {self.episode.title}"
#
# class QuizQuestion(models.Model):
#     quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
#     question_text = models.TextField()
#     correct_answer = models.CharField(max_length=500)
#     wrong_answer_1 = models.CharField(max_length=500)
#     wrong_answer_2 = models.CharField(max_length=500)
#     wrong_answer_3 = models.CharField(max_length=500)
#     order = models.IntegerField(default=1)
#
#     class Meta:
#         ordering = ['order']
#
#     def __str__(self):
#         return f"Question {self.order}: {self.question_text[:50]}..."
#
#     def get_all_answers_shuffled(self):
#         import random
#         answers = [
#             {'text': self.correct_answer, 'is_correct': True},
#             {'text': self.wrong_answer_1, 'is_correct': False},
#             {'text': self.wrong_answer_2, 'is_correct': False},
#             {'text': self.wrong_answer_3, 'is_correct': False},
#         ]
#         random.shuffle(answers)
#         return answers


# models.py - Updated to associate courses with users
from django.db import models
from django.contrib.auth.models import User


# class Course(models.Model):
#     user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='courses')  # NEW: Associate with user
#     title = models.CharField(max_length=200)
#     subject = models.CharField(max_length=100)
#     level = models.CharField(max_length=20, choices=[
#         ('Intro', 'Introduction'),
#         ('Intermediate', 'Intermediate'),
#         ('Advanced', 'Advanced')
#     ])
#     length = models.CharField(max_length=50)
#     created_at = models.DateTimeField(auto_now_add=True)
#
#     class Meta:
#         ordering = ['-created_at']  # Show newest first
#
#     def __str__(self):
#         return self.title
#
#     def get_total_episodes(self):
#         return sum(chapter.episodes.count() for chapter in self.chapters.all())

# Temporary fix for models.py - add null=True temporarily
class Course(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='courses', null=True, blank=True)  # Temporary: allow null
    title = models.CharField(max_length=200)
    subject = models.CharField(max_length=100)
    level = models.CharField(max_length=20, choices=[
        ('Intro', 'Introduction'),
        ('Intermediate', 'Intermediate'),
        ('Advanced', 'Advanced')
    ])
    length = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def get_total_episodes(self):
        return sum(chapter.episodes.count() for chapter in self.chapters.all())



class Chapter(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='chapters')
    title = models.CharField(max_length=200)
    order = models.PositiveIntegerField()

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.course.title} - {self.title}"


class Episode(models.Model):
    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name='episodes')
    title = models.CharField(max_length=200)
    youtube_search_query = models.CharField(max_length=200)
    youtube_video_id = models.CharField(max_length=50, blank=True, null=True)
    youtube_video_title = models.CharField(max_length=200, blank=True, null=True)
    youtube_video_url = models.URLField(blank=True, null=True)
    view_count = models.BigIntegerField(blank=True, null=True)
    like_count = models.BigIntegerField(blank=True, null=True)
    order = models.PositiveIntegerField()

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.chapter.title} - {self.title}"


class EpisodeTranscript(models.Model):
    episode = models.OneToOneField(Episode, on_delete=models.CASCADE, related_name='transcript')
    raw_transcript = models.TextField(blank=True, null=True)
    summary = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Transcript for {self.episode.title}"


class Quiz(models.Model):
    episode = models.OneToOneField(Episode, on_delete=models.CASCADE, related_name='quiz')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Quiz for {self.episode.title}"


class QuizQuestion(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    question_text = models.TextField()
    correct_answer = models.CharField(max_length=500)
    wrong_answer_1 = models.CharField(max_length=500)
    wrong_answer_2 = models.CharField(max_length=500)
    wrong_answer_3 = models.CharField(max_length=500)
    order = models.IntegerField(default=1)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"Question {self.order}: {self.question_text[:50]}..."

    def get_all_answers_shuffled(self):
        import random
        answers = [
            {'text': self.correct_answer, 'is_correct': True},
            {'text': self.wrong_answer_1, 'is_correct': False},
            {'text': self.wrong_answer_2, 'is_correct': False},
            {'text': self.wrong_answer_3, 'is_correct': False},
        ]
        random.shuffle(answers)
        return answers