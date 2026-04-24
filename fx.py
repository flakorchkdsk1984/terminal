"""
fx.py — CRT and 8-bit visual effects for Terminal Corrupta.
Window: 816×480  (CELL_W=12, CELL_H=20, COLS=68, ROWS=24)
All functions operate on pygame Surfaces; no pygame.display calls here.
"""

import math
import random
import pygame

# ─────────────────────────────────────────────────
#  Expanded NES-style palette
# ─────────────────────────────────────────────────
RETRO_COLORS = {
    'sky':      ( 20,  20,  40),
    'ground':   ( 60, 140,  60),
    'platform': ( 80, 160,  80),
    'shadow':   ( 40,  80,  40),
    'player':   ( 80, 220, 220),
    'enemy':    (220,  80,  80),
    'boss':     (220,  80, 220),
    'bullet':   (255, 220,  50),
    'cloud':    (180, 180, 220),
    'ui_bg':    ( 20,  20,  60),
    'ui_text':  (200, 200, 200),
}

# ─────────────────────────────────────────────────
#  3×5 pixel font  (digits + common letters)
#  Each char: list of 5 rows, each row a 3-bit mask (MSB = left pixel)
# ─────────────────────────────────────────────────
_FONT3x5 = {
    '0': [0b111, 0b101, 0b101, 0b101, 0b111],
    '1': [0b010, 0b110, 0b010, 0b010, 0b111],
    '2': [0b111, 0b001, 0b111, 0b100, 0b111],
    '3': [0b111, 0b001, 0b111, 0b001, 0b111],
    '4': [0b101, 0b101, 0b111, 0b001, 0b001],
    '5': [0b111, 0b100, 0b111, 0b001, 0b111],
    '6': [0b111, 0b100, 0b111, 0b101, 0b111],
    '7': [0b111, 0b001, 0b001, 0b001, 0b001],
    '8': [0b111, 0b101, 0b111, 0b101, 0b111],
    '9': [0b111, 0b101, 0b111, 0b001, 0b111],
    'A': [0b010, 0b101, 0b111, 0b101, 0b101],
    'B': [0b110, 0b101, 0b110, 0b101, 0b110],
    'C': [0b111, 0b100, 0b100, 0b100, 0b111],
    'D': [0b110, 0b101, 0b101, 0b101, 0b110],
    'E': [0b111, 0b100, 0b111, 0b100, 0b111],
    'F': [0b111, 0b100, 0b111, 0b100, 0b100],
    'G': [0b111, 0b100, 0b101, 0b101, 0b111],
    'H': [0b101, 0b101, 0b111, 0b101, 0b101],
    'I': [0b111, 0b010, 0b010, 0b010, 0b111],
    'J': [0b001, 0b001, 0b001, 0b101, 0b111],
    'K': [0b101, 0b101, 0b110, 0b101, 0b101],
    'L': [0b100, 0b100, 0b100, 0b100, 0b111],
    'M': [0b101, 0b111, 0b101, 0b101, 0b101],
    'N': [0b101, 0b111, 0b111, 0b101, 0b101],
    'O': [0b111, 0b101, 0b101, 0b101, 0b111],
    'P': [0b111, 0b101, 0b111, 0b100, 0b100],
    'Q': [0b111, 0b101, 0b101, 0b111, 0b001],
    'R': [0b110, 0b101, 0b110, 0b101, 0b101],
    'S': [0b111, 0b100, 0b111, 0b001, 0b111],
    'T': [0b111, 0b010, 0b010, 0b010, 0b010],
    'U': [0b101, 0b101, 0b101, 0b101, 0b111],
    'V': [0b101, 0b101, 0b101, 0b010, 0b010],
    'W': [0b101, 0b101, 0b101, 0b111, 0b101],
    'X': [0b101, 0b101, 0b010, 0b101, 0b101],
    'Y': [0b101, 0b101, 0b010, 0b010, 0b010],
    'Z': [0b111, 0b001, 0b010, 0b100, 0b111],
    '/': [0b001, 0b001, 0b010, 0b100, 0b100],
    ':': [0b000, 0b010, 0b000, 0b010, 0b000],
    '-': [0b000, 0b000, 0b111, 0b000, 0b000],
    ' ': [0b000, 0b000, 0b000, 0b000, 0b000],
    '!': [0b010, 0b010, 0b010, 0b000, 0b010],
    '%': [0b101, 0b001, 0b010, 0b100, 0b101],
    '+': [0b000, 0b010, 0b111, 0b010, 0b000],
}

