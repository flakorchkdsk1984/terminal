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
    'S': (220, 180, 120),   # skin
}

CELL_W = 12
CELL_H = 20
PLAYER_H = 40
SCALE  = 2   # each logical pixel → 2×2 physical pixels

SPRITES_AVAILABLE = True

# ─────────────────────────────────────────────────
#  Sprite data: name → list of frames
#  Each frame = list of 10 strings × 6 chars
# ─────────────────────────────────────────────────
SPRITE_DATA = {

    # ── Player walk cycle (20 rows = 40px tall humanoid) ──────────────
    'PLAYER_WALK': [
        # Frame 0: neutral stance
        ['..WW..',   # 0  hair top
         '.WWWW.',   # 1  hair
         '.SSSS.',   # 2  face
         '.S..S.',   # 3  eyes
         '.SSSS.',   # 4  chin
         '.CCCC.',   # 5  neck
         'CCCCCC',   # 6  shoulders
         'WCCC.W',   # 7  fists at sides
         '.CCCC.',   # 8  torso
         '.YYYY.',   # 9  belt
         '.CCCC.',   # 10 hips
         '.C..C.',   # 11 upper legs
         '.C..C.',   # 12
         '.C..C.',   # 13
         '.C..C.',   # 14
         '.C..C.',   # 15
         '.C..C.',   # 16 ankles
         '.B..B.',   # 17 boot top
         '.B..B.',   # 18 boot
         'BB..BB'],  # 19 boot sole
        # Frame 1: left foot forward, right arm forward
        ['..WW..',
         '.WWWW.',
         '.SSSS.',
         '.S..S.',
         '.SSSS.',
         '.CCCC.',
         'CCCCCC',
         '.CCCWW',   # right arm extends
         '.CCCC.',
         '.YYYY.',
         '.CCCC.',
         'BC....',   # left leg strides forward
         'BC..C.',
         '.C..C.',
         '.C..CB',   # right leg bends back
         '.C..CB',
         '.C..B.',
         'BB..B.',
         '....B.',
         '....BB'],
        # Frame 2: feet crossing
        ['..WW..',
         '.WWWW.',
         '.SSSS.',
         '.S..S.',
         '.SSSS.',
         '.CCCC.',
         'CCCCCC',
         'WCCC.W',
         '.CCCC.',
         '.YYYY.',
         '.CCCC.',
         '.CC.C.',
         '.CC.C.',
         '.CC.C.',
         '.C.CC.',
         '.C.CC.',
         '.C.CC.',
         '.B..B.',
         '.B..B.',
         'BB..BB'],
        # Frame 3: right foot forward, left arm forward
        ['..WW..',
         '.WWWW.',
         '.SSSS.',
         '.S..S.',
         '.SSSS.',
         '.CCCC.',
         'CCCCCC',
         'WWCCC.',   # left arm extends
         '.CCCC.',
         '.YYYY.',
         '.CCCC.',
         '....CB',   # right leg strides forward
         '.C..CB',
         '.C..C.',
         'BC..C.',   # left leg bends back
         'BC..C.',
         'B...C.',
         '.B..BB',
         '.B....',
         'BB....'],
    ],

    # ── Player jump (arms up) ──────────────────────────────────────────
    'PLAYER_JUMP': [
        ['..WW..',
         '.WWWW.',
         '.SSSS.',
         '.S..S.',
         '.SSSS.',
         '.CCCC.',
         'CCCCCC',
         'WCCCCW',   # arms raised
         'WCCCCY',
         '.YYYY.',
         '.CCCC.',
         '.CC.C.',   # legs tucked
         '.CCC..',
         '..CCC.',
         '.C.CC.',
         '.C..C.',
         '.B..B.',
         '.B..B.',
         '..BB..',   # feet together mid-air
         '..BB..'],
    ],

    # ── Player fall (arms out wide) ────────────────────────────────────
    'PLAYER_FALL': [
        ['..WW..',
         '.WWWW.',
         '.SSSS.',
         '.S..S.',
         '.SSSS.',
         '.CCCC.',
         'CCCCCC',
         '.CCCC.',
         'WCCCWW',   # arms wide
         '.YYYY.',
         '.CCCC.',
         '.C..C.',
         '.C..C.',
         '.C..C.',
         '..CC..',   # legs splayed
         '..CC..',
         'B....B',
         'B....B',
         'B....B',
         'BB..BB'],
    ],

    # ── Player land (crouched) ─────────────────────────────────────────
    'PLAYER_LAND': [
        ['......',
         '..WW..',
         '.WWWW.',
         '.SSSS.',
         '.S..S.',
         '.CCCC.',
         'CCCCCC',
         'WCCCWW',   # arms wide for balance
         '.YYYY.',
         '.CCCC.',
         '.CCCC.',
         'CC..CC',   # legs crouched wide
         'CC..CC',
         'BB..BB',   # boots on ground
         'BB..BB',
         '......',
         '......',
         '......',
         '......',
         '......'],
    ],

    # ── Player run (4 frames, lean forward) ───────────────────────────
    'PLAYER_RUN': [
        # Frame 0: lean, left stride
        ['.WW...',
         'WWWW..',
         'SSSS..',
         'S..S..',
         'SSSS..',
         '.CCCC.',
         '.CCCCC',
         '.CCCCW',   # right arm back
         'WCCCC.',   # left arm forward
         '.YYYY.',
         '.CCCC.',
         'BC....',
         'BC..C.',
         '.C..C.',
         '.C..CB',
         '.C..CB',
         '.C..B.',
         'BB..B.',
         '....B.',
         '....BB'],
        # Frame 1: lean, crossing
        ['.WW...',
         'WWWW..',
         'SSSS..',
         'S..S..',
         'SSSS..',
         '.CCCC.',
         '.CCCCC',
         'WCCCC.',
         '.CCCCW',
         '.YYYY.',
         '.CCCC.',
         '.CC.C.',
         '.CC.C.',
         '.CCCC.',
         '.C.CC.',
         '.C.CC.',
         '.C.CC.',
         '.B..B.',
         '.B..B.',
         'BB..BB'],
        # Frame 2: lean, right stride
        ['.WW...',
         'WWWW..',
         'SSSS..',
         'S..S..',
         'SSSS..',
         '.CCCC.',
         '.CCCCC',
         'WCCCCC',
         '.CCCCW',
         '.YYYY.',
         '.CCCC.',
         '....CB',
         '.C..CB',
         '.C..C.',
         'BC..C.',
         'BC..C.',
         'B...C.',
         '.B..BB',
         '.B....',
         'BB....'],
        # Frame 3: lean, crossing other way
        ['.WW...',
         'WWWW..',
         'SSSS..',
         'S..S..',
         'SSSS..',
         '.CCCC.',
         '.CCCCC',
         '.CCCCW',
         'WCCCC.',
         '.YYYY.',
         '.CCCC.',
         '.C.CC.',
         '.C.CC.',
         '.CCCC.',
         '.CC.C.',
         '.CC.C.',
         '.CC.C.',
         '.B..B.',
         '.B..B.',
         'BB..BB'],
    ],

    # ── Player fight (3 frames: windup, punch, recoil) ─────────────────
    'PLAYER_FIGHT': [
        # Frame 0: wind-up, fists raised
        ['..WW..',
         '.WWWW.',
         '.SSSS.',
         '.S..S.',
         '.SSSS.',
         '.CCCC.',
         'CCCCCC',
         'WWCCCW',   # both fists raised
         '.CCCC.',
         '.YYYY.',
         '.CCCC.',
         '.C..C.',
         '.C..C.',
         '.C..C.',
         '.C..C.',
         '.C..C.',
         '.C..C.',
         '.B..B.',
         '.B..B.',
         'BB..BB'],
        # Frame 1: right arm fully extended (punch!)
        ['..WW..',
         '.WWWW.',
         '.SSSS.',
         '.S..S.',
         '.SSSS.',
         '.CCCC.',
         'CCCCCC',
         '.CCCRR',   # red fist extends right
         '.CCCC.',
         '.YYYY.',
         '.CCCC.',
         '.C..C.',
         '.C..C.',
         '.C..C.',
         '.C..C.',
         '.C..C.',
         '.C..C.',
         '.B..B.',
         '.B..B.',
         'BB..BB'],
        # Frame 2: recoil
        ['..WW..',
         '.WWWW.',
         '.SSSS.',
         '.S..S.',
         '.SSSS.',
         '.CCCC.',
         'CCCCCC',
         '.CCCWR',   # arm pulling back
         '.CCCC.',
         '.YYYY.',
         '.CCCC.',
         '.C..C.',
         '.C..C.',
         '.C..C.',
         '.C..C.',
         '.C..C.',
         '.C..C.',
         '.B..B.',
         '.B..B.',
         'BB..BB'],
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
    """Render a 6×N pixel grid to a 12×(N*2) Surface (2× nearest-neighbor)."""
    h = len(rows) * SCALE
    surf = pygame.Surface((CELL_W, h), pygame.SRCALPHA)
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
    """Draw player with state: 'walk','run','fight','jump','fall','land'.

    color_override: if provided, recolour cyan pixels with this RGB tuple
    (used for red-damage flash etc.).
    """
    _STATE_MAP = {
        'walk':  'PLAYER_WALK',
        'run':   'PLAYER_RUN',
        'fight': 'PLAYER_FIGHT',
        'jump':  'PLAYER_JUMP',
        'fall':  'PLAYER_FALL',
        'land':  'PLAYER_LAND',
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
