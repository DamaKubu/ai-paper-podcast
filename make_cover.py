from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SIZE = 3000
BACKGROUND = (255, 255, 255)
INK = (18, 18, 18)
MUTE = (90, 97, 104)
RED = (227, 18, 11)
SLATE = (46, 111, 142)
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
OUTPUT = Path(__file__).resolve().parent / "cover.png"
MARGIN = 260


def main():
    image = Image.new("RGB", (SIZE, SIZE), BACKGROUND)
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, SIZE, 120], fill=RED)
    small = ImageFont.truetype(SANS, 120)
    big = ImageFont.truetype(SERIF, 330)
    medium = ImageFont.truetype(SANS, 190)
    draw.text((MARGIN, 420), "AI AND AI SAFETY PAPERS, NARRATED", font=small, fill=RED)
    draw.text((MARGIN, 700), "Tiny AI", font=big, fill=INK)
    draw.text((MARGIN, 1080), "Experiments", font=big, fill=INK)
    draw.text((MARGIN, 1560), "Podcast", font=medium, fill=SLATE)
    draw.text((MARGIN, 1820), "research, read aloud", font=medium, fill=SLATE)
    draw_waveform(draw)
    draw.line([MARGIN, 2700, SIZE - MARGIN, 2700], fill=(213, 221, 225), width=8)
    image.save(OUTPUT, optimize=True)
    print(f"wrote {OUTPUT.name} {SIZE}x{SIZE}")


def draw_waveform(draw):
    heights = [60, 140, 220, 120, 300, 180, 90, 260, 340, 200, 110, 240, 160, 70, 190, 280, 130, 60, 210, 150]
    bar = 60
    gap = 52
    base = 2400
    x = MARGIN
    for height in heights:
        draw.rounded_rectangle([x, base - height // 2, x + bar, base + height // 2], radius=bar // 2, fill=RED)
        x += bar + gap


if __name__ == "__main__":
    main()