# Fallback pygame font (created lazily so pygame doesn't need to be init'd at import)
_fallback_font = None


def _get_fallback_font():
    global _fallback_font
    if _fallback_font is None:
        try:
            _fallback_font = pygame.font.SysFont('courier', 14, bold=True)
        except Exception:
            _fallback_font = pygame.font.Font(None, 16)
    return _fallback_font


# ─────────────────────────────────────────────────
#  1. Scanlines
# ─────────────────────────────────────────────────
def apply_scanlines(surface):
    """Draw semi-transparent dark horizontal lines every 2 pixels (alpha ~50)."""
    w = surface.get_width()
    h = surface.get_height()
    line = pygame.Surface((w, 1), pygame.SRCALPHA)
    line.fill((0, 0, 0, 50))
    for y in range(0, h, 2):
        surface.blit(line, (0, y))
    return surface


# ─────────────────────────────────────────────────
#  2. Glow
# ─────────────────────────────────────────────────
def apply_glow(surface, color, intensity=0.4):
    """
    Fake glow: blit a dim version of bright pixels in `color` at ±1 pixel
    offsets (3×3 neighbourhood) behind the original content.
    Returns a new surface with glow applied.
    """
    w, h = surface.get_width(), surface.get_height()
    glow_surf = pygame.Surface((w, h), pygame.SRCALPHA)
    glow_surf.fill((0, 0, 0, 0))

    # Dim copy of the source
    dim = pygame.Surface((w, h), pygame.SRCALPHA)
    dim.blit(surface, (0, 0))
    # Tint toward `color` and reduce alpha
    tint = pygame.Surface((w, h), pygame.SRCALPHA)
    tint.fill((*color, int(255 * intensity)))
    dim.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            glow_surf.blit(dim, (dx, dy))

    result = pygame.Surface((w, h), pygame.SRCALPHA)
    result.blit(glow_surf, (0, 0))
    result.blit(surface, (0, 0))
    return result


# ─────────────────────────────────────────────────
#  3. Screen flash
# ─────────────────────────────────────────────────
def screen_flash(surface, color, alpha):
    """Overlay a full-screen color flash (damage, pickup, etc). alpha 0-255."""
    w, h = surface.get_width(), surface.get_height()
    flash = pygame.Surface((w, h), pygame.SRCALPHA)
    flash.fill((*color[:3], max(0, min(255, alpha))))
    surface.blit(flash, (0, 0))
    return surface


# ─────────────────────────────────────────────────
#  4. Pixel text
# ─────────────────────────────────────────────────
def draw_pixel_text(surface, text, px, py, color, scale=2):
    """
    Draw text using the built-in 3×5 pixel font.
    Fallback to pygame font for characters not in the dict.
    """
    cursor_x = px
    for ch in str(text).upper():
        if ch in _FONT3x5:
            rows = _FONT3x5[ch]
            for row_idx, row_bits in enumerate(rows):
                for col_idx in range(3):
                    if row_bits & (1 << (2 - col_idx)):
                        rect = pygame.Rect(
                            cursor_x + col_idx * scale,
                            py + row_idx * scale,
                            scale, scale
                        )
                        pygame.draw.rect(surface, color, rect)
            cursor_x += (3 + 1) * scale  # 3 wide + 1 gap
        else:
            font = _get_fallback_font()
            glyph = font.render(ch, True, color)
            surface.blit(glyph, (cursor_x, py))
            cursor_x += glyph.get_width() + scale


# ─────────────────────────────────────────────────
#  5. Retro border
# ─────────────────────────────────────────────────
def draw_retro_border(surface, rect, color, thickness=2):
    """Draw a chunky NES-style border around rect. Corners are solid squares."""
    x, y, w, h = rect
    # Top / bottom bars
    pygame.draw.rect(surface, color, (x, y, w, thickness))
    pygame.draw.rect(surface, color, (x, y + h - thickness, w, thickness))
    # Left / right bars
    pygame.draw.rect(surface, color, (x, y, thickness, h))
    pygame.draw.rect(surface, color, (x + w - thickness, y, thickness, h))
    # Solid corner squares (already covered by above, but explicit for chunky look)
    corner = thickness * 2
    for cx, cy in [(x, y), (x + w - corner, y),
                   (x, y + h - corner), (x + w - corner, y + h - corner)]:
        pygame.draw.rect(surface, color, (cx, cy, corner, corner))


