# To support a modern, playful GUI, we use tkinter and Pillow for image/avatar support.
# This file provides a custom assistant avatar (as a placeholder, you can replace it with your own PNG).
from PIL import Image, ImageDraw

img = Image.new('RGBA', (64, 64), (255, 255, 255, 0))
draw = ImageDraw.Draw(img)
# Draw a simple smiling face
# Head
head_color = (120, 180, 255, 255)
draw.ellipse((4, 4, 60, 60), fill=head_color, outline=(80, 140, 220, 255), width=3)
# Eyes
for x in (22, 42):
    draw.ellipse((x, 28, x+6, 34), fill=(255,255,255,255), outline=(80, 140, 220, 255))
# Smile
smile_color = (255, 255, 255, 255)
draw.arc((22, 32, 44, 50), 20, 160, fill=smile_color, width=3)
img.save('assistant_avatar.png')
