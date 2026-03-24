# episode_services.py - New file for episode-specific features
from openai import OpenAI
from django.conf import settings
from youtube_transcript_api import YouTubeTranscriptApi
from .models import Episode, EpisodeTranscript, Quiz, QuizQuestion
import re


class EpisodeContentService:
    def __init__(self):
        self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.youtube_transcript_api = YouTubeTranscriptApi()

    def get_youtube_transcript(self, video_id):
        """Fetch YouTube transcript for a video"""
        try:
            transcript_list = self.youtube_transcript_api.fetch(video_id)
            full_text = ""
            for snippet in transcript_list:
                full_text += snippet.text + " "
            return full_text.strip()
        except Exception:
            # Fallback to older API style
            try:
                transcript_list = self.youtube_transcript_api.get_transcript(video_id)
                full_text = ""
                for snippet in transcript_list:
                    full_text += snippet['text'] + " "
                return full_text.strip()
            except Exception as e:
                print(f"Error fetching transcript for {video_id}: {e}")
                return None

    def ask_chatgpt(self, prompt, system_message="You are a helpful educational assistant."):
        """Helper method to query OpenAI"""
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"OpenAI API Error: {e}")
            return None

    def generate_transcript_summary(self, episode):
        """Generate and save transcript summary for an episode"""
        if not episode.youtube_video_id:
            return None

        # Check if transcript already exists
        transcript_obj, created = EpisodeTranscript.objects.get_or_create(episode=episode)

        if transcript_obj.summary and not created:
            return transcript_obj.summary

        # Get transcript
        raw_transcript = self.get_youtube_transcript(episode.youtube_video_id)
        if not raw_transcript:
            return None

        # Generate summary
        prompt = f"Summarize this video's transcript in a clear, educational way: {raw_transcript}"
        summary = self.ask_chatgpt(prompt, "You are creating educational summaries of video content.")

        # Save to database
        transcript_obj.raw_transcript = raw_transcript
        transcript_obj.summary = summary
        transcript_obj.save()

        return summary

    def generate_quiz(self, episode):
        """Generate and save quiz questions for an episode"""
        if not episode.youtube_video_id:
            return None

        # Check if quiz already exists
        if hasattr(episode, 'quiz') and episode.quiz.questions.exists():
            return episode.quiz

        # Get or create transcript
        transcript_obj, _ = EpisodeTranscript.objects.get_or_create(episode=episode)

        if not transcript_obj.raw_transcript:
            raw_transcript = self.get_youtube_transcript(episode.youtube_video_id)
            if not raw_transcript:
                return None
            transcript_obj.raw_transcript = raw_transcript
            transcript_obj.save()

        # Generate quiz questions
        prompt = f"""
        Create 3 multiple choice quiz questions about the content in this video transcript: {transcript_obj.raw_transcript}  
        Format your response EXACTLY like this:
        QU1: The question
        ANSWER: the answer
        WRONG: wrong answer
        WRONG: wrong answer
        WRONG: wrong answer
        QU2: The question
        ANSWER: the answer
        WRONG: wrong answer
        WRONG: wrong answer
        WRONG: wrong answer
        QU3: The question
        ANSWER: the answer
        WRONG: wrong answer
        WRONG: wrong answer
        WRONG: wrong answer
        """

        quiz_response = self.ask_chatgpt(prompt, "You are creating educational quiz questions.")
        if not quiz_response:
            return None

        # Parse and save quiz
        quiz = Quiz.objects.create(episode=episode)
        self.parse_and_save_quiz(quiz, quiz_response)

        return quiz

    def parse_and_save_quiz(self, quiz, response):
        """Parse ChatGPT quiz response and save to database"""
        lines = response.split('\n')
        current_question = None
        question_order = 1

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if line.startswith('QU'):
                # Extract question text
                question_text = re.sub(r'^QU\d+:\s*', '', line)
                current_question = {
                    'text': question_text,
                    'correct_answer': None,
                    'wrong_answers': [],
                    'order': question_order
                }
                question_order += 1

            elif line.startswith('ANSWER:') and current_question:
                current_question['correct_answer'] = line.replace('ANSWER:', '').strip()

            elif line.startswith('WRONG:') and current_question:
                wrong_answer = line.replace('WRONG:', '').strip()
                current_question['wrong_answers'].append(wrong_answer)

                # If we have 3 wrong answers, save the question
                if len(current_question['wrong_answers']) == 3:
                    QuizQuestion.objects.create(
                        quiz=quiz,
                        question_text=current_question['text'],
                        correct_answer=current_question['correct_answer'],
                        wrong_answer_1=current_question['wrong_answers'][0],
                        wrong_answer_2=current_question['wrong_answers'][1],
                        wrong_answer_3=current_question['wrong_answers'][2],
                        order=current_question['order']
                    )
                    current_question = None

    def get_episode_notes(self, episode):
        """Generate educational notes for an episode"""
        if not episode.youtube_video_id:
            return None

        # Get or create transcript
        transcript_obj, _ = EpisodeTranscript.objects.get_or_create(episode=episode)

        if not transcript_obj.raw_transcript:
            raw_transcript = self.get_youtube_transcript(episode.youtube_video_id)
            if not raw_transcript:
                return None
            transcript_obj.raw_transcript = raw_transcript
            transcript_obj.save()

        # Generate structured notes
        prompt = f"""
        Create structured educational notes from this video transcript: {transcript_obj.raw_transcript}

        Format the notes with:
        - Key concepts and definitions
        - Important points and takeaways
        - Examples mentioned
        - Any formulas or procedures explained

        Make it study-friendly and well-organized.
        """

        notes = self.ask_chatgpt(prompt, "You are creating educational study notes.")
        return notes