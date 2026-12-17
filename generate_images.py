"""Optional: auto-generate scene images from a free endpoint (Pollinations).
Quality/availability can vary. You can also drop your own PNGs into
images/<story_id>/scene_1.png, scene_2.png ... and skip this step.
"""
import json, sys, time, urllib.parse
from pathlib import Path
import requests

def main(story_path):
    story = json.loads(Path(story_path).read_text(encoding="utf-8"))
    out = Path("images") / story["id"]
    out.mkdir(parents=True, exist_ok=True)
    for i, sc in enumerate(story["scenes"], 1):
        target = out / f"scene_{i}.png"
        if target.exists():
            continue
        prompt = f'{sc["image_prompt"]}, {story["style"]}'
        url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
               + "?width=1080&height=1920&nologo=true&seed=" + str(100 + i))
        for attempt in range(3):
            try:
                r = requests.get(url, timeout=120)
                r.raise_for_status()
                target.write_bytes(r.content)
                print("saved", target)
                break
            except Exception as e:
                print("retry", i, e)
                time.sleep(5)
        else:
            print("skipped scene", i, "(placeholder will be used)")

if __name__ == "__main__":
    main(sys.argv[1])
