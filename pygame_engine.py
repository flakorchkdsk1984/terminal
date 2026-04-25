"""
pygame_engine.py — pygame drop-in replacement for curses stdscr.
Provides a Screen class with the same API as curses stdscr so juego.py
needs minimal changes, plus module-level curses constants/functions.
"""

import sys
import curses as _real_curses

import pygame

# ─────────────────────────────────────────────────
#  Layout constants
# ─────────────────────────────────────────────────
CELL_W  = 12
CELL_H  = 20
COLS    = 68
ROWS    = 24
WIN_W   = CELL_W * COLS   # 816
WIN_H   = CELL_H * ROWS   # 480
FPS_CAP = 30

# ─────────────────────────────────────────────────
#  Color palette  (pair index → RGB)
# ─────────────────────────────────────────────────
PALETTE = {
    0: (200, 200, 200),   # default white
    1: (255,  60,  60),   # RED — recarga/daño
    2: (220, 220, 255),   # WHITE — nubes
    3: ( 80, 220, 220),   # CYAN — jugador normal
    4: (255, 220,  50),   # YELLOW — salto/efectos
    5: ( 80, 200,  80),   # GREEN — plataformas
    6: (220,  80, 220),   # MAGENTA — jefes/mensajes
    7: (255,  40,  40),   # RED bright — enemigos
    8: ( 60,  60,  80),   # DARK — sombras/fondo
}

_BG_COLOR = (16, 16, 22)

def set_bg_color(r, g, b):
    global _BG_COLOR
    _BG_COLOR = (r, g, b)

# ─────────────────────────────────────────────────
#  Curses-compatible constants (module-level)
# ─────────────────────────────────────────────────
A_BOLD   = 1
A_BLINK  = 2
A_NORMAL = 0

KEY_UP    = _real_curses.KEY_UP
KEY_DOWN  = _real_curses.KEY_DOWN
KEY_LEFT  = _real_curses.KEY_LEFT
KEY_RIGHT = _real_curses.KEY_RIGHT

COLOR_BLACK   = 0
COLOR_RED     = 1
COLOR_GREEN   = 2
COLOR_YELLOW  = 3
COLOR_BLUE    = 4
COLOR_MAGENTA = 5
COLOR_CYAN    = 6
COLOR_WHITE   = 7

COLORS = 256
ERR    = -1
OK     = 0


def color_pair(n):
    """Encode pair number in high byte, matching curses.color_pair behaviour."""
    return n << 8


def init_pair(n, fg, bg):
    """No-op: colors are fixed in PALETTE."""
    pass


def start_color():
    pass


def use_default_colors():
    pass


def curs_set(n):
    pass


# ─────────────────────────────────────────────────
#  Key mapping
# ─────────────────────────────────────────────────
KEY_MAP = {
    pygame.K_UP:     _real_curses.KEY_UP,
    pygame.K_DOWN:   _real_curses.KEY_DOWN,
    pygame.K_LEFT:   _real_curses.KEY_LEFT,
    pygame.K_RIGHT:  _real_curses.KEY_RIGHT,
    pygame.K_SPACE:  ord(' '),
    pygame.K_q:      ord('q'),
    pygame.K_z:      ord('z'),
    pygame.K_x:      ord('x'),
    pygame.K_f:      ord('f'),
    pygame.K_s:      ord('s'),
    pygame.K_RETURN: ord('\n'),
    pygame.K_ESCAPE: 27,
}