# ─────────────────────────────────────────────────
#  6. Health bar
# ─────────────────────────────────────────────────
def draw_health_bar(surface, px, py, current, maximum, width, color):
    """Draw a chunky pixel health bar with dark background, fill, and border."""
    height = 10
    border = 2
    # Dark background
    pygame.draw.rect(surface, (20, 20, 20), (px, py, width, height))
    # Filled portion
    if maximum > 0:
        fill_w = max(0, int(width * current / maximum))
        if fill_w > 0:
            pygame.draw.rect(surface, color, (px, py, fill_w, height))
    # Border
    draw_retro_border(surface, (px, py, width, height), (160, 160, 160), border)


# ─────────────────────────────────────────────────
#  7. Particle system
# ─────────────────────────────────────────────────
class ParticleSystem:
    def __init__(self):
        self._particles = []

    def add_explosion(self, px, py, color):
        """Spawn ~12 particles bursting outward from (px, py)."""
        for _ in range(12):
            angle = random.uniform(0, math.tau)
            speed = random.uniform(1.5, 5.0)
            life  = random.randint(18, 35)
            self._particles.append({
                'x': float(px), 'y': float(py),
                'vx': math.cos(angle) * speed,
                'vy': math.sin(angle) * speed,
                'life': life, 'max_life': life,
                'color': color,
                'size': random.randint(2, 4),
            })

    def add_dust(self, px, py):
        """Small landing dust puff."""
        for _ in range(5):
            angle = random.uniform(math.pi, math.tau)  # upward spread
            speed = random.uniform(0.5, 2.0)
            life  = random.randint(8, 16)
            self._particles.append({
                'x': float(px), 'y': float(py),
                'vx': math.cos(angle) * speed,
                'vy': math.sin(angle) * speed * 0.5,
                'life': life, 'max_life': life,
                'color': (160, 160, 120),
                'size': 2,
            })

    def update_and_draw(self, surface):
        """Move and draw all particles; remove dead ones."""
        alive = []
        for p in self._particles:
            p['x']  += p['vx']
            p['y']  += p['vy']
            p['vy'] += 0.15          # gravity
            p['life'] -= 1
            if p['life'] <= 0:
                continue
            # Fade alpha by remaining life
            ratio = p['life'] / p['max_life']
            r, g, b = p['color']
            fade_color = (int(r * ratio), int(g * ratio), int(b * ratio))
            size = max(1, int(p['size'] * ratio))
            pygame.draw.rect(
                surface, fade_color,
                (int(p['x']), int(p['y']), size, size)
            )
            alive.append(p)
        self._particles = alive


# ─────────────────────────────────────────────────
#  8. CRT effect
# ─────────────────────────────────────────────────
class CRTEffect:
    def __init__(self, surface_size):
        self._size = surface_size
        self._vignette = self._build_vignette(surface_size)
        # Pre-built scanline strip
        w = surface_size[0]
        self._scanline = pygame.Surface((w, 1), pygame.SRCALPHA)
        self._scanline.fill((0, 0, 0, 50))

    @staticmethod
    def _build_vignette(size):
        """Approximate radial vignette with concentric dark rects."""
        w, h = size
        vig = pygame.Surface((w, h), pygame.SRCALPHA)
        vig.fill((0, 0, 0, 0))
        steps = 24
        for i in range(steps, 0, -1):
            ratio   = i / steps
            margin  = int(min(w, h) * 0.5 * (1.0 - ratio))
            alpha   = int(160 * (1.0 - ratio) ** 2)
            r = pygame.Rect(margin, margin, w - 2 * margin, h - 2 * margin)
            # Draw border only (hollow rect) so centre stays clear
            border_surf = pygame.Surface((r.width, r.height), pygame.SRCALPHA)
            border_surf.fill((0, 0, 0, 0))
            edge = max(1, int(min(w, h) * 0.02))
            border_surf.fill((0, 0, 0, alpha), (0, 0, r.width, edge))
            border_surf.fill((0, 0, 0, alpha), (0, r.height - edge, r.width, edge))
            border_surf.fill((0, 0, 0, alpha), (0, 0, edge, r.height))
            border_surf.fill((0, 0, 0, alpha), (r.width - edge, 0, edge, r.height))
            vig.blit(border_surf, (r.x, r.y))
        return vig

    def apply(self, surface):
        """Apply scanlines + vignette to surface in-place."""
        w, h = self._size
        for y in range(0, h, 2):
            surface.blit(self._scanline, (0, y))
        surface.blit(self._vignette, (0, 0))
        return surface
