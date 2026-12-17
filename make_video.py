"""story.json -> vertical MP4 (voice-over + motion-comic zoom + on-screen text).

Usage:
  python make_video.py stories/story_001.json
  python make_video.py stories/story_001.json --silent   # no network, test run
"""
import argparse, asyncio, json, subprocess, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]

def font(size):
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

def duration(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)])
    return float(out.strip())

async def tts(text, voice, out_path, rate="-5%"):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate).save(str(out_path))

def make_audio(scene, story, out_mp3, silent):
    if silent:
        secs = max(2.0, len(scene["voice"]) / 14)
        run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
             "-t", f"{secs:.2f}", "-q:a", "9", str(out_mp3)])
        return
    voice = story["caller_voice"] if scene.get("caller") else story["voice"]
    # Caller voice: faster + lower pitch for a slightly sinister feel
    if scene.get("caller"):
        import edge_tts
        asyncio.run(edge_tts.Communicate(scene["voice"], voice, rate="+5%",
                                         pitch="-20Hz").save(str(out_mp3)))
    else:
        asyncio.run(tts(scene["voice"], voice, out_mp3))

def prepare_image(story_id, idx, scene, out_png):
    src = Path("images") / story_id / f"scene_{idx}.png"
    if src.exists():
        img = Image.open(src).convert("RGB")
        scale = max(W / img.width, H / img.height)       # cover-crop to 9:16
        img = img.resize((int(img.width * scale), int(img.height * scale)))
        l, t = (img.width - W) // 2, (img.height - H) // 2
        img = img.crop((l, t, l + W, t + H))
    else:                                                  # placeholder
        img = Image.new("RGB", (W, H), (14, 16, 28))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, 40, H], fill=(255, 214, 0))
        d.rectangle([W - 40, 0, W, H], fill=(255, 59, 72))
        wrapped = "\n".join(textwrap.wrap(scene["image_prompt"], 26))
        d.multiline_text((90, 700), "[ add image ]\n\n" + wrapped,
                         font=font(54), fill=(120, 125, 150), spacing=14)
    # dark gradient at the bottom for readable text
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for y in range(H // 2, H):
        od.line([(0, y), (W, y)], fill=(0, 0, 0, int(190 * (y - H // 2) / (H / 2))))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    # on-screen text
    d = ImageDraw.Draw(img)
    f = font(92)
    lines = textwrap.wrap(scene["text"], 14) or [""]
    y = H - 520
    for line in lines:
        w = d.textlength(line, font=f)
        d.text(((W - w) / 2, y), line, font=f, fill=(255, 214, 0),
               stroke_width=8, stroke_fill=(0, 0, 0))
        y += 115
    # small branding tag
    d.text((50, 60), "THAGI ALERT", font=font(40), fill=(255, 59, 72),
           stroke_width=4, stroke_fill=(0, 0, 0))
    img.save(out_png)

def make_clip(png, mp3, dur, out_mp4, idx):
    frames = int(dur * FPS)
    # alternate zoom-in / zoom-out so it doesn't feel repetitive
    if idx % 2:
        z = f"min(1+0.0009*on,1.25)"
    else:
        z = f"max(1.25-0.0009*on,1.0)"
    vf = (f"scale={int(W*1.5)}:{int(H*1.5)},"
          f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
          f"d={frames}:s={W}x{H}:fps={FPS},format=yuv420p")
    run(["ffmpeg", "-y", "-loop", "1", "-i", str(png), "-i", str(mp3),
         "-vf", vf, "-af", "apad", "-t", f"{dur:.2f}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
         "-c:a", "aac", "-ar", "44100", "-ac", "2", str(out_mp4)])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--silent", action="store_true", help="skip TTS (offline test)")
    args = ap.parse_args()

    story = json.loads(Path(args.story).read_text(encoding="utf-8"))
    work = Path("build") / story["id"]
    work.mkdir(parents=True, exist_ok=True)
    out_dir = Path("output"); out_dir.mkdir(exist_ok=True)

    clips = []
    for i, sc in enumerate(story["scenes"], 1):
        print(f"scene {i}/{len(story['scenes'])}")
        mp3, png, clip = work / f"s{i}.mp3", work / f"s{i}.png", work / f"s{i}.mp4"
        make_audio(sc, story, mp3, args.silent)
        prepare_image(story["id"], i, sc, png)
        make_clip(png, mp3, duration(mp3) + 0.5, clip, i)
        clips.append(clip)

    lst = work / "list.txt"
    lst.write_text("".join(f"file '{c.resolve()}'\n" for c in clips))
    final = out_dir / f"{story['id']}.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
         "-c", "copy", str(final)])
    (out_dir / f"{story['id']}_title.txt").write_text(story["title"], encoding="utf-8")
    print("done ->", final, f"({duration(final):.1f}s)")

if __name__ == "__main__":
    main()
