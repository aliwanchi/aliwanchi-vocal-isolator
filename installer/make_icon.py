"""Aliwanchi Vocal Isolator uygulama ikonu üretici.
Mavi->mor gradyanlı yuvarlak kare + beyaz mikrofon. icon.ico (çok boyutlu) üretir.
Çalıştır:  venv\\Scripts\\python installer\\make_icon.py
"""
import numpy as np
from PIL import Image, ImageDraw
from pathlib import Path

S = 512  # yüksek çözünürlükte çiz, sonra küçült
C1 = (59, 83, 224)    # #3b53e0  indigo
C2 = (109, 47, 214)   # #6d2fd6  mor

# --- diyagonal gradyan ---
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
t = (xx + yy) / (2 * (S - 1))
grad = np.zeros((S, S, 3), np.uint8)
for i in range(3):
    grad[..., i] = (C1[i] + (C2[i] - C1[i]) * t).astype(np.uint8)
img = Image.fromarray(grad, "RGB").convert("RGBA")

# --- yuvarlak kare maske ---
mask = Image.new("L", (S, S), 0)
md = ImageDraw.Draw(mask)
r = int(S * 0.235)
md.rounded_rectangle([0, 0, S - 1, S - 1], radius=r, fill=255)
img.putalpha(mask)

d = ImageDraw.Draw(img)
W = (255, 255, 255, 255)
cx = S // 2

# --- mikrofon kapsülü (kafa) ---
head_w = int(S * 0.26)
head_top = int(S * 0.20)
head_bot = int(S * 0.56)
d.rounded_rectangle([cx - head_w // 2, head_top, cx + head_w // 2, head_bot],
                    radius=head_w // 2, fill=W)

# --- ızgara çizgileri (gradyan renginde ince) ---
line_col = (int((C1[0]+C2[0])/2), int((C1[1]+C2[1])/2), int((C1[2]+C2[2])/2), 230)
for k in range(1, 4):
    y = head_top + int(head_w * 0.55) + k * int(head_w * 0.28)
    d.line([cx - head_w // 2 + 12, y, cx + head_w // 2 - 12, y], fill=line_col, width=max(3, S // 120))

# --- kucak (U şeklinde ark) ---
arc_r = int(S * 0.20)
arc_box = [cx - arc_r, int(S * 0.34), cx + arc_r, int(S * 0.34) + 2 * arc_r]
d.arc(arc_box, start=20, end=160, fill=W, width=max(6, S // 42))

# --- sap ---
stem_top = int(S * 0.34) + 2 * arc_r - int(S * 0.02)
stem_bot = int(S * 0.80)
d.rounded_rectangle([cx - S // 90, stem_top, cx + S // 90, stem_bot],
                    radius=S // 90, fill=W)

# --- taban ---
base_w = int(S * 0.20)
d.rounded_rectangle([cx - base_w // 2, stem_bot - S // 60, cx + base_w // 2, stem_bot + S // 60],
                    radius=S // 60, fill=W)

out_dir = Path(__file__).resolve().parent.parent
png = out_dir / "docs" / "icon.png"
ico = out_dir / "icon.ico"
img.save(png)
img.save(ico, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
print("yazildi:", ico, "ve", png)
