# services_optimized.py - Use this version to minimize API calls
from openai import OpenAI
from googleapiclient.discovery import build
from django.conf import settings
from .models import Course, Chapter, Episode
import re
import asyncio
from youtubesearchpython import VideosSearch
from tenacity import retry, wait_random, stop_after_attempt
import random
import time

class OptimizedCourseGeneratorService:
    def __init__(self):
        self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.youtube = build('youtube', 'v3', developerKey=settings.YOUTUBE_API_KEY)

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

    def youtube_search_batch(self, queries):
        """Search multiple YouTube queries in batches to optimize API usage"""
        results = {}

        # Process queries in smaller batches
        for query in queries:
            try:
                # Single search per episode - 1 API call
                request = self.youtube.search().list(
                    q=query,
                    part='snippet',
                    type='video',
                    maxResults=1,  # Only get the best result
                    order='relevance'
                )
                response = request.execute()

                if response['items']:
                    item = response['items'][0]
                    results[query] = {
                        'video_id': item['id']['videoId'],
                        'title': item['snippet']['title'],
                        'url': f'https://www.youtube.com/watch?v={item["id"]["videoId"]}',
                        'view_count': None,  # Skip stats to save API calls
                        'like_count': None
                    }
                else:
                    results[query] = None
            except Exception as e:
                print(f"YouTube search error for '{query}': {e}")
                results[query] = None

        return results

    def youtube_search_single(self, query):
        """Search YouTube for a single query - 1 API call"""
        try:
            request = self.youtube.search().list(
                q=query,
                part='snippet',
                type='video',
                maxResults=1,
                order='relevance'
            )
            response = request.execute()

            if response['items']:
                item = response['items'][0]
                return {
                    'video_id': item['id']['videoId'],
                    'title': item['snippet']['title'],
                    'url': f'https://www.youtube.com/watch?v={item["id"]["videoId"]}',
                    'view_count': None,  # Skip to save API quota
                    'like_count': None
                }
            return None
        except Exception as e:
            print(f"YouTube search error: {e}")
            return None

    @retry(wait=wait_random(min=1, max=2), stop=stop_after_attempt(5))
    def search_single_query(query, max_results=1):
        print(f"Searching: {query}")
        videos_search = VideosSearch(query, limit=max_results)
        results = videos_search.result()['result']
        filtered = [
            {
                "name": vid["title"],
                "video_id": vid["id"],
                "link": vid["link"],
                "views": vid.get("viewCount", {}).get("text", "N/A"),
                "published": vid.get("publishedTime", "N/A")
            }
            for vid in results
            if vid.get("viewCount", {}).get("text", "N/A") != "N/A"
        ]
        return filtered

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
                video_data = self.search_single_query(search_query)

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


