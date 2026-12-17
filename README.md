# Thagi Alert: Scam Story Shorts Generator

Turns a story JSON file into a 9:16 MP4 (Hindi voice-over, zoom animation, on-screen text).

## Run on GitHub (no setup on your PC)
1. Create a new GitHub repo and upload these files.
2. Add a new story in `stories/` (copy `story_001.json`).
3. Go to **Actions → Make video → Run workflow**, enter the story path.
4. When it finishes, download the `video` artifact (your MP4 + title).

## Run locally
    pip install -r requirements.txt   # also needs ffmpeg installed
    python generate_images.py stories/story_001.json   # optional
    python make_video.py stories/story_001.json

## Use your own images
Put `scene_1.png`, `scene_2.png` ... in `images/<story_id>/`. Existing images are never overwritten.

## Keep it monetizable
Write each story yourself (or heavily edit AI drafts), base it on a real current scam,
vary visuals and hooks, and always end Part 2 with real advice (1930, cybercrime.gov.in).
