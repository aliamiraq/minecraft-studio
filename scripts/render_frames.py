import math, os, sys
from PIL import Image, ImageDraw
W, H, TOTAL = 640, 360, 240
shard, shards = int(sys.argv[1]), int(sys.argv[2])
os.makedirs("frames", exist_ok=True)
per = TOTAL // shards
for f in range(shard * per, (shard + 1) * per):
    t = f / TOTAL
    img = Image.new("RGB", (W, H), (110, 170, 255))
    d = ImageDraw.Draw(img)
    # sun
    sx = int(80 + t * (W - 160)); d.rectangle([sx, 30, sx + 50, 80], fill=(255, 230, 80))
    # blocky ground (grass + dirt)
    for x in range(0, W, 32):
        h = 230 + int(20 * math.sin((x / 32) * 0.9))
        d.rectangle([x, h, x + 31, h + 12], fill=(90, 180, 60))
        d.rectangle([x, h + 12, x + 31, H], fill=(130, 90, 55))
    # bouncing cube character
    cx = int((t * 3 % 1) * (W + 80)) - 60
    cy = 170 - int(abs(math.sin(t * math.pi * 12)) * 60)
    d.rectangle([cx, cy, cx + 48, cy + 48], fill=(60, 200, 90), outline=(20, 60, 20), width=3)
    d.rectangle([cx + 10, cy + 12, cx + 18, cy + 20], fill=(0, 0, 0))
    d.rectangle([cx + 30, cy + 12, cx + 38, cy + 20], fill=(0, 0, 0))
    d.text((10, 10), f"frame {f:03d}  |  machine {shard + 1}/{shards}", fill=(255, 255, 255))
    img.save(f"frames/f_{f:04d}.png")
print(f"shard {shard} rendered {per} frames")