# ─────────────────────────────────────────────────
#  Screen class
# ─────────────────────────────────────────────────
class Screen:
    def __init__(self):
        pygame.init()
        self._screen = pygame.display.set_mode((WIN_W, WIN_H))
        pygame.display.set_caption("Terminal Corrupta v0.3-beta — 8bit")

        # Font: prefer monospace bitmap-style
        try:
            self._font = pygame.font.SysFont('courier', 18, bold=True)
        except Exception:
            self._font = pygame.font.Font(None, 20)

        self._clock      = pygame.time.Clock()
        self._frame      = 0
        self._key_queue  = []

        # Pre-build a scanline surface for refresh()
        self._scanline   = pygame.Surface((WIN_W, 1), pygame.SRCALPHA)
        self._scanline.fill((0, 0, 0, 40))

        self.clear()

    # ------------------------------------------------------------------
    def addstr(self, y, x, text, attr=0):
        pair   = (attr >> 8) & 0xFF
        bright = bool(attr & A_BOLD)
        blink  = bool(attr & A_BLINK)

        # If blinking, hide every other 15-frame window
        if blink and (self._frame // 15) % 2 == 1:
            return

        color = PALETTE.get(pair, PALETTE[0])
        if bright:
            color = tuple(min(255, int(c * 1.3)) for c in color)

        for i, ch in enumerate(text):
            cx = x + i
            if cx >= COLS or y >= ROWS or cx < 0 or y < 0:
                continue
            px = cx * CELL_W
            py = y  * CELL_H

            # Dark background cell
            bg_rect = pygame.Rect(px, py, CELL_W, CELL_H)
            pygame.draw.rect(self._screen, _BG_COLOR, bg_rect)

            # Character
            if ch != ' ':
                surf = self._font.render(ch, True, color)
                # Centre glyph inside cell
                gx = px + (CELL_W - surf.get_width())  // 2
                gy = py + (CELL_H - surf.get_height()) // 2
                self._screen.blit(surf, (gx, gy))

    # ------------------------------------------------------------------
    def addch(self, y, x, ch, attr=0):
        self.addstr(y, x, str(ch), attr)

    # ------------------------------------------------------------------
    def clear(self):
        self._screen.fill(_BG_COLOR)

    # ------------------------------------------------------------------
    def refresh(self):
        # CRT scanline effect
        for scan_y in range(0, WIN_H, 2):
            self._screen.blit(self._scanline, (0, scan_y))

        pygame.display.flip()
        self._clock.tick(FPS_CAP)
        self._frame += 1

    # ------------------------------------------------------------------
    def getch(self):
        """Return next key code, or -1.  Also handles QUIT events."""
        # Drain pygame event queue into internal key queue
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
            if event.type == pygame.KEYDOWN:
                if event.key in KEY_MAP:
                    self._key_queue.append(KEY_MAP[event.key])
                elif event.unicode and event.unicode.isprintable():
                    self._key_queue.append(ord(event.unicode))
                else:
                    self._key_queue.append(-1)

        if self._key_queue:
            return self._key_queue.pop(0)
        return -1

    # ------------------------------------------------------------------
    def nodelay(self, flag):
        """No-op: pygame getch() is always non-blocking."""
        pass

    def keypad(self, flag):
        """No-op."""
        pass

    def getmaxyx(self):
        return (ROWS, COLS)


# ─────────────────────────────────────────────────
#  wrapper — mirrors curses.wrapper
# ─────────────────────────────────────────────────
def wrapper(func):
    scr = Screen()
    try:
        func(scr)
    finally:
        pygame.quit()


# ─────────────────────────────────────────────────
#  Quick smoke-test
# ─────────────────────────────────────────────────
if __name__ == '__main__':
    scr = Screen()
    scr.nodelay(True)

    demo_lines = [
        (1, 2,  "Terminal Corrupta v0.3-beta",          color_pair(6) | A_BOLD),
        (3, 2,  "pair 1 RED",                       color_pair(1)),
        (4, 2,  "pair 2 WHITE",                     color_pair(2)),
        (5, 2,  "pair 3 CYAN",                      color_pair(3)),
        (6, 2,  "pair 4 YELLOW",                    color_pair(4)),
        (7, 2,  "pair 5 GREEN",                     color_pair(5)),
        (8, 2,  "pair 6 MAGENTA",                   color_pair(6)),
        (9, 2,  "pair 7 RED bright",                color_pair(7)),
        (10, 2, "pair 8 DARK",                      color_pair(8)),
        (12, 2, "BOLD  example",                    color_pair(3) | A_BOLD),
        (13, 2, "BLINK example (every 15 frames)",  color_pair(4) | A_BLINK),
        (15, 2, "Press Q to quit",                  color_pair(0)),
    ]

    running = True
    while running:
        scr.clear()
        for row in demo_lines:
            scr.addstr(*row)
        scr.refresh()
        key = scr.getch()
        if key in (ord('q'), ord('Q'), 27):
            running = False

    pygame.quit()
