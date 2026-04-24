"""
sprites.py — 8-bit pixel art sprites for Terminal Corrupta.

Logical grid: 6 cols × 10 rows, each logical pixel = 2×2 physical pixels.
Final surface: 12×20 px (CELL_W × CELL_H).
"""

import pygame

# ─────────────────────────────────────────────────
#  Color palette for sprite grids
# ─────────────────────────────────────────────────
SPRITE_COLORS = {
    '.': None,              # transparent
    'W': (220, 220, 220),   # white
    'C': ( 80, 220, 220),   # cyan
    'Y': (255, 220,  50),   # yellow
    'G': ( 80, 200,  80),   # green
    'R': (255,  60,  60),   # red
    'M': (220,  80, 220),   # magenta
    'D': ( 60,  60,  80),   # dark gray
    'B': ( 20,  20,  20),   # black
    'O': (255, 140,  40),   # orange
}

CELL_W = 12
CELL_H = 20
SCALE  = 2   # each logical pixel → 2×2 physical pixels

SPRITES_AVAILABLE = True

# ─────────────────────────────────────────────────
#  Sprite data: name → list of frames
#  Each frame = list of 10 strings × 6 chars
# ─────────────────────────────────────────────────
SPRITE_DATA = {

    # ── Player walk cycle ──────────────────────────────────────────────
    # Cyan body, white face/skin, black shoes, yellow belt
    'PLAYER_WALK': [
        # Frame 0: arms out, left foot forward
        ['..CC..',
         '.CCCC.',
         '.WWCC.',
         '.CCCC.',
         'WCCCWW',
         '.CCCC.',
         '.YCC..',
         '.C..C.',
         '.B..B.',
         '......'],
        # Frame 1: arms slightly raised, right foot forward
        ['..CC..',
         '.CCCC.',
         '.WWCC.',
         '.CCCC.',
         'CCCCWW',
         '.CCCC.',
         '.YCC..',
         '..CC..',
         '.B..B.',
         '......'],
        # Frame 2: arms down, neutral
        ['..CC..',
         '.CCCC.',
         '.WWCC.',
         '.CCCC.',
         '.CCCW.',
         'WCCCC.',
         '.YCC..',
         '.C..C.',
         '.B..B.',
         '......'],
        # Frame 3: arms out other side, left foot back
        ['..CC..',
         '.CCCC.',
         '.WWCC.',
         '.CCCC.',
         'WWCCC.',
         '.CCCC.',
         '.YCC..',
         '..CC..',
         '.B..B.',
         '......'],
    ],

    # ── Player jump (arms up) ──────────────────────────────────────────
    'PLAYER_JUMP': [
        ['..CC..',
         '.CCCC.',
         '.WWCC.',
         'WCCCWW',
         '.CCCC.',
         '.CCCC.',
         '.YCC..',
         '.CC...',
         '..CC..',
         '......'],
    ],

    # ── Player fall (arms down) ────────────────────────────────────────
    'PLAYER_FALL': [
        ['..CC..',
         '.CCCC.',
         '.WWCC.',
         '.CCCC.',
         '.CCCC.',
         'WCCCWW',
         '.YCC..',
         '...CC.',
         '..CC..',
         '......'],
    ],

    # ── Player land (crouched) ─────────────────────────────────────────
    'PLAYER_LAND': [
        ['......',
         '..CC..',
         '.CCCC.',
         '.WWCC.',
         'WCCCWW',
         '.CCCC.',
         '.YCCYY',
         '.BBBB.',
         '......',
         '......'],
    ],

    # ── Enemy zombie: % shape, greenish, menacing ──────────────────────
    'ENEMY_ZOMBIE': [
        # Frame 0: standing, arms forward
        ['.GGGG.',
         'GG..GG',
         '.GGGG.',
         '..GG..',
         'GGGGGGG'[:6],
         '.GGGG.',
         'G.GG.G',
         'G....G',
         'B....B',
         '......'],
        # Frame 1: lurch forward (arms raised)
        ['.GGGG.',
         'GG..GG',
         '.GGGG.',
         'GGGGG.',
         '.GGGG.',
         '.GGGG.',
         'G.GG.G',
         'G....G',
         '.BB.BB',
         '......'],
    ],

    # ── Enemy block: # shape, grey falling square ──────────────────────
    'ENEMY_BLOCK': [
        # Frame 0: solid block
        ['DDDDDD',
         'D.DD.D',
         'DDDDDD',
         'D.DD.D',
         'DDDDDD',
         'D.DD.D',
         'DDDDDD',
         'D.DD.D',
         'DDDDDD',
         'D.DD.D'],
        # Frame 1: slightly rotated / cracked
        ['WDDDDD',
         'DW.D.D',
         'DDDDDD',
         'D.DW.D',
         'DDDWDD',
         'D.DD.W',
         'DDDDDD',
         'WD.D.D',
         'DDDDDD',
         'D.DD.D'],
    ],

    # ── Enemy chaser: § purple with arrow indicator ────────────────────
    'ENEMY_CHASER': [
        # Frame 0: facing right
        ['.MMMM.',
         'MM..MM',
         '.MMMM.',
         '..MM..',
         'YMMMMM',
         '.MMMM.',
         'M.MM.M',
         'M....M',
         '.BB.BB',
         '......'],
        # Frame 1: lunge
        ['.MMMM.',
         'MM..MM',
         '.MMMM.',
         'MMMMM.',
         'YMMMMM',
         '.MMMM.',
         'MM.M.M',
         'M....M',
         '.BB.BB',
         '......'],
    ],

    # ── Enemy bang: ! bright yellow exclamation ────────────────────────
    'ENEMY_BANG': [
        # Frame 0: normal
        ['..YY..',
         '..YY..',
         '..YY..',
         '..YY..',
         '..YY..',
         '..OO..',
         '......',
         '..YY..',
         '..YY..',
         '......'],
        # Frame 1: flash (bigger)
        ['.YYYY.',
         '.YYYY.',
         '..YY..',
         '..YY..',
         '..YY..',
         '..OO..',
         '......',
         '.YYYY.',
         '.YYYY.',
         '......'],
    ],

    # ── Weapon: f pickup, glowing yellow/orange ────────────────────────
    'WEAPON_F': [
        # Frame 0: glow off
        ['..OO..',
         '.OOOO.',
         'OOOOOO',
         '.OO...',
         '.OOOO.',
         '.OO...',
         '.OO...',
         '.OO...',
         '..OO..',
         '......'],
        # Frame 1: glow on (brighter center)
        ['..YY..',
         '.YYYY.',
         'YYYYYY',
         '.YY...',
         '.YYYY.',
         '.YY...',
         '.YY...',
         '.YY...',
         '..YY..',
         '......'],
    ],

    # ── Bullet: ° small glowing dot ───────────────────────────────────
    'BULLET': [
        # Frame 0
        ['......',
         '......',
         '......',
         '.OYYO.',
         '.YYYY.',
         '.OYYO.',
         '......',
         '......',
         '......',
         '......'],
        # Frame 1: smaller
        ['......',
         '......',
         '......',
         '..YY..',
         '..YY..',
         '..YY..',
         '......',
         '......',
         '......',
         '......'],
    ],

    # ── Platform tile: green/dark 8-bit block ─────────────────────────
    'PLATFORM_TILE': [
        ['GGGGGG',
         'GWWWWG',
         'GW..WG',
         'GW..WG',
         'GW..WG',
         'GW..WG',
         'GW..WG',
         'GW..WG',
         'GWWWWG',
         'DDDDDD'],
    ],

    # ── Cloud tile: white fluffy segment ──────────────────────────────
    'CLOUD_TILE': [
        ['.WWWW.',
         'WWWWWW',
         'WWWWWW',
         'WWWWWW',
         '.WWWW.',
         '......',
         '......',
         '......',
         '......',
         '......'],
    ],
}


