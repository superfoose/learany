# services_optimized.py - Use this version to minimize API calls
from openai import OpenAI
from googleapiclient.discovery import build
from django.conf import settings
from .models import Course, Chapter, Episode
from youtube_transcript_api import YouTubeTranscriptApi
import re
import isodate


class OptimizedCourseGeneratorService:
    def __init__(self):
        self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.youtube = build('youtube', 'v3', developerKey=settings.YOUTUBE_API_KEY)
        self.used_video_ids = set()  # Track used videos to prevent duplicates
        self.youtube_transcript_api = YouTubeTranscriptApi()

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

    def _is_title_relevant(self, video_title, search_query):
        """Check if a YouTube video title is relevant to the episode topic"""
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You check if a YouTube video title is relevant to a search topic. Reply ONLY with 'YES' or 'NO'."},
                    {"role": "user", "content": f"Is this video title relevant to the topic?\nTopic: {search_query}\nVideo title: {video_title}"}
                ]
            )
            return response.choices[0].message.content.strip().upper().startswith('YES')
        except Exception:
            # If check fails, assume relevant to avoid dropping videos unnecessarily
            return True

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

                # Check if the video title is relevant to the episode topic
                video_title = item['snippet']['title']
                if not self._is_title_relevant(video_title, query):
                    print(f"Skipping irrelevant video: '{video_title}' for query: '{query}'")
                    continue

                score = self._score_video(video_details)
                candidates.append({
                    'video_id': vid,
                    'title': video_title,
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



    def _get_transcript(self, video_id):
        """Fetch YouTube transcript for a video"""
        try:
            transcript_list = self.youtube_transcript_api.fetch(video_id)
            full_text = ""
            for snippet in transcript_list:
                full_text += snippet.text + " "
            # Limit to first 1500 chars to save tokens
            return full_text.strip()[:1500]
        except Exception:
            # Fallback to older API style
            try:
                transcript_list = self.youtube_transcript_api.get_transcript(video_id)
                full_text = ""
                for snippet in transcript_list:
                    full_text += snippet['text'] + " "
                return full_text.strip()[:1500]
            except Exception as e:
                print(f"Transcript unavailable for {video_id}: {e}")
                return None

    def _check_video_relevance(self, transcript_text, episode_title, course_subject):
        """Use GPT-4o-mini to check if transcript content matches the episode topic"""
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You check if a video's content matches its intended topic. Reply ONLY with YES or NO."},
                    {"role": "user", "content": f'Course subject: "{course_subject}"\nEpisode topic: "{episode_title}"\n\nDoes this video transcript cover the episode topic above?\n\nTranscript excerpt: "{transcript_text}"\n\nAnswer YES or NO only.'}
                ],
                max_tokens=3
            )
            answer = response.choices[0].message.content.strip().upper()
            return answer.startswith('YES')
        except Exception as e:
            print(f"Relevance check error: {e}")
            return True  # If check fails, keep the episode

    def _find_duplicate_episodes(self, episode_summaries):
        """Use GPT-4o-mini to find episodes covering the same subject. Returns list of episode IDs to remove."""
        if len(episode_summaries) < 2:
            return []

        # Build a list of episodes with their transcript summaries
        episode_list = ""
        for ep_id, title, transcript_snippet in episode_summaries:
            episode_list += f"ID:{ep_id} | Title: {title} | Content: {transcript_snippet[:300]}\n"

        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You find duplicate/overlapping content in a course. When two episodes cover the same subject, return the ID of the one to REMOVE (keep the first one, remove the later duplicate). Reply ONLY with a comma-separated list of IDs to remove, or NONE if no duplicates."},
                    {"role": "user", "content": f"Find episodes that cover the same subject. Return IDs to remove (keep the earlier one):\n\n{episode_list}\n\nAnswer with comma-separated IDs to remove, or NONE."}
                ],
                max_tokens=100
            )
            answer = response.choices[0].message.content.strip()
            if answer.upper() == 'NONE':
                return []

            # Parse comma-separated IDs
            ids_to_remove = []
            for part in answer.split(','):
                part = part.strip()
                # Extract numeric ID
                nums = re.findall(r'\d+', part)
                if nums:
                    ids_to_remove.append(int(nums[0]))
            return ids_to_remove
        except Exception as e:
            print(f"Duplicate check error: {e}")
            return []

    def _cleanup_empty_chapters(self, course):
        """Delete chapters that have no episodes left after filtering"""
        for chapter in course.chapters.all():
            if chapter.episodes.count() == 0:
                print(f"Removing empty chapter: {chapter.title}")
                chapter.delete()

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
        self.parse_and_save_course_structure_optimized(course, response, subject)

    def parse_and_save_course_structure_optimized(self, course, response, subject=''):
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

        # Second pass: Search YouTube for all episodes
        print(f"Searching YouTube for {len(episodes_to_search)} episodes...")

        for episode, search_query in episodes_to_search:
            try:
                video_data = self.youtube_search_single(search_query)
            except Exception as e:
                print("Youtube search error:", e)
                video_data = None

            if video_data:
                episode.youtube_video_id = video_data['video_id']
                episode.youtube_video_title = video_data['title']
                episode.youtube_video_url = video_data['url']
                episode.view_count = video_data['view_count']
                episode.like_count = video_data['like_count']
                episode.save()
            else:
                # No video found at all — delete episode
                print(f"No video found for episode: {episode.title} — removing")
                episode.delete()

        # Third pass: Verify video relevance using transcripts
        try:
            print("Verifying video relevance using transcripts...")
            remaining_episodes = list(Episode.objects.filter(
                chapter__course=course,
                youtube_video_id__isnull=False
            ).exclude(youtube_video_id=''))

            episode_transcripts = {}  # Store transcripts for reuse in dedup pass

            for episode in remaining_episodes:
                try:
                    transcript = self._get_transcript(episode.youtube_video_id)
                    if not transcript:
                        print(f"No transcript for: {episode.title} — keeping")
                        continue

                    episode_transcripts[episode.id] = (episode, transcript)

                    is_relevant = self._check_video_relevance(transcript, episode.title, subject)
                    if not is_relevant:
                        print(f"Off-topic video removed: {episode.title}")
                        episode.delete()
                        if episode.id in episode_transcripts:
                            del episode_transcripts[episode.id]
                except (SystemExit, KeyboardInterrupt):
                    print("Worker timeout during transcript check — skipping remaining checks")
                    break
                except Exception as e:
                    print(f"Error checking episode {episode.title}: {e}")
                    continue
        except (SystemExit, KeyboardInterrupt):
            print("Worker timeout during transcript verification — skipping")
            episode_transcripts = {}
        except Exception as e:
            print(f"Transcript verification pass failed: {e}")
            episode_transcripts = {}

        # Fourth pass: Find and remove duplicate/overlapping content
        try:
            print("Checking for overlapping content between episodes...")
            episode_summaries = [
                (ep_id, ep.title, transcript)
                for ep_id, (ep, transcript) in episode_transcripts.items()
            ]

            if len(episode_summaries) >= 2:
                ids_to_remove = self._find_duplicate_episodes(episode_summaries)
                if ids_to_remove:
                    for ep_id in ids_to_remove:
                        try:
                            ep = Episode.objects.get(id=ep_id, chapter__course=course)
                            print(f"Duplicate content removed: {ep.title}")
                            ep.delete()
                        except Episode.DoesNotExist:
                            pass
                    print(f"Removed {len(ids_to_remove)} duplicate episodes")
                else:
                    print("No duplicate content found")
        except (SystemExit, KeyboardInterrupt):
            print("Worker timeout during duplicate check — skipping")
        except Exception as e:
            print(f"Duplicate check pass failed: {e}")

        # Cleanup: Remove chapters with no episodes left
        self._cleanup_empty_chapters(course)

        final_count = Episode.objects.filter(chapter__course=course).count()
        print(f"Course complete: {final_count} episodes after quality filtering")


