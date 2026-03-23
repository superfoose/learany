# services_optimized.py - Use this version to minimize API calls
from openai import OpenAI
from googleapiclient.discovery import build
from django.conf import settings
from .models import Course, Chapter, Episode
import re
import isodate


class OptimizedCourseGeneratorService:
    def __init__(self):
        self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.youtube = build('youtube', 'v3', developerKey=settings.YOUTUBE_API_KEY)
        self.used_video_ids = set()  # Track used videos to prevent duplicates

    def ask_chatgpt(self, question):
        """Generate course structure using ChatGPT"""
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system",
                     "content": "You are a helpful assistant that creates educational course structures."},
                    {"role": "user", "content": question}
                ]
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            raise Exception(f"ChatGPT API Error: {e}")

    def _get_video_details(self, video_ids):
        """Get video statistics and duration in a single API call"""
        if not video_ids:
            return {}
        try:
            request = self.youtube.videos().list(
                id=','.join(video_ids),
                part='statistics,contentDetails'
            )
            response = request.execute()

            details = {}
            for item in response.get('items', []):
                vid = item['id']
                stats = item.get('statistics', {})
                duration_str = item.get('contentDetails', {}).get('duration', 'PT0S')
                try:
                    duration_seconds = int(isodate.parse_duration(duration_str).total_seconds())
                except Exception:
                    duration_seconds = 0

                view_count = int(stats.get('viewCount', 0))
                like_count = int(stats.get('likeCount', 0))

                details[vid] = {
                    'duration_seconds': duration_seconds,
                    'view_count': view_count,
                    'like_count': like_count,
                }
            return details
        except Exception as e:
            print(f"YouTube video details error: {e}")
            return {}

    def _score_video(self, details):
        """Score a video based on views and likes"""
        views = details.get('view_count', 0)
        likes = details.get('like_count', 0)
        # Weighted score: views matter, but likes indicate quality
        return views + (likes * 10)

    def youtube_search_single(self, query):
        """Search YouTube and return the best quality video (not a short, not a duplicate)"""
        try:
            # Get 5 candidates to have options for filtering
            request = self.youtube.search().list(
                q=query,
                part='snippet',
                type='video',
                maxResults=5,
                order='relevance'
            )
            response = request.execute()

            items = response.get('items', [])
            if not items:
                return None

            # Get video IDs for detail lookup
            video_ids = [item['id']['videoId'] for item in items]

            # Fetch duration, views, likes in one API call
            details = self._get_video_details(video_ids)

            # Filter and score candidates
            candidates = []
            for item in items:
                vid = item['id']['videoId']

                # Skip duplicates already used in this course
                if vid in self.used_video_ids:
                    continue

                video_details = details.get(vid)
                if not video_details:
                    continue

                # Skip shorts and very short videos (under 2 minutes)
                if video_details['duration_seconds'] < 120:
                    continue

                # Skip very long videos (over 2 hours)
                if video_details['duration_seconds'] > 7200:
                    continue

                score = self._score_video(video_details)
                candidates.append({
                    'video_id': vid,
                    'title': item['snippet']['title'],
                    'url': f'https://www.youtube.com/watch?v={vid}',
                    'view_count': video_details['view_count'],
                    'like_count': video_details['like_count'],
                    'score': score,
                })

            if not candidates:
                # Fallback: if all filtered out, take the first non-duplicate longer than 60s
                for item in items:
                    vid = item['id']['videoId']
                    if vid in self.used_video_ids:
                        continue
                    video_details = details.get(vid, {})
                    if video_details.get('duration_seconds', 0) >= 60:
                        self.used_video_ids.add(vid)
                        return {
                            'video_id': vid,
                            'title': item['snippet']['title'],
                            'url': f'https://www.youtube.com/watch?v={vid}',
                            'view_count': video_details.get('view_count'),
                            'like_count': video_details.get('like_count'),
                        }
                return None

            # Pick the highest-scored candidate
            best = max(candidates, key=lambda c: c['score'])
            self.used_video_ids.add(best['video_id'])
            return {
                'video_id': best['video_id'],
                'title': best['title'],
                'url': best['url'],
                'view_count': best['view_count'],
                'like_count': best['like_count'],
            }

        except Exception as e:
            print(f"YouTube search error: {e}")
            return None



    def generate_course_structure(self, course, subject, length, level):
        """Generate complete course structure with minimal YouTube API calls"""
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
        self.parse_and_save_course_structure_optimized(course, response)

    def parse_and_save_course_structure_optimized(self, course, response):
        """Parse ChatGPT response and save to database with minimal API calls"""
        lines = response.split('\n')
        current_chapter = None
        chapter_order = 1
        episode_order = 1

        # First pass: Create chapters and episodes without YouTube data
        episodes_to_search = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if line.startswith('CH'):
                chapter_title = re.sub(r'^CH\d+:\s*', '', line)
                current_chapter = Chapter.objects.create(
                    course=course,
                    title=chapter_title,
                    order=chapter_order
                )
                chapter_order += 1
                episode_order = 1

            elif line.startswith('EP') and current_chapter:
                if '– YouTube Search: "' in line:
                    parts = line.split('– YouTube Search: "')
                    episode_title = re.sub(r'^EP\d+:\s*', '', parts[0]).strip()
                    search_query = parts[1].replace('"', '').strip()

                    # Create episode without YouTube data first
                    episode = Episode.objects.create(
                        chapter=current_chapter,
                        title=episode_title,
                        youtube_search_query=search_query,
                        order=episode_order
                    )

                    episodes_to_search.append((episode, search_query))
                    episode_order += 1

        # Second pass: Search YouTube for all episodes (this limits the API calls)
        print(f"Searching YouTube for {len(episodes_to_search)} episodes...")

        for episode, search_query in episodes_to_search:
            try:
                video_data = self.youtube_search_single(search_query)
            except Exception as e:
                print("Youtube search error:", e)

            if video_data:
                episode.youtube_video_id = video_data['video_id']
                episode.youtube_video_title = video_data['title']
                episode.youtube_video_url = video_data['url']
                episode.view_count = video_data['view_count']
                episode.like_count = video_data['like_count']
                episode.save()

        print(f"Total YouTube API calls made: {len(episodes_to_search)}")

# Usage: Replace the import in views.py
# from .services import CourseGeneratorService
# with:
# from .services_optimized import OptimizedCourseGeneratorService as CourseGeneratorService