# ─────────────────────────────────────────────────
#  Rendering helpers
# ─────────────────────────────────────────────────

def _render_frame(rows):
    """Render a 6×10 pixel grid to a 12×20 Surface (2× nearest-neighbor)."""
    surf = pygame.Surface((CELL_W, CELL_H), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))

    for row_idx, row_str in enumerate(rows):
        for col_idx, char in enumerate(row_str):
            color = SPRITE_COLORS.get(char)
            if color is None:
                continue
            px = col_idx * SCALE
            py = row_idx * SCALE
            pygame.draw.rect(surf, color, (px, py, SCALE, SCALE))

    return surf


def _build_cache():
    cache = {}
    for name, frames in SPRITE_DATA.items():
        cache[name] = [_render_frame(f) for f in frames]
    return cache


# Lazy cache: initialised on first use so we don't require a display at import
_CACHE = {}


def _ensure_cache():
    if not _CACHE:
        _CACHE.update(_build_cache())


# ─────────────────────────────────────────────────
#  Public API
# ─────────────────────────────────────────────────

def get_sprite(name: str, frame: int = 0) -> pygame.Surface:
    """Return the sprite surface for the given name and animation frame."""
    _ensure_cache()
    frames = _CACHE.get(name)
    if frames is None:
        raise KeyError(f"Unknown sprite: {name!r}")
    return frames[frame % len(frames)]


def draw_sprite(surface, name, frame, px, py):
    """Blit sprite at pixel position (px, py) on surface."""
    surf = get_sprite(name, frame)
    surface.blit(surf, (px, py))


def draw_player(surface, state, frame, px, py, color_override=None):
    """Draw player with state: 'walk','jump','fall','land'.

    color_override: if provided, recolour cyan pixels with this RGB tuple
    (used for red-damage flash etc.).
    """
    _STATE_MAP = {
        'walk': 'PLAYER_WALK',
        'jump': 'PLAYER_JUMP',
        'fall': 'PLAYER_FALL',
        'land': 'PLAYER_LAND',
    }
    name = _STATE_MAP.get(state, 'PLAYER_WALK')
    surf = get_sprite(name, frame)

    if color_override is not None:
        # Re-tint: replace cyan pixels with override color
        surf = surf.copy()
        cyan = SPRITE_COLORS['C']
        w, h = surf.get_size()
        for ry in range(h):
            for rx in range(w):
                r, g, b, a = surf.get_at((rx, ry))
                if a > 0 and (r, g, b) == cyan:
                    surf.set_at((rx, ry), (*color_override, a))

    surface.blit(surf, (px, py))
