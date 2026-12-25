# -*- coding: utf-8 -*-
"""Sinh icon ứng dụng TTDN (PNG 128px) bằng Pillow.

Chạy: venv/bin/python addons/ttdn_theme/tools/generate_icons.py
"""
import math
import os

from PIL import Image, ImageDraw

SIZE = 512
OUT_SIZE = 128
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'static', 'description', 'icons')

WHITE = (255, 255, 255, 255)
START = (0x1E, 0x3A, 0x5F)
END = (0x25, 0x63, 0xEB)


def _background():
    img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    for y in range(SIZE):
        t = y / (SIZE - 1)
        color = tuple(int(START[i] + (END[i] - START[i]) * t) for i in range(3)) + (255,)
        draw.line([(0, y), (SIZE, y)], fill=color)
    mask = Image.new('L', (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, SIZE - 1, SIZE - 1], radius=112, fill=255)
    img.putalpha(mask)
    return img


def _compose(draw_glyph, filename):
    img = _background()
    glyph = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    draw_glyph(ImageDraw.Draw(glyph))
    img = Image.alpha_composite(img, glyph)
    img = img.resize((OUT_SIZE, OUT_SIZE), Image.LANCZOS)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, filename)
    img.save(path)
    print('wrote', path)


def glyph_overview(d):
    cell, gap, start = 132, 44, 108
    for row in range(2):
        for col in range(2):
            x = start + col * (cell + gap)
            y = start + row * (cell + gap)
            d.rounded_rectangle([x, y, x + cell, y + cell], radius=30, fill=WHITE)


def glyph_van_ban(d):
    d.rounded_rectangle([150, 96, 362, 416], radius=28, outline=WHITE, width=26)
    d.line([(206, 190), (306, 190)], fill=WHITE, width=26)
    d.line([(206, 256), (306, 256)], fill=WHITE, width=26)
    d.line([(206, 322), (270, 322)], fill=WHITE, width=26)


def glyph_khach_hang(d):
    d.ellipse([168, 120, 292, 244], fill=WHITE)
    d.pieslice([120, 260, 340, 440], 180, 360, fill=WHITE)
    d.ellipse([310, 170, 402, 262], fill=WHITE)
    d.pieslice([276, 288, 448, 430], 180, 360, fill=WHITE)


def glyph_nhan_su(d):
    d.ellipse([130, 118, 250, 238], fill=WHITE)
    d.pieslice([88, 254, 292, 424], 180, 360, fill=WHITE)
    for index, height in enumerate((96, 148, 200)):
        x = 318 + index * 46
        d.rounded_rectangle([x, 420 - height, x + 30, 420], radius=10, fill=WHITE)


def glyph_audit(d):
    d.rounded_rectangle([140, 108, 372, 416], radius=28, outline=WHITE, width=26)
    d.rounded_rectangle([212, 84, 300, 132], radius=16, fill=WHITE)
    d.line([(186, 226), (226, 268), (302, 182)], fill=WHITE, width=28, joint='curve')
    d.line([(186, 330), (300, 330)], fill=WHITE, width=26)


def glyph_apps(d):
    for row in range(3):
        for col in range(3):
            x = 128 + col * 128
            y = 128 + row * 128
            d.rounded_rectangle([x, y, x + 72, y + 72], radius=20, fill=WHITE)


def glyph_settings(d):
    center = 256
    outer, inner, teeth = 128, 84, 8
    points = []
    steps = teeth * 4
    for step in range(steps):
        angle = 2 * math.pi * step / steps
        radius = outer if step % 4 in (1, 2) else 108
        points.append((center + radius * math.cos(angle), center + radius * math.sin(angle)))
    d.polygon(points, fill=WHITE)
    d.ellipse([center - inner, center - inner, center + inner, center + inner], outline=WHITE, width=0)


def glyph_settings_fixed(d):
    center = 256
    outer, inner, teeth = 132, 86, 8
    points = []
    steps = teeth * 4
    for step in range(steps):
        angle = 2 * math.pi * step / steps
        radius = outer if step % 4 in (1, 2) else 106
        points.append((center + radius * math.cos(angle), center + radius * math.sin(angle)))
    d.polygon(points, fill=WHITE)
    # Khoét lỗ giữa bằng màu nền gradient gần đúng
    d.ellipse([center - inner, center - inner, center + inner, center + inner], fill=(0x22, 0x4C, 0xA4, 255))


def main():
    _compose(glyph_overview, 'overview.png')
    _compose(glyph_van_ban, 'van_ban.png')
    _compose(glyph_khach_hang, 'khach_hang.png')
    _compose(glyph_nhan_su, 'nhan_su.png')
    _compose(glyph_audit, 'audit.png')
    _compose(glyph_apps, 'apps.png')
    _compose(glyph_settings_fixed, 'settings.png')
    # Icon module (trang Ứng dụng)
    module_icon = os.path.join(OUT_DIR, '..', 'icon.png')
    Image.open(os.path.join(OUT_DIR, 'overview.png')).save(module_icon)
    print('wrote', module_icon)


if __name__ == '__main__':
    main()
