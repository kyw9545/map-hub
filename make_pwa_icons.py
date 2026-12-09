#!/usr/bin/env python3
"""PWA 아이콘 생성 — 마스터북(honeymoon) / 손실방어 허브(hub).

fuel 아이콘과 같은 방식(둥근 사각 배경 + 심볼)으로 192/512/maskable/180 PNG를 만든다.
4배 슈퍼샘플링 후 축소해 가장자리를 부드럽게 유지한다.
"""
import pathlib
from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(__file__).parent / "icons"
OUT.mkdir(exist_ok=True)
SS = 4  # supersampling


def canvas(size, bg):
    img = Image.new("RGB", (size * SS, size * SS), bg)
    d = ImageDraw.Draw(img)
    # 둥근 사각 모서리 (일반 아이콘용) — maskable은 정사각 풀블리드
    return img, d


def rounded_mask(size, radius_ratio=0.22):
    m = Image.new("L", (size * SS, size * SS), 0)
    dm = ImageDraw.Draw(m)
    dm.rounded_rectangle([0, 0, size * SS - 1, size * SS - 1],
                         radius=int(size * SS * radius_ratio), fill=255)
    return m


def rings(size, scale):
    """마스터북: 겹친 두 개의 얇은 링 (다크그린 + 골드)."""
    bg = "#FAF6EE"
    img, d = canvas(size, bg)
    S = size * SS
    c = S / 2
    r = S * 0.215 * scale
    gap = r * 1.05
    w = max(2, int(S * 0.030 * scale))
    d.ellipse([c - gap - r, c - r, c - gap + r, c + r], outline="#1B231F", width=w)
    d.ellipse([c + gap - r, c + r - 2 * r, c + gap + r, c + r], outline="#B08A3E", width=w)
    # 작은 골드 다이아몬드 포인트 (위 가운데)
    t = S * 0.030 * scale
    top = c - r * 1.72
    d.polygon([(c, top - t), (c + t, top), (c, top + t), (c - t, top)], fill="#B08A3E")
    return img, rounded_mask(size)


def shield_won(size, scale):
    """허브: 방패 테두리 안의 ₩ (다크그린)."""
    bg = "#F6F1E7"
    img, d = canvas(size, bg)
    S = size * SS
    c = S / 2
    h = S * 0.60 * scale
    w = h * 0.80          # 방패 너비
    top = c - h / 2
    bot = c + h / 2
    half = w / 2
    stroke = max(2, int(S * 0.030 * scale))
    col = "#264E36"
    # 방패 외곽 (위 평평, 옆면 수직 후 아래로 모임)
    pts = [
        (c - half, top),
        (c + half, top),
        (c + half, top + h * 0.52),
        (c + half * 0.62, bot - h * 0.16),
        (c, bot),
        (c - half * 0.62, bot - h * 0.16),
        (c - half, top + h * 0.52),
    ]
    d.line(pts + [pts[0]], fill=col, width=stroke, joint="curve")

    # ₩ 글리프 (Noto Sans CJK) — 없으면 선으로 직접 그림
    glyph = "₩"
    try:
        font = ImageFont.truetype(
            "/workspace/.local/share/fonts/NotoSansCJK-Regular.ttc",
            int(h * 0.52), index=0)
        bb = d.textbbox((0, 0), glyph, font=font)
        gw, gh = bb[2] - bb[0], bb[3] - bb[1]
        d.text((c - gw / 2 - bb[0], c - gh / 2 - bb[1] + h * 0.01),
               glyph, font=font, fill=col)
    except Exception:
        won_w, won_h = w * 0.54, h * 0.30
        wx0, wy0 = c - won_w / 2, c - won_h / 2 - h * 0.02
        pts2 = won_w / 4
        lw = max(2, int(S * 0.030 * scale))
        d.line([(wx0, wy0), (wx0 + pts2, wy0 + won_h), (c, wy0 + won_h * 0.40),
                (wx0 + 3 * pts2, wy0 + won_h), (wx0 + 4 * pts2, wy0)],
               fill=col, width=lw, joint="curve")
        for y in (wy0 + won_h * 0.55,):
            d.line([(wx0 - won_w * 0.04, y), (wx0 + won_w * 1.04, y)], fill=col, width=lw)
    return img, rounded_mask(size)
    return img, rounded_mask(size)


def save(img, mask, size, name, maskable=False):
    img = img.resize((size, size), Image.LANCZOS)
    if maskable:
        img.save(OUT / name, "PNG")
    else:
        m = mask.resize((size, size), Image.LANCZOS)
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        out.paste(img, (0, 0), m)
        out.save(OUT / name, "PNG")
    print(name, (OUT / name).stat().st_size)


for size in (180, 192, 512):
    img, m = rings(size, 1.0)
    save(img, m, size, f"honeymoon-{size}.png")
img, m = rings(512, 0.86)   # maskable: 안전영역 안쪽으로
save(img, None, 512, "honeymoon-maskable-512.png", maskable=True)

for size in (180, 192, 512):
    img, m = shield_won(size, 1.0)
    save(img, m, size, f"hub-{size}.png")
img, m = shield_won(512, 0.84)
save(img, None, 512, "hub-maskable-512.png", maskable=True)
