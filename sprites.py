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

    # ── Enemy zombie: humanoid 3-cell tall, arms outstretched ─────────
    'ENEMY_ZOMBIE': [
        # Frame 0: standing, arms forward (30 rows = 3 cells)
        ['.GGGG.',  #  0  head crown
         'GGGGGG',  #  1  head
         'G.GG.G',  #  2  sunken eyes
         'G.GG.G',  #  3
         'GGGGGG',  #  4  jaw
         '.GGGG.',  #  5  chin
         '..GG..',  #  6  neck
         'GGGGGG',  #  7  shoulders
         'GGGGGG',  #  8  upper chest
         'GG..GG',  #  9  arms extending
         'GG..GG',  # 10  arms mid
         'GG..GG',  # 11  arms reach
         '.GGGG.',  # 12  torso
         '..GG..',  # 13  waist
         '.GGGG.',  # 14  hips top
         '.G..G.',  # 15  hips
         '.G..G.',  # 16  upper thighs
         '.G..G.',  # 17
         '.G..G.',  # 18
         '.G..G.',  # 19  knees
         '.G..G.',  # 20
         '.G..G.',  # 21  shins
         '.G..G.',  # 22
         '.G..G.',  # 23
         '.G..G.',  # 24
         '.G..G.',  # 25  ankles
         '.B..B.',  # 26  boot top
         '.B..B.',  # 27  boot
         'BB..BB',  # 28  boot sole
         '......'], # 29
        # Frame 1: lurch forward, arms raised (30 rows)
        ['..GG..',  #  0
         '.GGGG.',  #  1  head
         'GGGGGG',  #  2
         'G.GG.G',  #  3  eyes
         'GGGGGG',  #  4  jaw
         '.GGGG.',  #  5
         '..GG..',  #  6  neck
         'GG..GG',  #  7  arms raised high
         'GG..GG',  #  8
         'GGGGGG',  #  9  shoulders/chest
         'GGGGGG',  # 10
         'GGGGG.',  # 11  lean forward
         '.GGGG.',  # 12
         '..GG..',  # 13  waist
         '.GGGG.',  # 14
         '.G..G.',  # 15
         '.G..G.',  # 16
         '.G..G.',  # 17
         '.G..G.',  # 18
         '.G..G.',  # 19
         '.G..G.',  # 20
         '.G..G.',  # 21
         '.G..G.',  # 22
         '.G..G.',  # 23
         '.G..G.',  # 24
         '.G..G.',  # 25
         '.BB.B.',  # 26  boots stagger
         '.B..B.',  # 27
         'BB..BB',  # 28
         '......'], # 29
    ],

    # ── Enemy block: corrupted code block 3-cell, with face ───────────
    'ENEMY_BLOCK': [
        # Frame 0: solid block with angry face (30 rows)
        ['DDDDDD',  #  0  top cap
         'DWWWWD',  #  1  border
         'DDDDDD',  #  2
         'DD..DD',  #  3  eyes
         'DD..DD',  #  4
         'DDDDDD',  #  5
         'DWWWWD',  #  6  brow line
         'DDDDDD',  #  7
         'DW..WD',  #  8  open mouth
         'DW..WD',  #  9
         'DWWWWD',  # 10  teeth
         'DDDDDD',  # 11
         'DDDDDD',  # 12  body grid
         'DW..WD',  # 13
         'DDDDDD',  # 14
         'DW..WD',  # 15
         'DDDDDD',  # 16
         'DW..WD',  # 17
         'DDDDDD',  # 18
         'DDDDDD',  # 19
         'DW..WD',  # 20
         'DDDDDD',  # 21
         'DW..WD',  # 22
         'DDDDDD',  # 23
         'DDDDDD',  # 24
         'DW..WD',  # 25
         'DDDDDD',  # 26
         'DW..WD',  # 27
         'DWWWWD',  # 28  bottom border
         'DDDDDD'], # 29
        # Frame 1: glitched / cracked (30 rows)
        ['DDDDDD',  #  0
         'WDDDDD',  #  1  glitch top-left
         'DDWDDD',  #  2
         'DD..WD',  #  3  eyes w/ artifact
         'WD..DD',  #  4
         'DDDDDD',  #  5
         'DWWDWD',  #  6  brow glitch
         'DDDWDD',  #  7
         'DW..WD',  #  8
         'DWWWWD',  #  9  cracked mouth
         'DDWWDD',  # 10
         'WDDDDD',  # 11
         'DDDDDD',  # 12
         'DW..DW',  # 13
         'WDDDDD',  # 14
         'DWDDWD',  # 15  grid artifact
         'DDDDDD',  # 16
         'DW..WD',  # 17
         'DDWDDD',  # 18
         'DDDWDD',  # 19
         'DW..WD',  # 20
         'WDDDDD',  # 21
         'DWDDWD',  # 22
         'DDDDDD',  # 23
         'WDDDDD',  # 24
         'DW..WD',  # 25
         'DDWDDD',  # 26
         'DDDWWD',  # 27
         'DWWWWD',  # 28
         'DDDDDD'], # 29
    ],

    # ── Enemy chaser: §MALWARE§ agent with cape/aura, 3-cell ──────────
    'ENEMY_CHASER': [
        # Frame 0: patrol stance (30 rows)
        ['.MMMM.',  #  0  hood top
         'MMMMMM',  #  1  hood
         'MM..MM',  #  2  visor eyes
         'MMMMMM',  #  3
         '.MMMM.',  #  4  face mask
         '..MM..',  #  5  neck
         'MMMMMM',  #  6  cape/shoulders
         'MMMMMM',  #  7  upper torso
         'YM..MY',  #  8  energy accents
         'MMMMMM',  #  9  chest
         'MMMMMM',  # 10
         'YM..MY',  # 11  accent band
         'MMMMMM',  # 12  mid body
         '..MM..',  # 13  waist
         '.MMMM.',  # 14  hips
         '.M..M.',  # 15
         'MM..MM',  # 16  upper legs
         '.M..M.',  # 17
         '.M..M.',  # 18
         '.M..M.',  # 19
         '.M..M.',  # 20  knees
         '.M..M.',  # 21
         '.M..M.',  # 22  shins
         '.M..M.',  # 23
         '.M..M.',  # 24
         '.M..M.',  # 25  ankles
         '.B..B.',  # 26  boot top
         '.B..B.',  # 27  boot
         'BB..BB',  # 28  boot sole
         '......'], # 29
        # Frame 1: lunge, cape flying back (30 rows)
        ['..MM..',  #  0
         '.MMMM.',  #  1
         'MMMMMM',  #  2
         'MM..MM',  #  3  eyes
         'MMMMMM',  #  4
         '..MM..',  #  5  neck
         'MMMMMM',  #  6
         'MMMMMY',  #  7  cape swept back
         'YM..MM',  #  8
         'MMMMMM',  #  9
         'MMMMMM',  # 10
         'YMMMMM',  # 11  cape aura
         '.MMMMM',  # 12
         '..MMMM',  # 13  cape extends
         '.MMMM.',  # 14
         '.M..M.',  # 15  hips
         'MM..MM',  # 16
         '.M..M.',  # 17
         '.M..M.',  # 18
         '.M..M.',  # 19
         '.M..M.',  # 20
         '.M..M.',  # 21
         '.M..M.',  # 22
         '.M..M.',  # 23
         '.M..M.',  # 24
         '.M..M.',  # 25
         '.BB.B.',  # 26  boots stagger
         '.B..B.',  # 27
         'BB..BB',  # 28
         '......'], # 29
    ],

    # ── Enemy bang: giant ! sign, 3-cell, energetic pulsing ───────────
    'ENEMY_BANG': [
        # Frame 0: normal exclamation (30 rows)
        ['..YY..',  #  0  stem top
         '.YYYY.',  #  1
         '..YY..',  #  2
         '..YY..',  #  3
         '..YY..',  #  4
         '..YY..',  #  5
         '..YY..',  #  6
         '..YY..',  #  7
         '..YY..',  #  8
         '..YY..',  #  9
         '..YY..',  # 10
         '..YY..',  # 11
         '..YY..',  # 12
         '..YY..',  # 13
         '..YY..',  # 14
         '..YY..',  # 15
         '..YY..',  # 16
         '..YY..',  # 17
         '..YY..',  # 18  stem bottom
         '......',  # 19  gap
         '......',  # 20
         '..OO..',  # 21  dot top
         '.OOOO.',  # 22
         'OOOOOO',  # 23
         'OOOOOO',  # 24
         '.OOOO.',  # 25
         '..OO..',  # 26  dot bottom
         '......',  # 27
         '......',  # 28
         '......'], # 29
        # Frame 1: flash pulse — wider stem, bright dot (30 rows)
        ['.YYYY.',  #  0  wider pulse top
         'YYYYYY',  #  1
         '.YYYY.',  #  2
         '..YY..',  #  3
         '..YY..',  #  4
         '..YY..',  #  5
         '..YY..',  #  6
         '..YY..',  #  7
         '..YY..',  #  8
         '..YY..',  #  9
         '..YY..',  # 10
         '..YY..',  # 11
         '..YY..',  # 12
         '..YY..',  # 13
         '..YY..',  # 14
         '..YY..',  # 15
         '..YY..',  # 16
         '..YY..',  # 17
         '.YYYY.',  # 18  stem widens at base
         '......',  # 19  gap
         '......',  # 20
         '.OOOO.',  # 21  wider dot
         'OOOOOO',  # 22
         'OOOOOO',  # 23
         'OOOOOO',  # 24
         'OOOOOO',  # 25
         '.OOOO.',  # 26
         '..OO..',  # 27
         '......',  # 28
         '......'], # 29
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
