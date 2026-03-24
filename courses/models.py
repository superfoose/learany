
from django.db import models
from django.contrib.auth.models import User
import uuid

# Temporary fix for models.py - add null=True temporarily
class Course(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='courses', null=True, blank=True)  # Temporary: allow null
    title = models.CharField(max_length=500)
    subject = models.CharField(max_length=300)
    level = models.CharField(max_length=20, choices=[
        ('Intro', 'Introduction'),
        ('Intermediate', 'Intermediate'),
        ('Advanced', 'Advanced')
    ])
    length = models.CharField(max_length=50)
    share_token = models.UUIDField(default=uuid.uuid4, unique=True)
    original_prompt = models.CharField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def get_total_episodes(self):
        return sum(chapter.episodes.count() for chapter in self.chapters.all())



class Chapter(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='chapters')
    title = models.CharField(max_length=500)
    order = models.PositiveIntegerField()

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.course.title} - {self.title}"


class Episode(models.Model):
    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name='episodes')
    title = models.CharField(max_length=500)
    youtube_search_query = models.CharField(max_length=500)
    youtube_video_id = models.CharField(max_length=50, blank=True, null=True)
    youtube_video_title = models.CharField(max_length=500, blank=True, null=True)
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












class CourseProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='course_progress')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='progress')
    last_episode = models.ForeignKey(Episode, on_delete=models.SET_NULL, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'course')
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.user.username} - {self.course.title} - {self.last_episode}"


from django.db.models.signals import post_save
from django.dispatch import receiver

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    has_accepted_terms = models.BooleanField(default=False)
    terms_accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - Profile"

# Signals to create profiles automatically
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()
    else:
        UserProfile.objects.create(user=instance)