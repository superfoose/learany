# services.py
from openai import OpenAI
from googleapiclient.discovery import build
from django.conf import settings
from .models import Course, Chapter, Episode
import re


class CourseGeneratorService:
    def __init__(self):
        self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.youtube = build('youtube', 'v3', developerKey=settings.YOUTUBE_API_KEY)

    def ask_chatgpt(self, question):
        """Generate course structure using ChatGPT"""
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",  # Updated model name
                messages=[
                    {"role": "system",
                     "content": "You are a helpful assistant that creates educational course structures."},
                    {"role": "user", "content": question}
                ]
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            raise Exception(f"ChatGPT API Error: {e}")

    def youtube_search(self, query, max_results=3):
        """Search YouTube and return best video"""
        try:
            request = self.youtube.search().list(
                q=query,
                part='snippet',
                type='video',
                maxResults=max_results,
                order='relevance'
            )
            response = request.execute()

            if response['items']:
                # Get the best video (first result)
                item = response['items'][0]
                video_id = item['id']['videoId']
                title = item['snippet']['title']
                url = f'https://www.youtube.com/watch?v={video_id}'

                # Get video statistics
                stats = self.get_video_stats(video_id)

                return {
                    'video_id': video_id,
                    'title': title,
                    'url': url,
                    'view_count': stats.get('view_count'),
                    'like_count': stats.get('like_count')
                }
            return None
        except Exception as e:
            print(f"YouTube search error: {e}")
            return None

    def get_video_stats(self, video_id):
        """Get video statistics from YouTube API"""
        try:
            request = self.youtube.videos().list(
                part='statistics',
                id=video_id
            )
            response = request.execute()

            if response['items']:
                stats = response['items'][0]['statistics']
                return {
                    'view_count': int(stats.get('viewCount', 0)),
                    'like_count': int(stats.get('likeCount', 0))
                }
            return {}
        except Exception as e:
            print(f"Error getting video stats: {e}")
            return {}

    def generate_course_structure(self, course, subject, length, level):
        """Generate complete course structure with YouTube videos"""
        prompt = f"""Build a course about {subject} structure (chapters and episodes) the course should take around {length}. 
        Level: {level}. For each episode, provide a YouTube search query.

        Format your response EXACTLY like this:
        CH1: Chapter Title
        EP1: Episode Title – YouTube Search: "search query here"
        EP2: Episode Title – YouTube Search: "search query here"
        CH2: Chapter Title  
        EP3: Episode Title – YouTube Search: "search query here"

        I want you to just give the structure. NO OTHER WORDS. WRITE EP for each episode and CH for chapter."""

        response = self.ask_chatgpt(prompt)
        self.parse_and_save_course_structure(course, response)

    def parse_and_save_course_structure(self, course, response):
        """Parse ChatGPT response and save to database"""
        lines = response.split('\n')
        current_chapter = None
        chapter_order = 1
        episode_order = 1

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if line.startswith('CH'):
                # Extract chapter title
                chapter_title = re.sub(r'^CH\d+:\s*', '', line)
                current_chapter = Chapter.objects.create(
                    course=course,
                    title=chapter_title,
                    order=chapter_order
                )
                chapter_order += 1
                episode_order = 1

            elif line.startswith('EP') and current_chapter:
                # Extract episode title and search query
                if '– YouTube Search: "' in line:
                    parts = line.split('– YouTube Search: "')
                    episode_title = re.sub(r'^EP\d+:\s*', '', parts[0]).strip()
                    search_query = parts[1].replace('"', '').strip()

                    # Search YouTube for video
                    video_data = self.youtube_search(search_query)

                    # Create episode
                    episode = Episode.objects.create(
                        chapter=current_chapter,
                        title=episode_title,
                        youtube_search_query=search_query,
                        order=episode_order
                    )

                    # Add YouTube data if found
                    if video_data:
                        episode.youtube_video_id = video_data['video_id']
                        episode.youtube_video_title = video_data['title']
                        episode.youtube_video_url = video_data['url']
                        episode.view_count = video_data['view_count']
                        episode.like_count = video_data['like_count']
                        episode.save()

                    episode_order += 1