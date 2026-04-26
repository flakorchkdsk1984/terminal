"""
╔══════════════════════════════════════════════════╗
║         TERMINAL CORRUPTA  v0.1-alfa                  ║
║         by chkdsk                                ║
╚══════════════════════════════════════════════════╝
"""
import pygame_engine as curses   # curses mock
import time, os, sys, random, math
import pygame
import sprites as SPR
import fx
from musica_midi import MusicaFondo

def _asset(nombre):
    """Resuelve la ruta de un asset tanto en dev como dentro del .exe de PyInstaller."""
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, nombre)

# ─────────────────────────────────────────────────
#  CONSTANTES GLOBALES
# ─────────────────────────────────────────────────
ANCHO        = 68
CELL_W, CELL_H = 12, 20
ALTO         = 22
GRAVEDAD     = 0.28
FUERZA_SALTO = -2.5
TECHO        = 2
RECARGA_MAX  = 120
FPS          = 0.033          # ~30 fps

CAM_VEL_N1  = 0.35            # scroll speed level 1
CAM_VEL_N2  = 0.55            # scroll speed level 2 (faster)
WORLD_W     = 300             # world width in chars
BALA_VEL    = 4.0             # bullet speed
BALA_TICKS      = 20              # bullet lifetime ticks
EXPLOSION_RADIO = 4               # radio de daño al jugador (celdas)

NUBE_FORMA  = ['  .--. ', ' (    )', "  '--' "]
NUBE_W, NUBE_H = 7, 3

WALK_CHARS  = ['/', '|', '\\', '|']
EXPLODE_SEQ = ['*', '\xb0', 'o', '*', '\xb0', '.', ' ']

PARTICULAS_SALTO = ['.', '`', "'"]
PARTICULAS_ATER  = ['_', '.', '`']

# ─────────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────────
def char_salto(vy, vx):
    if vy < -1.8: return '\u2197' if vx > 0 else ('\u2196' if vx < 0 else '\u2191')
    if vy < -0.5: return '~'
    if abs(vy) < 0.5: return '\xaf'
    if vy < 1.5: return '~'
    return '\u2198' if vx > 0 else ('\u2199' if vx < 0 else '\u2193')

def gen_nubes(n, vel):
    return [{'wx': float(random.randint(0, WORLD_W - 1)),
             'y': random.randint(TECHO, 6), 'vel': vel} for _ in range(n)]

def en_nube(wx, y, nubes):
    ix, iy = int(round(wx)), int(round(y))
    for n in nubes:
        nx = int(n['wx'])
        for dy in range(NUBE_H):
            if iy == n['y'] + dy and nx <= ix < nx + NUBE_W:
                return True
    return False

def plat_col(py_prev, py_cur, px, plats):
    for x1, x2, py in plats:
        if x1 <= int(px) < x2 and round(py_prev) <= py <= round(py_cur):
            return float(py)
    return None

def safestr(stdscr, y, x, txt, attr=0):
    try: stdscr.addstr(int(y), int(x), txt, attr)
    except: pass

def safech(stdscr, y, x, ch, attr=0):
    try: stdscr.addch(int(y), int(x), ch, attr)
    except: pass

# ─────────────────────────────────────────────────
#  SISTEMA DE PARTICULAS
# ─────────────────────────────────────────────────
class Particula:
    def __init__(self, x, y, ch, vx, vy, vida, color=4):
        self.x, self.y = float(x), float(y)
        self.ch = ch
        self.vx, self.vy = vx, vy
        self.vida = vida
        self.vida_max = vida
        self.color = color

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vida -= 1
        return self.vida > 0

    def draw(self, stdscr):
        safech(stdscr, int(self.y), int(self.x), self.ch,
               curses.color_pair(self.color))

def explosion(x, y, color=7):
    """Genera particulas de explosion en estrella."""
    parts = []
    chars_exp = ['*', '\xb0', 'o', '+', '.', '`', '*', '\xb0']
    for i, ch in enumerate(chars_exp):
        ang = (i / len(chars_exp)) * 2 * math.pi
        vx = math.cos(ang) * random.uniform(0.3, 0.9)
        vy = math.sin(ang) * random.uniform(0.2, 0.6)
        vida = random.randint(6, 14)
        c = random.choice([color, 4, 6])
        parts.append(Particula(x, y, ch, vx, vy, vida, c))
    for ch in ['*', '\xb0', 'o']:
        parts.append(Particula(x, y, ch, 0, 0, random.randint(3, 8), color))
    return parts

def aplicar_splash(p, bx_world, by_world, partes):
    """Daña al jugador si esta en el nucleo de la explosion (radio EXPLOSION_RADIO).
    Solo causa daño si no tiene invincibilidad ni recarga activa."""
    if (abs(p.x - bx_world) < EXPLOSION_RADIO and
            abs(p.y - by_world) < EXPLOSION_RADIO and
            p.inv == 0 and p.recarga == 0):
        p.vidas -= 1
        p.inv = 50   # invincibilidad temporal post-daño
        partes += explosion(int(bx_world), int(by_world), color=1)


def polvo_aterrizaje(x, y):
    """Pequenas particulas al aterrizar."""
    parts = []
    for _ in range(4):
        ch = random.choice(PARTICULAS_ATER)
        vx = random.choice([-0.6, -0.3, 0.3, 0.6])
        parts.append(Particula(x + random.randint(-1, 1), y, ch, vx, -0.1, 5, 4))
    return parts

# ─────────────────────────────────────────────────
#  JUGADOR
# ─────────────────────────────────────────────────
class Jugador:
    def __init__(self, x, y):
        self.x, self.y   = float(x), float(y)
        self.vy, self.vx = 0.0, 0.0
        self.suelo       = True
        self.dir         = 1
        self.recarga     = 0
        self.inv         = 0
        self.vidas       = 3
        self.muerto      = False
        self.exp_frame   = 0
        self.particulas  = []
        self.armado      = False
        self.disparo_t   = 0   # shooting cooldown ticks
        self.armado_s    = False
        self.disparo_s_t = 0   # desinfector cooldown ticks
        self.corriendo   = False
        self.fight_t     = 0   # punch countdown (15 ticks)
        self.llamas      = False  # flamethrower active this tick
        self.llama_t     = 0      # ticks since flamethrower started

    def get_char(self, aterr):
        if self.muerto:
            fi = min(self.exp_frame // 3, len(EXPLODE_SEQ) - 1)
            return EXPLODE_SEQ[fi]
        if aterr:       return '@'
        if not self.suelo: return char_salto(self.vy, self.vx)
        return WALK_CHARS[int(self.x) % 4]

    def get_top_char(self, aterr):
        """Fila superior del personaje de 2 filas (cabeza/brazos)."""
        if self.muerto:  return '*'
        if aterr:        return '^'
        if not self.suelo:
            if self.vy < -0.5:
                return '\u2191' if self.vx == 0 else ('\u2197' if self.vx > 0 else '\u2196')
            if abs(self.vy) < 0.5: return '\xaf'
            return '\u2193' if self.vx == 0 else ('\u2198' if self.vx > 0 else '\u2199')
        return ['\\', '|', '/', '|'][int(self.x) % 4]  # brazos caminando

    def get_color(self):
        if self.muerto: return 7
        if self.recarga > 0: return 1
        return 3

    def morir(self):
        self.muerto = True
        self.exp_frame = 0
        self.particulas += explosion(self.x, self.y, color=7)

    def update_muerte(self):
        self.exp_frame += 1
        self.particulas = [p for p in self.particulas if p.update()]
        return self.exp_frame < len(EXPLODE_SEQ) * 3 + 20

    def disparar(self):
        if self.armado and self.disparo_t == 0:
            self.disparo_t = 6
            return {'wx': self.x, 'wy': self.y, 'vx': BALA_VEL * self.dir, 'vida': BALA_TICKS}
        return None

    def disparar_s(self):
        """Dispara el desinfectador — proyectil que libera zombies corruptos."""
        if self.armado_s and self.disparo_s_t == 0:
            self.disparo_s_t = 10
            return {'wx': self.x, 'wy': self.y, 'vx': 3.5 * self.dir, 'vida': 30}
        return None

# ─────────────────────────────────────────────────
#  DIBUJO DE ESCENA
# ─────────────────────────────────────────────────
def dibujar_nubes(stdscr, nubes, tick, cp, cam_x=0):
    for n in nubes:
        nx = int(n['wx']) - int(cam_x)
        if nx + NUBE_W < 0 or nx >= ANCHO:
            continue
        for dy, linea in enumerate(NUBE_FORMA):
            safestr(stdscr, n['y'] + dy, nx, linea, cp)

def dibujar_plats(stdscr, plats, cp, cam_x=0):
    for x1, x2, py in plats:
        sx1 = x1 - int(cam_x)
        w = x2 - x1
        if sx1 + w < 0 or sx1 >= ANCHO:
            continue
        safestr(stdscr, py + 1, sx1, '\u2580' * w, cp)                          # tope
        safestr(stdscr, py + 2, sx1, '\u2593' * w, cp)                          # relleno
        safestr(stdscr, py + 3, sx1 + 1, '\u2591' * (w - 1), curses.color_pair(8))  # sombra

def dibujar_hud(stdscr, nivel, vidas, recarga, puntos, armado=False):
    corazones = '\u2665' * vidas + '\u2661' * (3 - vidas)
    barra_r   = '\u2588' * (recarga * 12 // RECARGA_MAX) if recarga > 0 else ''
    hud = " NVL{} {}  PUNTOS:{:04d}  [{:<12}]".format(nivel, corazones, puntos, barra_r)
    safestr(stdscr, 0, 0, hud, curses.color_pair(3) | curses.A_BOLD)
    if armado:
        safestr(stdscr, 0, len(hud), ' [F]', curses.color_pair(5) | curses.A_BOLD)

def dibujar_parallax(stdscr, cam_x, alto):
    """3 capas de fondo con velocidades distintas — efecto parallax."""
    # Capa 3: más lejos — velocidad ×0.15 (estrellas lejanas)
    rng3 = random.Random(42)
    for _ in range(22):
        wx = rng3.randint(0, WORLD_W)
        wy = rng3.randint(3, alto - 4)
        sx = int(wx - cam_x * 0.15) % ANCHO
        ch = rng3.choice(['.', '\xb7', '\''])
        safestr(stdscr, wy, sx, ch, curses.color_pair(8))
    # Capa 2: distancia media — velocidad ×0.40
    rng2 = random.Random(77)
    for _ in range(14):
        wx = rng2.randint(0, WORLD_W)
        wy = rng2.randint(4, alto - 3)
        sx = int(wx - cam_x * 0.40) % ANCHO
        ch = rng2.choice([':', ';', '\xb7'])
        safestr(stdscr, wy, sx, ch, curses.color_pair(8))
    # Capa 1: primer plano — velocidad ×0.75 (bits corruptos)
    rng1 = random.Random(13)
    for _ in range(8):
        wx = rng1.randint(0, WORLD_W)
        wy = rng1.randint(5, alto - 2)
        sx = int(wx - cam_x * 0.75) % ANCHO
        ch = rng1.choice(['0', '1', '#', ':'])
        safestr(stdscr, wy, sx, ch, curses.color_pair(8))

def dibujar_fondo_estrellas(stdscr, tick, ancho, alto, cam_x=0):
    dibujar_parallax(stdscr, cam_x, alto)

def dibujar_fondo_calaveras(stdscr, tick, ancho, alto, cam_x=0):
    rng = random.Random(int(cam_x * 0.1) + tick // 20)
    for _ in range(6):
        py = rng.randint(2, alto - 3)
        px = rng.randint(0, ancho - 4)
        frame = (tick // 15 + rng.randint(0, 3)) % 2
        skull = ['(oOo)', '( o )'][frame]
        safestr(stdscr, py, px, skull, curses.color_pair(5))
        safestr(stdscr, py + 1, px + 1, 'vvv', curses.color_pair(5))

def dibujar_fondo_rayos(stdscr, tick, ancho, alto, cam_x=0):
    rng = random.Random(tick // 8)
    for _ in range(3):
        px = rng.randint(0, ancho - 1)
        for py in range(2, alto - 1):
            if rng.random() < 0.4:
                ch = rng.choice(['|', '/', '\\', '*', '+'])
                safestr(stdscr, py, px, ch, curses.color_pair(4) | curses.A_BOLD)
    if tick % 10 < 3:
        py = rng.randint(3, alto - 3)
        bolt = '~-~-~-~-~-~'[:rng.randint(4, 11)]
        px = rng.randint(0, max(0, ancho - len(bolt)))
        safestr(stdscr, py, px, bolt, curses.color_pair(4) | curses.A_BOLD)

def dibujar_fondo_toxico(stdscr, tick, ancho, alto, cam_x=0):
    rng = random.Random(int(cam_x * 0.05) + tick // 25)
    simbolos = ['\u2622', '\u2623', '\u2620', '#', '%', 'Fe', 'Pb', 'Hg']
    for _ in range(5):
        py = rng.randint(2, alto - 2)
        px = rng.randint(0, ancho - 3)
        sym = rng.choice(simbolos)
        safestr(stdscr, py, px, sym, curses.color_pair(4))
    bubble_x = (tick * 2 + int(cam_x * 0.3)) % ancho
    for row in range(alto - 3, 2, -3):
        safestr(stdscr, row, bubble_x % ancho, 'o', curses.color_pair(4))
        safestr(stdscr, row - 1, (bubble_x + 1) % ancho, '\xb0', curses.color_pair(1))

def dibujar_fondo_fuego(stdscr, tick, ancho, alto, cam_x=0):
    fire_chars = [',', '.', '^', '*', '`', '~']
    for col in range(0, ancho, 3):
        height = random.randint(1, 4)
        base_y = alto - 2
        for row in range(height):
            fy = base_y - row
            if fy < 2:
                break
            ch = random.choice(fire_chars)
            color = curses.color_pair(1) if row == 0 else \
                    curses.color_pair(7) if row == 1 else curses.color_pair(4)
            safestr(stdscr, fy, col, ch, color)
    rng = random.Random(tick // 3)
    for _ in range(4):
        py = rng.randint(2, alto - 3)
        px = rng.randint(0, ancho - 1)
        safestr(stdscr, py, px, rng.choice(['*', '\xb0', '+']),
                curses.color_pair(4) | curses.A_BOLD)

# ─────────────────────────────────────────────────
#  PANTALLA GENERICA (credits / game over / win)
# ─────────────────────────────────────────────────
def pantalla(stdscr, lineas, color=3, animada=False):
    stdscr.clear()
    h, w = stdscr.getmaxyx()
    total = len(lineas)
    for i, l in enumerate(lineas):
        y = max(0, h // 2 - total // 2 + i)
        x = max(0, w // 2 - len(l) // 2)
        attr = curses.color_pair(color) | curses.A_BOLD
        if animada and i == 0:
            attr |= curses.A_BLINK
        safestr(stdscr, y, x, l, attr)
    stdscr.refresh()
    stdscr.nodelay(False)
    stdscr.getch()
    stdscr.nodelay(True)

# ─────────────────────────────────────────────────
#  PANTALLA DE CREDITOS / INICIO
# ─────────────────────────────────────────────────
def pantalla_intro(stdscr):
    frames = 0
    stdscr.nodelay(True)
    logo = [
        "  \u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2563\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2563\u2588\u2588\u2588\u2588\u2588\u2588\u2563 \u2588\u2588\u2588\u2563   \u2588\u2588\u2588\u2563",
        "     \u2588\u2588\u2554\u2550\u2550\u255d\u2588\u2588\u2554\u2550\u2550\u2550\u2550\u255d\u2588\u2588\u2554\u2550\u2550\u2588\u2588\u2563\u2588\u2588\u2588\u2588\u2563 \u2588\u2588\u2588\u2588\u2551",
        "     \u2588\u2588\u2551   \u2588\u2588\u2588\u2588\u2588\u2563  \u2588\u2588\u2588\u2588\u2588\u2554\u255d\u2588\u2588\u2554\u2588\u2588\u2588\u2588\u2554\u2588\u2588\u2551",
        "     \u2588\u2588\u2551   \u2588\u2588\u2554\u2550\u2550\u255d  \u2588\u2588\u2554\u2550\u2550\u2588\u2588\u2563\u2588\u2588\u2551\u255a\u2588\u2588\u2554\u255d\u2588\u2588\u2551",
        "     \u2588\u2588\u2551   \u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2563\u2588\u2588\u2551  \u2588\u2588\u2551\u2588\u2588\u2551 \u255a\u2550\u255d \u2588\u2588\u2551",
        "     \u255a\u2550\u255d   \u255a\u2550\u2550\u2550\u2550\u2550\u2550\u255d\u255a\u2550\u255d  \u255a\u2550\u255d\u255a\u2550\u255d     \u255a\u2550\u255d",
    ]
    while True:
        stdscr.clear()
        h, w = stdscr.getmaxyx()
        for i, l in enumerate(logo):
            col = [3, 4, 1, 6, 2, 5][(i + frames // 8) % 6]
            safestr(stdscr, 2 + i, max(0, w // 2 - len(l) // 2), l,
                    curses.color_pair(col) | curses.A_BOLD)

        subtitulo = "C O R R U P T A"
        safestr(stdscr, 9, max(0, w // 2 - len(subtitulo) // 2), subtitulo,
                curses.color_pair(6) | curses.A_BOLD)

        historia = [
            "",
            "  Eres @, un simbolo heroe atrapado en una",
            "  terminal corrompida por \xa7MALWARE\xa7.",
            "  El Gran Cursor fue robado. Sin el,",
            "  el mundo ASCII se congela para siempre.",
            "",
            "  \u250c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2510",
            "  \u2502  \u2190 \u2192       Mover                     \u2502",
            "  \u2502  ESPACIO    Saltar (diagonal)         \u2502",
            "  \u2502  z          Disparar (si armado)      \u2502",
            "  \u2502  Nube       \u2192 Modo RECARGA (rojo)     \u2502",
            "  \u2502  Recarga    \u2192 Atacar enemigos         \u2502",
            "  \u2502  q          Salir                     \u2502",
            "  \u2514\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2518",
            "",
            "  \u250c\u2500 ACCESO DIRECTO \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2510",
            "  \u2502  1  Terminal del Viento              \u2502",
            "  \u2502  2  N\xfacleo Corrupto                  \u2502",
            "  \u2502  3  Firewall Infernal                \u2502",
            "  \u2502  4  RAM Corrupta                     \u2502",
            "  \u2502  5  Kernel del Caos                  \u2502",
            "  \u2514\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2518",
            "",
        ]
        for i, l in enumerate(historia):
            safestr(stdscr, 10 + i, max(0, w // 2 - 22), l, curses.color_pair(3))

        pulso = '\u25b6  ENTER para Nivel 1  |  1-5 nivel directo  \u25c4' \
                if (frames // 12) % 2 == 0 else \
                '   ENTER para Nivel 1  |  1-5 nivel directo   '
        safestr(stdscr, 10 + len(historia) + 1,
                max(0, w // 2 - len(pulso) // 2), pulso,
                curses.color_pair(4) | curses.A_BOLD)

        creditos = "by  c h k d s k   — Terminal Corrupta v0.1-alfa"
        safestr(stdscr, h - 2, max(0, w // 2 - len(creditos) // 2), creditos,
                curses.color_pair(8))

        rng = random.Random(frames // 5)
        for _ in range(4):
            py = rng.randint(2, h - 3)
            px = rng.randint(0, w - 2)
            ch = random.choice(['*', '\xb0', '.', '`'])
            safestr(stdscr, py, px, ch, curses.color_pair(random.choice([1, 4, 6])))

        stdscr.refresh()
        key = stdscr.getch()
        if key != -1:
            if key == ord('1'): return 1
            if key == ord('2'): return 2
            if key == ord('3'): return 3
            if key == ord('4'): return 4
            if key == ord('5'): return 5
            return 1  # cualquier otra tecla → nivel 1
        frames += 1
        time.sleep(0.05)

# ─────────────────────────────────────────────────
#  PANTALLA DE MUERTE ANIMADA
# ─────────────────────────────────────────────────
def animacion_muerte(stdscr, p, suelo):
    """Muestra la explosion del personaje antes del game over."""
    particulas = list(p.particulas)
    particulas += explosion(p.x, p.y, color=7)
    particulas += explosion(p.x + 1, p.y - 1, color=1)

    for frame in range(35):
        stdscr.clear()
        h, w = stdscr.getmaxyx()
        msg = "!  \xa1PROCESO TERMINADO!  !" if frame % 6 < 3 else \
              "   \xa1PROCESO TERMINADO!   "
        safestr(stdscr, h // 2 - 3, max(0, w // 2 - len(msg) // 2),
                msg, curses.color_pair(7) | curses.A_BOLD)

        r = frame * 0.4
        for ang_d in range(0, 360, 20):
            ang = math.radians(ang_d)
            ex = int(p.x + math.cos(ang) * r)
            ey = int(p.y + math.sin(ang) * r * 0.5)
            ch = random.choice(['*', '\xb0', 'o', '.', '+'])
            col = random.choice([1, 4, 6, 7])
            safestr(stdscr, ey, ex, ch, curses.color_pair(col))

        particulas = [pt for pt in particulas if pt.update()]
        for pt in particulas:
            pt.draw(stdscr)

        if frame > 10:
            letras = ['@', '%', '#', '\xa7', '!']
            for i, lt in enumerate(letras):
                fy = int(p.y + (frame - 10) * 0.3 + i * 0.7)
                fx = int(p.x + random.choice([-2, -1, 0, 1, 2]))
                safestr(stdscr, fy, fx, lt, curses.color_pair(random.choice([1, 7])))

        stdscr.refresh()
        time.sleep(0.05)

def animacion_muerte_lava(stdscr, p):
    """Muerte temática: el personaje se quema y hunde en la lava."""
    sink_y = p.y  # posición Y que va bajando (hundiéndose)
    for frame in range(45):
        stdscr.clear()
        h, w = stdscr.getmaxyx()
        # Fondo de lava parpadeante
        lava_chars = ['\u2593', '\u2592', '\u2591', '~', '*']
        for lx in range(0, min(w, 68)):
            col = curses.color_pair(1) if (lx + frame) % 3 < 2 else curses.color_pair(4)
            safestr(stdscr, h - 2, lx, random.choice(lava_chars), col)
            safestr(stdscr, h - 1, lx, '\u2593', curses.color_pair(1))
        # Mensaje parpadeante
        msg = '!  \xa1TE QUEMASTE EN LA LAVA!  !' if frame % 6 < 3 else \
              '   \xa1TE QUEMASTE EN LA LAVA!   '
        safestr(stdscr, h // 2 - 4, max(0, w // 2 - len(msg) // 2),
                msg, curses.color_pair(1) | curses.A_BOLD)
        # Personaje hundiéndose
        sink_y = p.y + frame * 0.35
        fire_chars = ['/\\', '\\/','*', '~', '\xb0', 'X']
        fire_cols  = [1, 4, 4, 6, 7, 1]
        for i, (fc, fco) in enumerate(zip(fire_chars[:3], fire_cols[:3])):
            fy = int(sink_y) - 2 + i
            fx = int(p.x) + random.randint(-1, 1)
            safestr(stdscr, fy, fx, fc, curses.color_pair(fco))
        # Chispas de lava alrededor
        for _ in range(frame // 5 + 3):
            sx = int(p.x) + random.randint(-6, 6)
            sy = int(sink_y) + random.randint(-2, 2)
            sc = random.choice(['*', '\xb0', '+', '~'])
            scol = random.choice([1, 4, 6])
            safestr(stdscr, sy, sx, sc, curses.color_pair(scol))
        stdscr.refresh()
        time.sleep(0.04)

# ─────────────────────────────────────────────────
#  CARA DE JEFES
# ─────────────────────────────────────────────────
BOSS_W = 13   # ancho de la cara del jefe

def dibujar_buffer(stdscr, smx, wy, hp, tick):
    """[BUFFER] con cara de 3 filas."""
    angry = hp <= 1
    blink = angry and tick % 4 < 2
    col = curses.color_pair(1) if blink else curses.color_pair(6)
    ojos = 'x---x' if angry else 'o---o'
    boca = '/___\\' if angry else '\\___/'
    safestr(stdscr, wy - 1, smx, '+--BUFFER--+', col | curses.A_BOLD)
    safestr(stdscr, wy,     smx, '| {} |'.format(ojos), col | curses.A_BOLD)
    safestr(stdscr, wy + 1, smx, '|  {}  |'.format(boca), col | curses.A_BOLD)

def dibujar_malware(stdscr, smx, wy, hp, tick):
    """§MALWARE§ con cara de 4 filas que cambia con el HP."""
    angry = hp <= 2
    blink = angry and tick % 3 < 2
    col   = curses.color_pair(1) if blink else curses.color_pair(6)
    if angry:
        marco_t = '\u2554\u2550\u00a7MALWARE\u00a7\u2550\u2557'
        ojos    = '\u2551 \u25c9\u2500\u2500\u2500\u2500\u2500\u25c9 \u2551'
        boca    = '\u2551  /\u2500\u2500\u2500\u2500\u2500\\  \u2551'
        marco_b = '\u255a\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u255d'
    else:
        marco_t = '\u250c\u2500\u00a7MALWARE\u00a7\u2500\u2510'
        ojos    = '\u2502 \xb0\u2500\u2500\u2500\u2500\u2500\xb0 \u2502'
        boca    = '\u2502  \\\u2500\u2500\u2500\u2500\u2500/  \u2502'
        marco_b = '\u2514\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2518'
    safestr(stdscr, wy - 1, smx, marco_t, col | curses.A_BOLD)
    safestr(stdscr, wy,     smx, ojos,    col | curses.A_BOLD)
    safestr(stdscr, wy + 1, smx, boca,    col | curses.A_BOLD)
    safestr(stdscr, wy + 2, smx, marco_b, col | curses.A_BOLD)

# ─────────────────────────────────────────────────
#  NIVEL 1 — Terminal del Viento
# ─────────────────────────────────────────────────
def nivel1(stdscr):
    curses.set_bg_color(0, 0, 100)
    SUELO = 18
    cam_x = 0.0

    def ws(wx): return int(wx - cam_x)

    plats = [
        (20, 30, 14), (45, 58, 11), (70, 82, 14), (95, 108, 9),
        (120, 132, 6), (150, 162, 14), (175, 188, 11),
        (200, 212, 7), (230, 242, 14), (260, 272, 9),
    ]
    nubes  = gen_nubes(5, 1)
    p      = Jugador(2, SUELO)
    partes = []
    msg    = ''; msg_t = 0; aterr = 0; tick = 0; puntos = 0
    balas  = []

    enemigos = [
        {'tipo': '%', 'wx': 55.0,  'wy': float(SUELO), 'vx':  0.45, 'vy': 0.0, 'vivo': True, 'timer': 0},
        {'tipo': '%', 'wx': 110.0, 'wy': float(SUELO), 'vx': -0.45, 'vy': 0.0, 'vivo': True, 'timer': 0},
        {'tipo': '#', 'wx': 85.0,  'wy': 3.0,          'vx':  0.0,  'vy': 0.0, 'vivo': True, 'timer': 0},
        {'tipo': '%', 'wx': 165.0, 'wy': float(SUELO), 'vx':  0.5,  'vy': 0.0, 'vivo': True, 'timer': 0},
        {'tipo': '#', 'wx': 140.0, 'wy': 3.0,          'vx':  0.0,  'vy': 0.0, 'vivo': True, 'timer': 0},
    ]
    jefe  = {'wx': 250.0, 'wy': 5.0, 'hp': 3, 'vivo': True, 'dir': 1}
    armas = [
        {'wx': 40.0,  'wy': float(SUELO), 'recogida': False},
        {'wx': 130.0, 'wy': 11.0,         'recogida': False},
    ]
    armas_s = [
        {'wx': 75.0,  'wy': float(SUELO), 'recogida': False},
        {'wx': 195.0, 'wy': 11.0,         'recogida': False},
    ]
    balas_s = []
    mal_t = 0

    while True:
        # Camera auto-scroll (capped at world end)
        cam_x = min(cam_x + CAM_VEL_N1, WORLD_W - ANCHO)
        # Player cannot fall behind camera
        p.x = max(p.x, cam_x + 2)

        stdscr.clear()
        h, w = stdscr.getmaxyx()

        # HUD
        dibujar_hud(stdscr, 1, p.vidas, p.recarga, puntos, p.armado)
        if p.armado:
            corazones_s = '\u2665' * p.vidas + '\u2661' * (3 - p.vidas)
            barra_s = '\u2588' * (p.recarga * 12 // RECARGA_MAX) if p.recarga > 0 else ''
            hud_len = len(" NVL1 {}  PUNTOS:{:04d}  [{:<12}]".format(corazones_s, puntos, barra_s))
            safestr(stdscr, 0, hud_len + 4, ' [X] Llamas', curses.color_pair(1) | curses.A_BOLD)
        if p.armado_s:
            safestr(stdscr, 0, ANCHO - 12, '[S] Desinfect',
                    curses.color_pair(2) | curses.A_BOLD)
        if msg_t > 0:
            safestr(stdscr, 1, 0, msg, curses.color_pair(6) | curses.A_BOLD)
            msg_t -= 1

        # Fondo dinamico
        dibujar_fondo_estrellas(stdscr, tick, ANCHO, SUELO, cam_x)

        # Suelo con textura
        suelo_txt = ('\u2550\u2584' * (ANCHO // 2 + 1))[:ANCHO]
        safestr(stdscr, SUELO + 1, 0, suelo_txt, curses.color_pair(5))
        safestr(stdscr, SUELO + 2, 0, '\u2593' * ANCHO, curses.color_pair(5))

        # Plataformas
        dibujar_plats(stdscr, plats, curses.color_pair(5), cam_x)

        # Nubes
        if tick % 4 == 0:
            for n in nubes:
                n['wx'] -= n['vel']
                if n['wx'] + NUBE_W < cam_x:
                    n['wx'] = cam_x + ANCHO + random.randint(2, 10)
                    n['y'] = random.randint(TECHO, 6)
        dibujar_nubes(stdscr, nubes, tick, curses.color_pair(2), cam_x)

        # Armas 'f'
        for a in armas:
            if not a['recogida']:
                sax = ws(a['wx'])
                if 0 <= sax < ANCHO:
                    SPR.draw_sprite(stdscr._screen, 'WEAPON_F', tick % 2, sax * CELL_W, int(a['wy']) * CELL_H)
                if abs(p.x - a['wx']) < 2 and abs(p.y - a['wy']) < 2:
                    p.armado = True
                    a['recogida'] = True
                    msg = '\xa1ARMA F recogida! Z=disparar'; msg_t = 50


        # Arma 'S' — desinfectador (nivel1)
        for a in armas_s:
            if not a['recogida']:
                sax = ws(a['wx'])
                if 0 <= sax < ANCHO:
                    safestr(stdscr, int(a['wy']), sax, 'S',
                            curses.color_pair(2) | curses.A_BOLD)
                    safestr(stdscr, int(a['wy']) + 1, sax, '\u25bc',
                            curses.color_pair(2))
                if abs(p.x - a['wx']) < 2 and abs(p.y - a['wy']) < 2:
                    p.armado_s = True
                    a['recogida'] = True
                    msg = '\xa1DESINFECTADOR recogido! S=usar'; msg_t = 50

        # Proyectiles desinfectador (balas_s) nivel1
        balas_s_vivas = []
        for bs in balas_s:
            bs['wx'] += bs['vx']
            bs['vida'] -= 1
            bsx = ws(bs['wx'])
            if bs['vida'] <= 0 or bsx < 0 or bsx >= ANCHO:
                continue
            hit_s = False
            for e in [x for x in enemigos if x['vivo'] and x['tipo'] == '%'
                      and not x.get('desinfectado', False)]:
                if abs(bs['wx'] - e['wx']) < 2 and abs(bs['wy'] - e['wy']) < 2:
                    e['desinfectado'] = True
                    e['golpes_restantes'] = 3
                    e['golpe_cd'] = 0
                    e['vx'] = 0.0
                    partes += [Particula(bsx, int(e['wy']), random.choice(['+', '*', 'o']),
                                         random.uniform(-0.3, 0.3), -0.2, 8, 2)
                                for _ in range(5)]
                    msg = '\xa1ZOMBIE LIBERADO!'; msg_t = 50
                    hit_s = True
                    break
            if not hit_s:
                safestr(stdscr, int(bs['wy']), bsx, '\u00b7',
                        curses.color_pair(2) | curses.A_BOLD)
                balas_s_vivas.append(bs)
        balas_s[:] = balas_s_vivas


        # Enemigos
        vivos = []
        for e in enemigos:
            if not e['vivo']:
                continue
            t = e['tipo']
            if t == '%' and e.get('desinfectado', False):
                # Zombie aliado: busca al enemigo más cercano y lo ataca
                targets = [x for x in enemigos if x['vivo'] and not x.get('desinfectado', False)]
                sex = ws(e['wx'])
                if targets:
                    nearest = min(targets, key=lambda x: abs(x['wx'] - e['wx']))
                    dx = nearest['wx'] - e['wx']
                    if abs(dx) > 1.5:
                        e['wx'] += 0.9 * (1 if dx > 0 else -1)
                    e['golpe_cd'] = e.get('golpe_cd', 0) - 1
                    if abs(dx) <= 2.0 and e.get('golpe_cd', 0) <= 0:
                        nearest['vivo'] = False
                        nsx = ws(nearest['wx'])
                        partes += explosion(nsx, nearest['wy'], color=2)
                        e['golpes_restantes'] = e.get('golpes_restantes', 3) - 1
                        e['golpe_cd'] = 25
                        msg = '\xa1ZOMBIE ALIADO golpea! +5'; msg_t = 40; puntos += 5
                        if e['golpes_restantes'] <= 0:
                            e['vivo'] = False
                            partes += explosion(sex, e['wy'], color=2)
                            continue
                else:
                    e['vivo'] = False
                    continue
                if 0 <= sex < ANCHO:
                    safestr(stdscr, int(e['wy']), sex, 'D',
                            curses.color_pair(2) | curses.A_BOLD)
                vivos.append(e)
                continue
            if t == '%':
                e['wx'] += e['vx']
                if e['wx'] <= 0 or e['wx'] >= WORLD_W - 1:
                    e['vx'] *= -1
                # Salto ocasional
                e['jump_cd'] = e.get('jump_cd', 0) - 1
                if e['jump_cd'] <= 0 and e.get('en_suelo', True):
                    e['vy'] = random.uniform(-1.8, -1.2)
                    e['en_suelo'] = False
                    e['jump_cd'] = random.randint(60, 120)
                if not e.get('en_suelo', True):
                    e['vy'] = e.get('vy', 0) + GRAVEDAD * 0.7
                    e['wy'] += e['vy']
                    if e['wy'] >= SUELO:
                        e['wy'] = float(SUELO)
                        e['vy'] = 0.0
                        e['en_suelo'] = True
                ch = '>' if e['vx'] > 0 else '<'
            elif t == '#':
                e['vy'] += GRAVEDAD * 0.8
                e['wy'] += e['vy']
                if e['wy'] >= SUELO:
                    e['wy'] = float(SUELO); e['vy'] = 0.0
                    e['timer'] += 1
                    if e['timer'] > 80:
                        e['vivo'] = False
                        continue
                ch = '#'
            elif t == '!':
                e['wx'] += e['vx']
                if ws(e['wx']) < 0 or ws(e['wx']) >= ANCHO:
                    continue  # off screen — drop without adding to vivos
                ch = '!'
            else:
                ch = t

            sex = ws(e['wx'])
            if 0 <= sex < ANCHO:
                sp_name = {'%': 'ENEMY_ZOMBIE', '#': 'ENEMY_BLOCK', '\xa7': 'ENEMY_CHASER', '!': 'ENEMY_BANG'}.get(t, None)
                if sp_name:
                    SPR.draw_sprite(stdscr._screen, sp_name, tick % 2, sex * CELL_W, int(e['wy']) * CELL_H)
                else:
                    safestr(stdscr, int(e['wy']), sex, ch, curses.color_pair(7) | curses.A_BOLD)

            # Colision jugador (zombies aliados no dañan)
            if (abs(p.x - e['wx']) < 2 and abs(p.y - e['wy']) < 2
                    and p.inv == 0 and not p.muerto
                    and not e.get('desinfectado', False)):
                if t == '!':
                    # Projectile: always damages regardless of recarga
                    p.vidas -= 1; p.inv = 80
                    msg = '\xa1DA\xd1O! {}♥'.format(p.vidas); msg_t = 40
                    if p.vidas <= 0:
                        p.x = float(ws(p.x))
                        p.morir()
                        animacion_muerte(stdscr, p, SUELO)
                        return ('game_over', puntos)
                    continue  # projectile is consumed
                elif p.recarga > 0:
                    e['vivo'] = False
                    partes += explosion(ws(e['wx']), e['wy'], color=4)
                    msg = '\xa1PROCESO ELIMINADO! +10'; msg_t = 40; puntos += 10
                    continue
                else:
                    p.vidas -= 1; p.inv = 90
                    partes += [Particula(ws(p.x), p.y, random.choice(['*', '\xb0']),
                                         random.uniform(-0.5, 0.5),
                                         random.uniform(-0.3, 0.1), 8, 7)
                               for _ in range(5)]
                    msg = '\xa1DA\xd1O! {}♥'.format(p.vidas); msg_t = 40
                    if p.vidas <= 0:
                        p.x = float(ws(p.x))
                        p.morir()
                        animacion_muerte(stdscr, p, SUELO)
                        return ('game_over', puntos)
            vivos.append(e)
        enemigos[:] = vivos

        # Fight punch hitbox (nivel1)
        if p.fight_t == 12:
            for e in enemigos:
                if e.get('vivo', False) and abs(p.x - e['wx']) < 3 and abs(p.y - e['wy']) < 1:
                    e['vivo'] = False
                    partes += explosion(ws(e['wx']), e['wy'], color=4)
                    puntos += 20
                    msg = '\xa1PUNETAZO! +20'; msg_t = 40

        # Jefe [BUFFER]
        if jefe['vivo']:
            mal_t += 1
            jefe['wx'] += jefe['dir'] * 0.3
            if jefe['wx'] > 260 or jefe['wx'] < 240:
                jefe['dir'] *= -1
            sjx = ws(jefe['wx'])
            if -BOSS_W < sjx < ANCHO:
                dibujar_buffer(stdscr, max(0, sjx), int(jefe['wy']), jefe['hp'], tick)
            # Proyectil del jefe cada 3s
            if mal_t % 60 == 0:
                enemigos.append({'tipo': '!', 'wx': float(jefe['wx']),
                                 'wy': float(jefe['wy']), 'vx': -1.2, 'vy': 0.0,
                                 'vivo': True, 'timer': 0})
            # Golpe: caer encima (stomp)
            if (p.vy > 0 and abs(p.x - (jefe['wx'] + 5)) < 7 and
                    abs(p.y - jefe['wy']) < 2):
                jefe['hp'] -= 1
                p.vy = FUERZA_SALTO
                partes += explosion(ws(jefe['wx'] + 5), jefe['wy'], color=4)
                aplicar_splash(p, jefe['wx'] + 5, jefe['wy'], partes)
                puntos += 20
                msg = '[BUFFER] HP:{}  +20pts'.format(jefe['hp']); msg_t = 50
                if jefe['hp'] <= 0:
                    jefe['vivo'] = False
                    partes += explosion(ws(jefe['wx'] + 4), jefe['wy'], color=6)
                    aplicar_splash(p, jefe['wx'] + 4, jefe['wy'], partes)
                    partes += explosion(ws(jefe['wx'] + 6), jefe['wy'] - 1, color=1)
                    aplicar_splash(p, jefe['wx'] + 6, jefe['wy'] - 1, partes)
                    msg = '\xa1[BUFFER] DESTRUIDO! Avanzando...'; msg_t = 90

        # Transicion al nivel 2 cuando boss muerto y no quedan enemigos regulares
        live_reg = [e for e in enemigos if e['vivo'] and e['tipo'] in ('%', '#')]
        if not jefe['vivo'] and not live_reg:
            for _ in range(20):
                stdscr.clear()
                safestr(stdscr, SUELO // 2, ANCHO // 2 - 12,
                        '>> CARGANDO NIVEL 2... <<',
                        curses.color_pair(4) | curses.A_BOLD)
                for pt in partes:
                    pt.update(); pt.draw(stdscr)
                stdscr.refresh(); time.sleep(0.05)
            return ('nivel_sig', puntos)

        # Balas del jugador
        balas_vivas = []
        for b in balas:
            b['wx'] += b['vx']
            b['vida'] -= 1

            # Remove if lifetime expired or off-screen
            bsx = ws(b['wx'])
            # Explotar al expirar o salir de pantalla
            if b['vida'] <= 0 or bsx < 0 or bsx >= ANCHO:
                edge_x = max(0, min(ANCHO - 1, bsx))
                partes += explosion(edge_x, b['wy'])
                aplicar_splash(p, b['wx'], b['wy'], partes)
                continue

            hit = False
            # Colision con enemigos
            for e in [x for x in enemigos if x['vivo']]:
                if abs(b['wx'] - e['wx']) < 2 and abs(b['wy'] - e['wy']) < 2:
                    partes += explosion(bsx, b['wy'])
                    aplicar_splash(p, b['wx'], b['wy'], partes)
                    e['vivo'] = False
                    puntos += 10
                    msg = '\xa1PROCESO ELIMINADO! +10'; msg_t = 40
                    hit = True
                    break
            # Colision con jefe
            if not hit and jefe['vivo']:
                if (abs(b['wx'] - jefe['wx']) < BOSS_W and
                        abs(b['wy'] - jefe['wy']) < 2):
                    jefe['hp'] -= 1
                    partes += explosion(bsx, b['wy'], color=4)
                    aplicar_splash(p, b['wx'], b['wy'], partes)
                    puntos += 20
                    msg = '[BUFFER] HP:{}  +20pts'.format(jefe['hp']); msg_t = 50
                    if jefe['hp'] <= 0:
                        jefe['vivo'] = False
                        partes += explosion(ws(jefe['wx'] + 4), jefe['wy'], color=6)
                        aplicar_splash(p, b['wx'], b['wy'], partes)
                        partes += explosion(ws(jefe['wx'] + 6), jefe['wy'] - 1, color=1)
                        aplicar_splash(p, b['wx'], b['wy'], partes)
                        msg = '\xa1[BUFFER] DESTRUIDO! Avanzando...'; msg_t = 90
                    hit = True
            # Colision con plataforma
            if not hit:
                for (x1, x2, py) in plats:
                    if x1 <= int(b['wx']) < x2 and b['wy'] >= py:
                        partes += explosion(bsx, b['wy'])
                        aplicar_splash(p, b['wx'], b['wy'], partes)
                        hit = True
                        break

            if not hit:
                SPR.draw_sprite(stdscr._screen, 'BULLET', tick % 2, bsx * CELL_W, int(b['wy']) * CELL_H)
                balas_vivas.append(b)
        balas[:] = balas_vivas

        # Particulas
        partes = [pt for pt in partes if pt.update()]
        for pt in partes:
            pt.draw(stdscr)

        # Personaje — sprite 8-bit
        if aterr > 0:
            aterr -= 1
            p_state = 'land'; p_frame = 0
        elif p.fight_t > 0:
            p_state = 'fight'; p_frame = (15 - p.fight_t) // 5
        elif not p.suelo:
            p_state = 'jump' if p.vy < 0 else 'fall'; p_frame = 0
        elif p.corriendo:
            p_state = 'run'; p_frame = (tick // 3) % 4
        else:
            p_state = 'walk'; p_frame = (tick // 5) % 4
        color_override = (255, 60, 60) if p.recarga > 0 else None
        if p.inv > 0 and tick % 4 < 2:
            color_override = (255, 80, 80)
        iy = int(round(p.y))
        px_pixel = ws(p.x) * CELL_W
        py_pixel = iy * CELL_H
        SPR.draw_player(stdscr._screen, p_state, p_frame, px_pixel, py_pixel, color_override)

        # Aura de recarga activa
        if p.recarga > RECARGA_MAX // 2 and tick % 3 == 0:
            aura_ch = random.choice(['*', '\xb0', '~'])
            off = random.choice([-1, 1])
            safestr(stdscr, iy + random.choice([-1, 0]),
                    ws(p.x) + off, aura_ch, curses.color_pair(1))

        # Lanzallamas (solo nivel1, tecla X mantenida)
        keys_pg_draw = pygame.key.get_pressed()
        if keys_pg_draw[pygame.K_x] and p.armado:
            p.llamas = True
            p.llama_t += 1
            dir_sign = p.dir
            for dist in range(1, 21):
                fire_wx = p.x + dist * dir_sign
                fire_sx = ws(fire_wx)
                if fire_sx < 0 or fire_sx >= ANCHO:
                    break
                fire_h = (dist // 5) + 1
                for row_off in range(fire_h):
                    fy = int(p.y) - row_off
                    if fy < 0:
                        continue
                    ch = random.choice(['~', '^', '*', '\xb0', '`', ',', 'v', '|'])
                    if dist < 5:
                        col = random.choice([curses.color_pair(1), curses.color_pair(7)])
                    elif dist < 10:
                        col = random.choice([curses.color_pair(7), curses.color_pair(4)])
                    elif dist < 15:
                        col = random.choice([curses.color_pair(4), curses.color_pair(2)])
                    else:
                        col = random.choice([curses.color_pair(2), curses.color_pair(3)])
                    safestr(stdscr, fy, fire_sx, ch, col | curses.A_BOLD)
                    for e in [x for x in enemigos if x['vivo']]:
                        if int(e['wx'] - cam_x) == fire_sx and int(e['wy']) == fy:
                            e['vivo'] = False
                            puntos += 5
                            partes += explosion(fire_sx, fy, color=7)
        else:
            p.llamas = False
            p.llama_t = 0

        stdscr.refresh()

        # Input
        p.corriendo = False
        keys_pg = pygame.key.get_pressed()
        if keys_pg[pygame.K_RIGHT]:
            p.dir = 1
            vel = 2.7 if (keys_pg[pygame.K_LSHIFT] or keys_pg[pygame.K_RSHIFT]) else 1.5
            if vel > 1.5:
                p.corriendo = True
            if p.suelo:
                p.x = min(p.x + vel, float(WORLD_W - 1))
                if not p.corriendo and tick % 5 == 0:
                    partes += [Particula(ws(p.x) - 1, p.y, '.', -0.3, 0, 4, 8)]
        elif keys_pg[pygame.K_LEFT]:
            p.dir = -1
            vel = 2.7 if (keys_pg[pygame.K_LSHIFT] or keys_pg[pygame.K_RSHIFT]) else 1.5
            if vel > 1.5:
                p.corriendo = True
            if p.suelo:
                p.x = max(p.x - vel, cam_x + 2.0)
                if not p.corriendo and tick % 5 == 0:
                    partes += [Particula(ws(p.x) + 1, p.y, '.', 0.3, 0, 4, 8)]
        key = stdscr.getch()
        if key == ord(' ') and p.suelo:
            p.vy = FUERZA_SALTO; p.vx = p.dir * 0.9; p.suelo = False
            partes += [Particula(ws(p.x), p.y + 1, random.choice(['`', "'"]),
                                  random.uniform(-0.4, 0.4), 0.1, 6, 4)
                       for _ in range(4)]
        elif key == ord('z'):
            b = p.disparar()
            if b:
                balas.append(b)
        elif key == ord('s'):
            bs = p.disparar_s()
            if bs:
                balas_s.append(bs)
        elif key == ord('f') and p.fight_t == 0:
            p.fight_t = 15
        elif key == ord('q'):
            return ('quit', puntos)

        # Fisica
        prev_y = p.y; p.vy += GRAVEDAD; p.y += p.vy
        if not p.suelo:
            p.x = max(cam_x + 2.0, min(float(WORLD_W - 1), p.x + p.vx))
        p.suelo = False

        if p.y < TECHO:
            p.y, p.vy = float(TECHO), 0.0
        if p.y >= SUELO:
            if not p.suelo:
                aterr = 4
                partes += polvo_aterrizaje(ws(p.x), SUELO)
            p.y, p.vy, p.vx, p.suelo = float(SUELO), 0.0, 0.0, True
        elif p.vy >= 0:
            pc_y = plat_col(prev_y, p.y, p.x, plats)
            if pc_y is not None:
                aterr = 4
                partes += polvo_aterrizaje(ws(p.x), pc_y)
                p.y, p.vy, p.vx, p.suelo = pc_y, 0.0, 0.0, True

        if en_nube(p.x, p.y, nubes):
            p.recarga = RECARGA_MAX
        elif p.recarga > 0:
            p.recarga -= 1
        if p.inv > 0:
            p.inv -= 1
        if p.disparo_t > 0:
            p.disparo_t -= 1
        if p.disparo_s_t > 0:
            p.disparo_s_t -= 1
        if p.fight_t > 0:
            p.fight_t -= 1

        tick += 1
        time.sleep(FPS)

# ─────────────────────────────────────────────────
#  NIVEL 2 — Nucleo Corrupto
# ─────────────────────────────────────────────────
def nivel2(stdscr):
    GRAV_N2  = GRAVEDAD       # igual que nivel 1
    SALTO_N2 = FUERZA_SALTO  # igual que nivel 1
    VEL_WALK = 1.3    # caminar
    VEL_RUN  = 2.1    # correr (shift)
    curses.set_bg_color(0, 80, 20)
    SUELO_ALTO = ALTO      # falling past this = death
    cam_x = 0.0

    def ws(wx): return int(wx - cam_x)

    plats = [
        # Ciclo 1 — separación 1 celda
        (2,  24, 18), (25, 34, 14), (35, 43, 10), (44, 53,  7),
        (54, 63, 14), (64, 71, 18), (72, 83, 11), (84, 93,  7),
        (81, 90, 14), (91,100, 18),(101,112, 11),(113,125,  7),
        # Ciclo 2
        (126,133, 18),(134,143, 14),(144,151, 10),(152,161,  7),
        (162,171, 14),(172,179, 18),(180,191, 11),(192,201,  7),
        (202,211, 14),(212,221, 18),(222,233, 11),(234,246,  7),
        # Ciclo 3
        (247,254, 18),(255,264, 14),(265,272, 10),(273,282,  7),
        (283,292, 14),(293,299, 18),
    ]
    nubes  = gen_nubes(8, 2)
    p      = Jugador(3, 18); p.suelo = True
    partes = []
    msg    = ''; msg_t = 0; aterr = 0; tick = 0; puntos = 0
    mal_t  = 0
    balas  = []

    malware     = {'wx': 260.0, 'wy': 8.0, 'hp': 5, 'vivo': True, 'dir': 1}
    proyectiles = []
    enemigos    = [
        {'tipo': '\xa7', 'wx':  30.0, 'wy': 14.0, 'vivo': True},
        {'tipo': '\xa7', 'wx':  80.0, 'wy': 10.0, 'vivo': True},
        {'tipo': '\xa7', 'wx': 130.0, 'wy': 18.0, 'vivo': True},
        {'tipo': '\xa7', 'wx': 185.0, 'wy':  7.0, 'vivo': True},
        {'tipo': '\xa7', 'wx': 240.0, 'wy': 11.0, 'vivo': True},
    ]
    armas = [
        {'wx':  25.0, 'wy': float(ALTO - 4), 'recogida': False},
        {'wx': 120.0, 'wy': 10.0,            'recogida': False},
        {'wx': 200.0, 'wy': 13.0,            'recogida': False},
    ]

    while True:
        # Camera auto-scroll
        cam_x = min(cam_x + CAM_VEL_N2, WORLD_W - ANCHO)
        p.x = max(p.x, cam_x + 2)

        stdscr.clear()
        h, w = stdscr.getmaxyx()

        # HUD
        dibujar_hud(stdscr, 2, p.vidas, p.recarga, puntos, p.armado)
        if malware['vivo']:
            barra = '\u2588' * malware['hp'] + '\u2591' * (5 - malware['hp'])
            safestr(stdscr, 0, 42, '\xa7MALWARE\xa7[{}]'.format(barra),
                    curses.color_pair(6) | curses.A_BOLD)
        if msg_t > 0:
            safestr(stdscr, 1, 0, msg, curses.color_pair(6) | curses.A_BOLD)
            msg_t -= 1

        # Abismo
        abyss = ('~\u2248' * (ANCHO // 2 + 1))[:ANCHO]
        safestr(stdscr, ALTO, 0, abyss, curses.color_pair(7))
        safestr(stdscr, ALTO + 1, 0, '\u2593' * ANCHO, curses.color_pair(7))

        # Fondo: bits corruptos
        rng2 = random.Random(tick // 6)
        for _ in range(8):
            by = rng2.randint(TECHO + 1, ALTO - 1)
            bx = rng2.randint(0, ANCHO - 1)
            safestr(stdscr, by, bx, rng2.choice(['0', '1', '.', ':']),
                    curses.color_pair(8))

        # Fondo calaveras
        dibujar_fondo_calaveras(stdscr, tick, ANCHO, ALTO - 1, cam_x)

        # Plataformas
        dibujar_plats(stdscr, plats, curses.color_pair(5), cam_x)

        # Nubes mas rapidas
        if tick % 2 == 0:
            for n in nubes:
                n['wx'] -= n['vel']
                if n['wx'] + NUBE_W < cam_x:
                    n['wx'] = cam_x + ANCHO + random.randint(1, 8)
                    n['y'] = random.randint(TECHO, 8)
        dibujar_nubes(stdscr, nubes, tick, curses.color_pair(2), cam_x)

        # Armas 'f'
        for a in armas:
            if not a['recogida']:
                sax = ws(a['wx'])
                if 0 <= sax < ANCHO:
                    SPR.draw_sprite(stdscr._screen, 'WEAPON_F', tick % 2, sax * CELL_W, int(a['wy']) * CELL_H)
                if abs(p.x - a['wx']) < 2 and abs(p.y - a['wy']) < 2:
                    p.armado = True
                    a['recogida'] = True
                    msg = '\xa1ARMA F recogida! Z=disparar'; msg_t = 50

        # Enemigos § (persiguen al jugador en world coords)
        vivos = []
        for e in enemigos:
            if not e['vivo']:
                continue
            if tick % 3 == 0:
                e['wx'] += 0.45 if e['wx'] < p.x else -0.45
            arrow = '\u2192' if e['wx'] < p.x else '\u2190'
            sex = ws(e['wx'])
            if 0 <= sex < ANCHO - 1:
                SPR.draw_sprite(stdscr._screen, 'ENEMY_CHASER', tick % 2, sex * CELL_W, (int(e['wy']) - 1) * CELL_H)
            if abs(p.x - e['wx']) < 2 and abs(p.y - e['wy']) < 2 and p.inv == 0:
                if p.recarga > 0:
                    e['vivo'] = False
                    partes += explosion(ws(e['wx']), e['wy'], color=4)
                    msg = '\xa1\xa7 ELIMINADO! +15'; msg_t = 40; puntos += 15
                    continue
                else:
                    p.vidas -= 1; p.inv = 90
                    if p.vidas <= 0:
                        p.x = float(ws(p.x))
                        p.morir()
                        animacion_muerte_lava(stdscr, p)
                        return ('game_over', puntos)
                    msg = '\xa1DA\xd1O! {}♥'.format(p.vidas); msg_t = 40
            vivos.append(e)
        enemigos[:] = vivos

        # Fight punch hitbox (nivel2)
        if p.fight_t == 12:
            for e in enemigos:
                if e.get('vivo', False) and abs(p.x - e['wx']) < 3 and abs(p.y - e['wy']) < 1:
                    e['vivo'] = False
                    partes += explosion(ws(e['wx']), e['wy'], color=4)
                    puntos += 20
                    msg = '\xa1PUNETAZO! +20'; msg_t = 40

        # Enemigos ! aleatorios
        if tick % 70 == 0:
            enemigos.append({
                'tipo': '!', 'wx': float(cam_x + random.randint(5, ANCHO - 5)),
                'wy': float(random.randint(TECHO + 2, ALTO - 3)), 'vivo': True
            })
        for e in [x for x in enemigos if x['tipo'] == '!']:
            sex = ws(e['wx'])
            if 0 <= sex < ANCHO:
                SPR.draw_sprite(stdscr._screen, 'ENEMY_BANG', tick % 2, sex * CELL_W, (int(e['wy']) - 1) * CELL_H)
            if abs(p.x - e['wx']) < 2 and abs(p.y - e['wy']) < 2 and p.inv == 0:
                p.vidas -= 1; p.inv = 80
                e['vivo'] = False
                if p.vidas <= 0:
                    p.x = float(ws(p.x))
                    p.morir()
                    animacion_muerte_lava(stdscr, p)
                    return ('game_over', puntos)
        enemigos[:] = [e for e in enemigos if e.get('vivo', True)]

        # §MALWARE§ — se mueve y dispara
        if malware['vivo']:
            mal_t += 1
            malware['wx'] += malware['dir'] * 0.25
            if malware['wx'] > 270 or malware['wx'] < 250:
                malware['dir'] *= -1
            smx = ws(malware['wx'])
            if -BOSS_W < smx < ANCHO:
                dibujar_malware(stdscr, max(0, smx), int(malware['wy']), malware['hp'], tick)
            # Proyectiles triple cada 2.5s
            if mal_t % 50 == 0:
                for i in range(3):
                    proyectiles.append({
                        'wx': float(malware['wx'] - i * 2),
                        'wy': float(malware['wy'] + i * 0.5),
                        'vx': -1.4, 'vy': random.uniform(-0.05, 0.05)
                    })
            # Golpe: solo en modo recarga + caer encima
            if (p.recarga > 0 and p.vy > 0 and
                    abs(p.x - malware['wx']) < BOSS_W and
                    abs(p.y - malware['wy']) < 2):
                malware['hp'] -= 1
                p.vy = FUERZA_SALTO
                partes += explosion(ws(malware['wx']) + 4, malware['wy'], color=4)
                aplicar_splash(p, b['wx'], b['wy'], partes)
                puntos += 30
                msg = '\xa1MALWARE DA\xd1ADO! HP:{}  +30pts'.format(malware['hp']); msg_t = 60
                if malware['hp'] <= 0:
                    malware['vivo'] = False
                    for dx in range(-3, 4):
                        partes += explosion(ws(malware['wx']) + 4 + dx,
                                            malware['wy'] + random.choice([-1, 0, 1]),
                                            color=random.choice([1, 4, 6, 7]))
                    return ('nivel_sig', puntos)

        # Proyectiles del malware
        activos = []
        for pr in proyectiles:
            pr['wx'] += pr['vx']; pr['wy'] += pr['vy']
            spx = ws(pr['wx'])
            if 0 <= spx < ANCHO and TECHO < pr['wy'] < ALTO:
                safestr(stdscr, int(pr['wy']), spx, '\xbb',
                        curses.color_pair(7) | curses.A_BOLD)
                if abs(p.x - pr['wx']) < 2 and abs(p.y - pr['wy']) < 2 and p.inv == 0:
                    if p.recarga == 0:
                        p.vidas -= 1; p.inv = 80
                        partes += explosion(ws(p.x), p.y, color=7)
                        if p.vidas <= 0:
                            p.x = float(ws(p.x))
                            p.morir()
                            animacion_muerte_lava(stdscr, p)
                            return ('game_over', puntos)
                    continue  # projectile consumed
                activos.append(pr)
        proyectiles[:] = activos

        # Balas del jugador
        balas_vivas = []
        for b in balas:
            b['wx'] += b['vx']
            b['vida'] -= 1
            bsx = ws(b['wx'])
            # Explotar al expirar o salir de pantalla
            if b['vida'] <= 0 or bsx < 0 or bsx >= ANCHO:
                edge_x = max(0, min(ANCHO - 1, bsx))
                partes += explosion(edge_x, b['wy'])
                aplicar_splash(p, b['wx'], b['wy'], partes)
                continue

            hit = False
            # Colision con enemigos §
            for e in [x for x in enemigos if x['vivo'] and x['tipo'] == '\xa7']:
                if abs(b['wx'] - e['wx']) < 2 and abs(b['wy'] - e['wy']) < 2:
                    partes += explosion(bsx, b['wy'])
                    aplicar_splash(p, b['wx'], b['wy'], partes)
                    e['vivo'] = False
                    puntos += 15
                    msg = '\xa1\xa7 ELIMINADO! +15'; msg_t = 40
                    hit = True
                    break
            # Colision con malware
            if not hit and malware['vivo']:
                if (abs(b['wx'] - malware['wx']) < BOSS_W and
                        abs(b['wy'] - malware['wy']) < 3):
                    malware['hp'] -= 1
                    partes += explosion(bsx, b['wy'], color=4)
                    aplicar_splash(p, b['wx'], b['wy'], partes)
                    puntos += 30
                    msg = '\xa1MALWARE DA\xd1ADO! HP:{}  +30pts'.format(malware['hp']); msg_t = 60
                    if malware['hp'] <= 0:
                        malware['vivo'] = False
                        for dx in range(-3, 4):
                            partes += explosion(ws(malware['wx']) + 4 + dx,
                                                malware['wy'] + random.choice([-1, 0, 1]),
                                                color=random.choice([1, 4, 6, 7]))
                        return ('nivel_sig', puntos)
                    hit = True
            # Colision con plataforma
            if not hit:
                for (x1, x2, py) in plats:
                    if x1 <= int(b['wx']) < x2 and b['wy'] >= py:
                        partes += explosion(bsx, b['wy'])
                        aplicar_splash(p, b['wx'], b['wy'], partes)
                        hit = True
                        break
            if not hit:
                SPR.draw_sprite(stdscr._screen, 'BULLET', tick % 2, bsx * CELL_W, int(b['wy']) * CELL_H)
                balas_vivas.append(b)
        balas[:] = balas_vivas

        # Particulas
        partes = [pt for pt in partes if pt.update()]
        for pt in partes:
            pt.draw(stdscr)

        # Personaje — sprite 8-bit
        if aterr > 0:
            aterr -= 1
            p_state = 'land'; p_frame = 0
        elif p.fight_t > 0:
            p_state = 'fight'; p_frame = (15 - p.fight_t) // 5
        elif not p.suelo:
            p_state = 'jump' if p.vy < 0 else 'fall'; p_frame = 0
        elif p.corriendo:
            p_state = 'run'; p_frame = (tick // 3) % 4
        else:
            p_state = 'walk'; p_frame = (tick // 5) % 4
        color_override = (255, 60, 60) if p.recarga > 0 else None
        if p.inv > 0 and tick % 4 < 2:
            color_override = (255, 80, 80)
        iy = int(round(p.y))
        px_pixel = ws(p.x) * CELL_W
        py_pixel = iy * CELL_H
        SPR.draw_player(stdscr._screen, p_state, p_frame, px_pixel, py_pixel, color_override)

        # Aura de recarga
        if p.recarga > 0 and tick % 2 == 0:
            aura_ch = random.choice(['*', '\xb0', '+'])
            safestr(stdscr, iy, ws(p.x) + random.choice([-1, 1]),
                    aura_ch, curses.color_pair(1))

        # Lanzallamas (tecla X mantenida)
        keys_pg_draw = pygame.key.get_pressed()
        if keys_pg_draw[pygame.K_x] and p.armado:
            p.llamas = True
            p.llama_t += 1
            dir_sign = p.dir
            for dist in range(1, 21):
                fire_wx = p.x + dist * dir_sign
                fire_sx = ws(fire_wx)
                if fire_sx < 0 or fire_sx >= ANCHO:
                    break
                fire_h = (dist // 5) + 1
                for row_off in range(fire_h):
                    fy = int(p.y) - row_off
                    if fy < 0:
                        continue
                    ch = random.choice(['~', '^', '*', '\xb0', '`', ',', 'v', '|'])
                    if dist < 5:
                        col = random.choice([curses.color_pair(1), curses.color_pair(7)])
                    elif dist < 10:
                        col = random.choice([curses.color_pair(7), curses.color_pair(4)])
                    elif dist < 15:
                        col = random.choice([curses.color_pair(4), curses.color_pair(2)])
                    else:
                        col = random.choice([curses.color_pair(2), curses.color_pair(3)])
                    safestr(stdscr, fy, fire_sx, ch, col | curses.A_BOLD)
                    for e in [x for x in enemigos if x.get('vivo', False)]:
                        if int(e['wx'] - cam_x) == fire_sx and int(e['wy']) == fy:
                            e['vivo'] = False
                            puntos += 5
                            partes += explosion(fire_sx, fy, color=7)
        else:
            p.llamas = False
            p.llama_t = 0

        stdscr.refresh()

        # Input — nivel 2 permite mover en el aire
        p.corriendo = False
        keys_pg = pygame.key.get_pressed()
        if keys_pg[pygame.K_RIGHT]:
            p.dir = 1
            vel = VEL_RUN if (keys_pg[pygame.K_LSHIFT] or keys_pg[pygame.K_RSHIFT]) else VEL_WALK
            if vel > VEL_WALK:
                p.corriendo = True
            p.x = min(p.x + vel, float(WORLD_W - 1))
        elif keys_pg[pygame.K_LEFT]:
            p.dir = -1
            vel = VEL_RUN if (keys_pg[pygame.K_LSHIFT] or keys_pg[pygame.K_RSHIFT]) else VEL_WALK
            if vel > VEL_WALK:
                p.corriendo = True
            p.x = max(p.x - vel, cam_x + 2.0)
        key = stdscr.getch()
        if key == ord(' ') and p.suelo:
            p.vy = SALTO_N2; p.vx = p.dir * 0.5; p.suelo = False
            partes += [Particula(ws(p.x), p.y + 1, random.choice(['`', "'"]),
                                  random.uniform(-0.4, 0.4), 0.1, 6, 4)
                       for _ in range(4)]
        elif key == ord('z'):
            b = p.disparar()
            if b:
                balas.append(b)
        elif key == ord('f') and p.fight_t == 0:
            p.fight_t = 15
        elif key == ord('q'):
            return ('quit', puntos)

        # Fisica
        prev_y = p.y; p.vy += GRAV_N2; p.y += p.vy
        if not p.suelo:
            p.x = max(cam_x + 2.0, min(float(WORLD_W - 1), p.x + p.vx))
        p.suelo = False
        # Fricción horizontal en plataforma
        if p.suelo and abs(p.vx) > 0.05:
            p.vx *= 0.75
        elif p.suelo:
            p.vx = 0.0

        if p.y < TECHO:
            p.y, p.vy = float(TECHO), 0.0
        if p.y > ALTO:
            p.vidas -= 1
            if p.vidas <= 0:
                p.x = float(ws(p.x))
                p.morir()
                animacion_muerte_lava(stdscr, p)
                return ('game_over', puntos)
            p.x = cam_x + 3.0
            p.y, p.vy, p.vx, p.suelo = 18.0, 0.0, 0.0, True
            partes += explosion(ws(p.x), ALTO, color=7)
            msg = '\xa1LAVA! -{} HP \u2665{}'.format(1, p.vidas); msg_t = 50
        elif p.vy >= 0:
            pc_y = plat_col(prev_y, p.y, p.x, plats)
            if pc_y is not None:
                aterr = 4
                partes += polvo_aterrizaje(ws(p.x), pc_y)
                p.y, p.vy, p.vx, p.suelo = pc_y, 0.0, 0.0, True

        if en_nube(p.x, p.y, nubes):
            p.recarga = RECARGA_MAX
        elif p.recarga > 0:
            p.recarga -= 1
        if p.inv > 0:
            p.inv -= 1
        if p.disparo_t > 0:
            p.disparo_t -= 1
        if p.fight_t > 0:
            p.fight_t -= 1

        tick += 1
        time.sleep(FPS)

# ─────────────────────────────────────────────────
#  PANTALLA DE TRANSICION
# ─────────────────────────────────────────────────
def pantalla_transicion(stdscr, nivel_num, titulo):
    """Pantalla animada entre niveles."""
    colores_nivel = {1: 3, 2: 6, 3: 1, 4: 1, 5: 7}
    color = colores_nivel.get(nivel_num, 6)
    lineas = [
        '',
        '  N I V E L  {}  '.format(nivel_num),
        '',
        '  {}  '.format(titulo),
        '',
        '  \xa1Preparate!',
        '',
        '  \u2014 Presiona cualquier tecla \u2014',
    ]
    stdscr.nodelay(False)
    for frame in range(120):
        stdscr.clear()
        h, w = stdscr.getmaxyx()
        for i, l in enumerate(lineas):
            attr = curses.color_pair(color) | curses.A_BOLD
            if i == 1 and (frame // 8) % 2 == 0:
                attr |= curses.A_BLINK
            safestr(stdscr, h // 2 - 4 + i, max(0, w // 2 - len(l) // 2), l, attr)
        stdscr.refresh()
        time.sleep(0.03)
        key = stdscr.getch()
        if key != -1:
            break
    stdscr.nodelay(True)

# ─────────────────────────────────────────────────
#  NIVEL 3 — Firewall Infernal
# ─────────────────────────────────────────────────
def nivel3(stdscr):
    curses.set_bg_color(90, 80, 0)
    SUELO = 16
    world_w = 320
    cam_vel = 0.55
    cam_x = 0.0

    def ws(wx): return int(wx - cam_x)

    plats = [
        (10, 18, 12), (30, 38, 9), (55, 63, 14), (80, 88, 7),
        (100, 108, 11), (125, 133, 14), (148, 156, 9),
        (170, 178, 13), (195, 203, 7), (220, 228, 11),
        (245, 253, 14), (268, 276, 9), (290, 298, 12),
    ]
    nubes = gen_nubes(6, 2)
    p = Jugador(3, SUELO)
    partes = []
    msg = ''; msg_t = 0; aterr = 0; tick = 0; puntos = 0
    balas = []
    mal_t = 0
    proyectiles = []

    enemigos = [
        {'tipo': '%',   'wx':  40.0, 'wy': float(SUELO), 'vx':  0.7, 'vy': 0.0, 'vivo': True, 'timer': 0},
        {'tipo': '\xa7','wx':  70.0, 'wy':  9.0,         'vivo': True},
        {'tipo': '%',   'wx': 100.0, 'wy': float(SUELO), 'vx': -0.7, 'vy': 0.0, 'vivo': True, 'timer': 0},
        {'tipo': '\xa7','wx': 145.0, 'wy': 11.0,         'vivo': True},
        {'tipo': '%',   'wx': 185.0, 'wy': float(SUELO), 'vx':  0.7, 'vy': 0.0, 'vivo': True, 'timer': 0},
        {'tipo': '\xa7','wx': 215.0, 'wy':  9.0,         'vivo': True},
        {'tipo': '%',   'wx': 255.0, 'wy': float(SUELO), 'vx': -0.7, 'vy': 0.0, 'vivo': True, 'timer': 0},
    ]
    jefe = {'wx': 290.0, 'wy': 6.0, 'hp': 4, 'vivo': True, 'dir': 1}
    armas = [
        {'wx':  35.0, 'wy': float(SUELO), 'recogida': False},
        {'wx': 150.0, 'wy': 11.0,         'recogida': False},
    ]
    armas_s = [
        {'wx':  90.0, 'wy': float(SUELO), 'recogida': False},
        {'wx': 230.0, 'wy': 9.0,          'recogida': False},
    ]
    balas_s = []

    while True:
        cam_x = min(cam_x + cam_vel, world_w - ANCHO)
        p.x = max(p.x, cam_x + 2)

        stdscr.clear()
        h, w = stdscr.getmaxyx()

        dibujar_hud(stdscr, 3, p.vidas, p.recarga, puntos, p.armado)
        if jefe['vivo']:
            barra = '\u2588' * jefe['hp'] + '\u2591' * (4 - jefe['hp'])
            safestr(stdscr, 0, 42, '[FIREWALL][{}]'.format(barra),
                    curses.color_pair(1) | curses.A_BOLD)
        if p.armado_s:
            safestr(stdscr, 0, ANCHO - 12, '[S] Desinfect',
                    curses.color_pair(2) | curses.A_BOLD)
        if msg_t > 0:
            safestr(stdscr, 1, 0, msg, curses.color_pair(6) | curses.A_BOLD)
            msg_t -= 1

        suelo_txt = ('\u2550\u2584' * (ANCHO // 2 + 1))[:ANCHO]
        safestr(stdscr, SUELO + 1, 0, suelo_txt, curses.color_pair(1))
        safestr(stdscr, SUELO + 2, 0, '\u2593' * ANCHO, curses.color_pair(1))

        dibujar_fondo_rayos(stdscr, tick, ANCHO, SUELO, cam_x)
        dibujar_plats(stdscr, plats, curses.color_pair(1), cam_x)

        if tick % 3 == 0:
            for n in nubes:
                n['wx'] -= n['vel']
                if n['wx'] + NUBE_W < cam_x:
                    n['wx'] = cam_x + ANCHO + random.randint(2, 10)
                    n['y'] = random.randint(TECHO, 6)
        dibujar_nubes(stdscr, nubes, tick, curses.color_pair(1), cam_x)

        for a in armas:
            if not a['recogida']:
                sax = ws(a['wx'])
                if 0 <= sax < ANCHO:
                    SPR.draw_sprite(stdscr._screen, 'WEAPON_F', tick % 2, sax * CELL_W, int(a['wy']) * CELL_H)
                if abs(p.x - a['wx']) < 2 and abs(p.y - a['wy']) < 2:
                    p.armado = True; a['recogida'] = True
                    msg = '\xa1ARMA F recogida! Z=disparar'; msg_t = 50

        # Arma 'S' — desinfectador (nivel3)
        for a in armas_s:
            if not a['recogida']:
                sax = ws(a['wx'])
                if 0 <= sax < ANCHO:
                    safestr(stdscr, int(a['wy']), sax, 'S',
                            curses.color_pair(2) | curses.A_BOLD)
                    safestr(stdscr, int(a['wy']) + 1, sax, '\u25bc',
                            curses.color_pair(2))
                if abs(p.x - a['wx']) < 2 and abs(p.y - a['wy']) < 2:
                    p.armado_s = True
                    a['recogida'] = True
                    msg = '\xa1DESINFECTADOR recogido! S=usar'; msg_t = 50

        # Proyectiles desinfectador (balas_s) nivel3
        balas_s_vivas = []
        for bs in balas_s:
            bs['wx'] += bs['vx']
            bs['vida'] -= 1
            bsx = ws(bs['wx'])
            if bs['vida'] <= 0 or bsx < 0 or bsx >= ANCHO:
                continue
            hit_s = False
            for e in [x for x in enemigos if x.get('vivo', False) and x['tipo'] == '%'
                      and not x.get('desinfectado', False)]:
                if abs(bs['wx'] - e['wx']) < 2 and abs(bs['wy'] - e['wy']) < 2:
                    e['desinfectado'] = True
                    e['golpes_restantes'] = 3
                    e['golpe_cd'] = 0
                    e['vx'] = 0.0
                    partes += [Particula(bsx, int(e['wy']), random.choice(['+', '*', 'o']),
                                         random.uniform(-0.3, 0.3), -0.2, 8, 2)
                                for _ in range(5)]
                    msg = '\xa1ZOMBIE LIBERADO!'; msg_t = 50
                    hit_s = True
                    break
            if not hit_s:
                safestr(stdscr, int(bs['wy']), bsx, '\u00b7',
                        curses.color_pair(2) | curses.A_BOLD)
                balas_s_vivas.append(bs)
        balas_s[:] = balas_s_vivas



        # Fight punch hitbox
        if p.fight_t == 12:
            for e in enemigos:
                if e.get('vivo', False) and abs(p.x - e['wx']) < 3 and abs(p.y - e['wy']) < 1:
                    e['vivo'] = False
                    partes += explosion(ws(e['wx']), e['wy'], color=4)
                    puntos += 20
                    msg = '\xa1PUNETAZO! +20'; msg_t = 40

        vivos = []
        for e in enemigos:
            if not e.get('vivo', True):
                continue
            t = e['tipo']
            if t == '%' and e.get('desinfectado', False):
                # Zombie aliado nivel3: busca enemigo más cercano
                targets = [x for x in enemigos if x.get('vivo', False) and not x.get('desinfectado', False)]
                sex = ws(e['wx'])
                if targets:
                    nearest = min(targets, key=lambda x: abs(x['wx'] - e['wx']))
                    dx = nearest['wx'] - e['wx']
                    if abs(dx) > 1.5:
                        e['wx'] += 0.9 * (1 if dx > 0 else -1)
                    e['golpe_cd'] = e.get('golpe_cd', 0) - 1
                    if abs(dx) <= 2.0 and e.get('golpe_cd', 0) <= 0:
                        nearest['vivo'] = False
                        nsx = ws(nearest['wx'])
                        partes += explosion(nsx, nearest['wy'], color=2)
                        e['golpes_restantes'] = e.get('golpes_restantes', 3) - 1
                        e['golpe_cd'] = 25
                        msg = '\xa1ZOMBIE ALIADO golpea! +5'; msg_t = 40; puntos += 5
                        if e['golpes_restantes'] <= 0:
                            e['vivo'] = False
                            partes += explosion(sex, e['wy'], color=2)
                            continue
                else:
                    e['vivo'] = False
                    continue
                if 0 <= sex < ANCHO:
                    safestr(stdscr, int(e['wy']), sex, 'D',
                            curses.color_pair(2) | curses.A_BOLD)
                vivos.append(e)
                continue

            if t == '%':
                e['wx'] += e['vx']
                if e['wx'] <= 0 or e['wx'] >= world_w - 1:
                    e['vx'] *= -1
                sex = ws(e['wx'])
                if 0 <= sex < ANCHO:
                    SPR.draw_sprite(stdscr._screen, 'ENEMY_ZOMBIE', tick % 2, sex * CELL_W, (int(e['wy']) - 1) * CELL_H)
            elif t == '\xa7':
                dist = abs(e['wx'] - p.x)
                # Velocidad base; sprint cuando está cerca
                vel_chase = 1.1 if dist < 8 else 0.7
                if tick % 3 == 0:
                    e['wx'] += vel_chase if e['wx'] < p.x else -vel_chase
                sex = ws(e['wx'])
                if 0 <= sex < ANCHO - 1:
                    SPR.draw_sprite(stdscr._screen, 'ENEMY_CHASER', tick % 2, sex * CELL_W, (int(e['wy']) - 1) * CELL_H)
            elif t == '!':
                e['wx'] += e.get('vx', -1.3)
                sex = ws(e['wx'])
                if sex < 0 or sex >= ANCHO:
                    continue
                SPR.draw_sprite(stdscr._screen, 'ENEMY_BANG', tick % 2, sex * CELL_W, (int(e['wy']) - 1) * CELL_H)
            sex = ws(e['wx'])
            if abs(p.x - e['wx']) < 2 and abs(p.y - e['wy']) < 2 and p.inv == 0 and not p.muerto:
                if t == '!':
                    p.vidas -= 1; p.inv = 80
                    msg = '\xa1DA\xd1O! {}♥'.format(p.vidas); msg_t = 40
                    if p.vidas <= 0:
                        p.x = float(ws(p.x)); p.morir()
                        animacion_muerte(stdscr, p, SUELO); return ('game_over', puntos)
                    continue
                elif p.recarga > 0:
                    e['vivo'] = False
                    partes += explosion(sex, e['wy'], color=4)
                    msg = '\xa1ELIMINADO! +10'; msg_t = 40; puntos += 10
                    continue
                else:
                    p.vidas -= 1; p.inv = 90
                    msg = '\xa1DA\xd1O! {}♥'.format(p.vidas); msg_t = 40
                    if p.vidas <= 0:
                        p.x = float(ws(p.x)); p.morir()
                        animacion_muerte(stdscr, p, SUELO); return ('game_over', puntos)
            vivos.append(e)
        enemigos[:] = vivos

        # Jefe [FIREWALL]
        if jefe['vivo']:
            mal_t += 1
            jefe['wx'] += jefe['dir'] * 0.35
            if jefe['wx'] > 300 or jefe['wx'] < 280:
                jefe['dir'] *= -1
            sjx = ws(jefe['wx'])
            if -12 < sjx < ANCHO:
                col = curses.color_pair(7) | curses.A_BOLD if (jefe['hp'] <= 2 and tick % 4 < 2) else curses.color_pair(1) | curses.A_BOLD
                safestr(stdscr, int(jefe['wy']),     max(0, sjx), '[FIREWALL]', col)
                safestr(stdscr, int(jefe['wy']) + 1, max(0, sjx), '|  >>>   |', col)
            # Projectile every 90 ticks
            if mal_t % 90 == 0:
                enemigos.append({'tipo': '!', 'wx': float(jefe['wx']),
                                 'wy': float(jefe['wy']), 'vx': -1.3, 'vy': 0.0,
                                 'vivo': True, 'timer': 0})
            # Hit: stomp
            if (p.vy > 0 and abs(p.x - (jefe['wx'] + 4)) < 6 and
                    abs(p.y - jefe['wy']) < 2):
                jefe['hp'] -= 1; p.vy = FUERZA_SALTO
                partes += explosion(ws(jefe['wx'] + 4), jefe['wy'], color=1)
                aplicar_splash(p, b['wx'], b['wy'], partes)
                puntos += 30
                msg = '[FIREWALL] HP:{}  +30pts'.format(jefe['hp']); msg_t = 50
                if jefe['hp'] <= 0:
                    jefe['vivo'] = False
                    for dx in range(-3, 4):
                        partes += explosion(ws(jefe['wx']) + 4 + dx, jefe['wy'], color=random.choice([1, 7]))
                        aplicar_splash(p, b['wx'], b['wy'], partes)
                    msg = '\xa1[FIREWALL] DESTRUIDO!'; msg_t = 90

        live_reg = [e for e in enemigos if e.get('vivo') and e['tipo'] in ('%', '\xa7')]
        if not jefe['vivo'] and not live_reg:
            for _ in range(20):
                stdscr.clear()
                safestr(stdscr, SUELO // 2, ANCHO // 2 - 12,
                        '>> CARGANDO NIVEL 4... <<',
                        curses.color_pair(4) | curses.A_BOLD)
                for pt in partes:
                    pt.update()
                    pt.draw(stdscr)
                stdscr.refresh(); time.sleep(0.05)
            return ('nivel_sig', puntos)

        balas_vivas = []
        for b in balas:
            b['wx'] += b['vx']; b['vida'] -= 1
            bsx = ws(b['wx'])
            # Explotar al expirar o salir de pantalla
            if b['vida'] <= 0 or bsx < 0 or bsx >= ANCHO:
                edge_x = max(0, min(ANCHO - 1, bsx))
                partes += explosion(edge_x, b['wy'])
                aplicar_splash(p, b['wx'], b['wy'], partes)
                continue
            hit = False
            for e in [x for x in enemigos if x.get('vivo')]:
                if abs(b['wx'] - e['wx']) < 2 and abs(b['wy'] - e['wy']) < 2:
                    partes += explosion(bsx, b['wy']); e['vivo'] = False
                    aplicar_splash(p, b['wx'], b['wy'], partes)
                    puntos += 10; msg = '\xa1ELIMINADO! +10'; msg_t = 40; hit = True; break
            if not hit and jefe['vivo']:
                if abs(b['wx'] - jefe['wx']) < 10 and abs(b['wy'] - jefe['wy']) < 2:
                    jefe['hp'] -= 1; partes += explosion(bsx, b['wy'], color=1)
                    puntos += 30; msg = '[FIREWALL] HP:{}  +30pts'.format(jefe['hp']); msg_t = 50
                    if jefe['hp'] <= 0:
                        jefe['vivo'] = False
                        for dx in range(-3, 4):
                            partes += explosion(ws(jefe['wx']) + 4 + dx, jefe['wy'], color=random.choice([1, 7]))
                            aplicar_splash(p, b['wx'], b['wy'], partes)
                        msg = '\xa1[FIREWALL] DESTRUIDO!'; msg_t = 90
                    hit = True
            if not hit:
                for (x1, x2, py) in plats:
                    if x1 <= int(b['wx']) < x2 and b['wy'] >= py:
                        partes += explosion(bsx, b['wy']); hit = True; break
                        aplicar_splash(p, b['wx'], b['wy'], partes)
            if not hit:
                SPR.draw_sprite(stdscr._screen, 'BULLET', tick % 2, bsx * CELL_W, int(b['wy']) * CELL_H)
                balas_vivas.append(b)
        balas[:] = balas_vivas

        partes = [pt for pt in partes if pt.update()]
        for pt in partes:
            pt.draw(stdscr)

        # State priority
        if aterr > 0:
            aterr -= 1; p_state = 'land'; p_frame = 0
        elif p.fight_t > 0:
            p_state = 'fight'; p_frame = (15 - p.fight_t) // 5
        elif not p.suelo:
            p_state = 'jump' if p.vy < 0 else 'fall'; p_frame = 0
        elif p.corriendo:
            p_state = 'run'; p_frame = (tick // 3) % 4
        else:
            p_state = 'walk'; p_frame = (tick // 5) % 4
        color_override = (255, 60, 60) if p.recarga > 0 else None
        if p.inv > 0 and tick % 4 < 2:
            color_override = (255, 80, 80)
        iy = int(round(p.y))
        px_pixel = ws(p.x) * CELL_W
        py_pixel = iy * CELL_H
        SPR.draw_player(stdscr._screen, p_state, p_frame, px_pixel, py_pixel, color_override)

        if p.recarga > RECARGA_MAX // 2 and tick % 3 == 0:
            safestr(stdscr, iy + random.choice([-1, 0]),
                    ws(p.x) + random.choice([-1, 1]),
                    random.choice(['*', '\xb0', '~']), curses.color_pair(1))

        # Lanzallamas (tecla X mantenida)
        keys_pg_draw = pygame.key.get_pressed()
        if keys_pg_draw[pygame.K_x] and p.armado:
            p.llamas = True
            p.llama_t += 1
            dir_sign = p.dir
            for dist in range(1, 21):
                fire_wx = p.x + dist * dir_sign
                fire_sx = ws(fire_wx)
                if fire_sx < 0 or fire_sx >= ANCHO:
                    break
                fire_h = (dist // 5) + 1
                for row_off in range(fire_h):
                    fy = int(p.y) - row_off
                    if fy < 0:
                        continue
                    ch = random.choice(['~', '^', '*', '\xb0', '`', ',', 'v', '|'])
                    if dist < 5:
                        col = random.choice([curses.color_pair(1), curses.color_pair(7)])
                    elif dist < 10:
                        col = random.choice([curses.color_pair(7), curses.color_pair(4)])
                    elif dist < 15:
                        col = random.choice([curses.color_pair(4), curses.color_pair(2)])
                    else:
                        col = random.choice([curses.color_pair(2), curses.color_pair(3)])
                    safestr(stdscr, fy, fire_sx, ch, col | curses.A_BOLD)
                    for e in [x for x in enemigos if x.get('vivo', False)]:
                        if int(e['wx'] - cam_x) == fire_sx and int(e['wy']) == fy:
                            e['vivo'] = False
                            puntos += 5
                            partes += explosion(fire_sx, fy, color=7)
        else:
            p.llamas = False
            p.llama_t = 0

        stdscr.refresh()

        p.corriendo = False
        keys_pg = pygame.key.get_pressed()
        if keys_pg[pygame.K_RIGHT]:
            p.dir = 1
            vel = 2.7 if (keys_pg[pygame.K_LSHIFT] or keys_pg[pygame.K_RSHIFT]) else 1.5
            if vel > 1.5: p.corriendo = True
            if p.suelo:
                p.x = min(p.x + vel, float(world_w - 1))
        elif keys_pg[pygame.K_LEFT]:
            p.dir = -1
            vel = 2.7 if (keys_pg[pygame.K_LSHIFT] or keys_pg[pygame.K_RSHIFT]) else 1.5
            if vel > 1.5: p.corriendo = True
            if p.suelo:
                p.x = max(p.x - vel, cam_x + 2.0)
        key = stdscr.getch()
        if key == ord(' ') and p.suelo:
            p.vy = FUERZA_SALTO; p.vx = p.dir * 0.9; p.suelo = False
            partes += [Particula(ws(p.x), p.y + 1, random.choice(['`', "'"]),
                                  random.uniform(-0.4, 0.4), 0.1, 6, 4) for _ in range(4)]
        elif key == ord('z'):
            b = p.disparar()
            if b: balas.append(b)
        elif key == ord('s'):
            bs = p.disparar_s()
            if bs: balas_s.append(bs)
        elif key == ord('f') and p.fight_t == 0:
            p.fight_t = 15
        elif key == ord('q'):
            return ('quit', puntos)

        prev_y = p.y; p.vy += GRAVEDAD; p.y += p.vy
        if not p.suelo:
            p.x = max(cam_x + 2.0, min(float(world_w - 1), p.x + p.vx))
        p.suelo = False

        if p.y < TECHO:
            p.y, p.vy = float(TECHO), 0.0
        if p.y >= SUELO:
            if not p.suelo:
                aterr = 4; partes += polvo_aterrizaje(ws(p.x), SUELO)
            p.y, p.vy, p.vx, p.suelo = float(SUELO), 0.0, 0.0, True
        elif p.vy >= 0:
            pc_y = plat_col(prev_y, p.y, p.x, plats)
            if pc_y is not None:
                aterr = 4; partes += polvo_aterrizaje(ws(p.x), pc_y)
                p.y, p.vy, p.vx, p.suelo = pc_y, 0.0, 0.0, True

        if en_nube(p.x, p.y, nubes):
            p.recarga = RECARGA_MAX
        elif p.recarga > 0:
            p.recarga -= 1
        if p.inv > 0: p.inv -= 1
        if p.disparo_t > 0: p.disparo_t -= 1
        if p.disparo_s_t > 0: p.disparo_s_t -= 1
        if p.fight_t > 0: p.fight_t -= 1

        tick += 1
        time.sleep(FPS)

# ─────────────────────────────────────────────────
#  NIVEL 4 — RAM Corrupta
# ─────────────────────────────────────────────────
def nivel4(stdscr):
    curses.set_bg_color(120, 50, 0)
    SUELO_ALTO = ALTO
    world_w = 350
    cam_vel = 0.65
    cam_x = 0.0

    def ws(wx): return int(wx - cam_x)

    plats = [
        (0, 22, 18), (20, 26, 14), (38, 44, 10), (56, 62, 7),
        (74, 80, 14), (92, 98, 18), (110, 116, 11), (128, 134, 7),
        (146, 152, 14), (164, 170, 18), (182, 188, 11), (200, 206, 7),
        (218, 224, 14), (236, 242, 10), (254, 260, 7), (272, 278, 14),
        (290, 296, 10), (308, 314, 7), (326, 332, 14),
    ]
    nubes = gen_nubes(8, 3)
    p = Jugador(3, 18); p.suelo = True
    partes = []
    msg = ''; msg_t = 0; aterr = 0; tick = 0; puntos = 0
    balas = []; proyectiles = []; mal_t = 0

    jefe = {'wx': 310.0, 'wy': 8.0, 'hp': 4, 'vivo': True, 'dir': 1}
    enemigos = [
        {'tipo': '\xa7', 'wx':  25.0, 'wy': 14.0, 'vivo': True},
        {'tipo': '\xa7', 'wx':  65.0, 'wy': 10.0, 'vivo': True},
        {'tipo': '\xa7', 'wx': 140.0, 'wy': 14.0, 'vivo': True},
        {'tipo': '\xa7', 'wx': 210.0, 'wy': 11.0, 'vivo': True},
        {'tipo': '\xa7', 'wx': 270.0, 'wy':  7.0, 'vivo': True},
    ]
    armas = [
        {'wx': 30.0, 'wy': 17.0, 'recogida': False},
        {'wx': 150.0, 'wy': 13.0, 'recogida': False},
    ]

    while True:
        cam_x = min(cam_x + cam_vel, world_w - ANCHO)
        p.x = max(p.x, cam_x + 2)

        stdscr.clear()
        h, w = stdscr.getmaxyx()

        dibujar_hud(stdscr, 4, p.vidas, p.recarga, puntos, p.armado)
        if jefe['vivo']:
            barra = '\u2588' * jefe['hp'] + '\u2591' * (4 - jefe['hp'])
            safestr(stdscr, 0, 40, '[KERNEL_0][{}]'.format(barra),
                    curses.color_pair(1) | curses.A_BOLD)
        if msg_t > 0:
            safestr(stdscr, 1, 0, msg, curses.color_pair(6) | curses.A_BOLD)
            msg_t -= 1

        abyss = ('~\u2248' * (ANCHO // 2 + 1))[:ANCHO]
        safestr(stdscr, ALTO, 0, abyss, curses.color_pair(1))
        safestr(stdscr, ALTO + 1, 0, '\u2593' * ANCHO, curses.color_pair(1))

        rng2 = random.Random(tick // 6)
        for _ in range(10):
            by = rng2.randint(TECHO + 1, ALTO - 1)
            bx = rng2.randint(0, ANCHO - 1)
            safestr(stdscr, by, bx, rng2.choice(['0', '1', '.', ':']), curses.color_pair(8))

        dibujar_fondo_toxico(stdscr, tick, ANCHO, ALTO - 1, cam_x)
        dibujar_plats(stdscr, plats, curses.color_pair(1), cam_x)

        if tick % 2 == 0:
            for n in nubes:
                n['wx'] -= n['vel']
                if n['wx'] + NUBE_W < cam_x:
                    n['wx'] = cam_x + ANCHO + random.randint(1, 8)
                    n['y'] = random.randint(TECHO, 8)
        dibujar_nubes(stdscr, nubes, tick, curses.color_pair(2), cam_x)

        for a in armas:
            if not a['recogida']:
                sax = ws(a['wx'])
                if 0 <= sax < ANCHO:
                    SPR.draw_sprite(stdscr._screen, 'WEAPON_F', tick % 2, sax * CELL_W, int(a['wy']) * CELL_H)
                if abs(p.x - a['wx']) < 2 and abs(p.y - a['wy']) < 2:
                    p.armado = True; a['recogida'] = True
                    msg = '\xa1ARMA F recogida! Z=disparar'; msg_t = 50

        # Fight punch hitbox
        if p.fight_t == 12:
            for e in enemigos:
                if e.get('vivo', False) and abs(p.x - e['wx']) < 3 and abs(p.y - e['wy']) < 1:
                    e['vivo'] = False
                    partes += explosion(ws(e['wx']), e['wy'], color=4)
                    puntos += 20; msg = '\xa1PUNETAZO! +20'; msg_t = 40

        vivos = []
        for e in enemigos:
            if not e.get('vivo', True):
                continue
            t = e['tipo']
            if t == '\xa7':
                e['dash_t'] = e.get('dash_t', 0) - 1
                e['dash_cd'] = e.get('dash_cd', 90) - 1
                if e['dash_cd'] <= 0:
                    e['dash_t'] = 12
                    e['dash_cd'] = random.randint(80, 110)
                vel = 2.2 if e.get('dash_t', 0) > 0 else (0.8 if tick % 2 == 0 else 0)
                if vel > 0:
                    e['wx'] += vel if e['wx'] < p.x else -vel
                sex = ws(e['wx'])
                if 0 <= sex < ANCHO - 1:
                    SPR.draw_sprite(stdscr._screen, 'ENEMY_CHASER', tick % 2, sex * CELL_W, (int(e['wy']) - 1) * CELL_H)
            elif t == '!':
                e['wx'] += e.get('vx', -1.0)
                sex = ws(e['wx'])
                if sex < 0 or sex >= ANCHO:
                    continue
                SPR.draw_sprite(stdscr._screen, 'ENEMY_BANG', tick % 2, sex * CELL_W, (int(e['wy']) - 1) * CELL_H)
            if abs(p.x - e['wx']) < 2 and abs(p.y - e['wy']) < 2 and p.inv == 0:
                if p.recarga > 0:
                    e['vivo'] = False
                    partes += explosion(ws(e['wx']), e['wy'], color=4)
                    msg = '\xa1ELIMINADO! +15'; msg_t = 40; puntos += 15; continue
                else:
                    p.vidas -= 1; p.inv = 90
                    if p.vidas <= 0:
                        p.x = float(ws(p.x)); p.morir()
                        animacion_muerte(stdscr, p, ALTO); return ('game_over', puntos)
                    msg = '\xa1DA\xd1O! {}♥'.format(p.vidas); msg_t = 40
            vivos.append(e)
        enemigos[:] = vivos

        # ! enemies random spawn
        if tick % 60 == 0:
            enemigos.append({
                'tipo': '!',
                'wx': float(cam_x + random.randint(5, ANCHO - 5)),
                'wy': float(random.randint(TECHO + 2, ALTO - 3)),
                'vx': random.choice([-1.2, 1.2]), 'vy': 0.0,
                'vivo': True, 'timer': 0
            })
        for e in [x for x in enemigos if x.get('tipo') == '!' and x.get('vivo', False)]:
            sex = ws(e['wx'])
            if 0 <= sex < ANCHO:
                SPR.draw_sprite(stdscr._screen, 'ENEMY_BANG', tick % 2, sex * CELL_W, (int(e['wy']) - 1) * CELL_H)
            if abs(p.x - e['wx']) < 2 and abs(p.y - e['wy']) < 2 and p.inv == 0:
                p.vidas -= 1; p.inv = 80; e['vivo'] = False
                if p.vidas <= 0:
                    p.x = float(ws(p.x)); p.morir()
                    animacion_muerte(stdscr, p, ALTO); return ('game_over', puntos)
                msg = '\xa1DA\xd1O! {}♥'.format(p.vidas); msg_t = 40
        enemigos[:] = [e for e in enemigos if e.get('vivo', True)]

        # [KERNEL_0] boss
        if jefe['vivo']:
            mal_t += 1
            jefe['wx'] += jefe['dir'] * 0.35
            if jefe['wx'] > 320 or jefe['wx'] < 300:
                jefe['dir'] *= -1
            sjx = ws(jefe['wx'])
            if -BOSS_W < sjx < ANCHO:
                col = curses.color_pair(1) | curses.A_BOLD
                safestr(stdscr, int(jefe['wy']),     max(0, sjx), '[KERNEL_0]', col)
                safestr(stdscr, int(jefe['wy']) + 1, max(0, sjx), '|\xbb \xbb \xbb \xbb|', col)
            # Spread shots every 80 ticks
            if mal_t % 80 == 0:
                for i in range(3):
                    proyectiles.append({'wx': float(jefe['wx']),
                                        'wy': float(jefe['wy']) + i * 0.5,
                                        'vx': -1.6, 'vy': (i - 1) * 0.1})
            if (p.recarga > 0 and p.vy > 0 and
                    abs(p.x - jefe['wx']) < BOSS_W and abs(p.y - jefe['wy']) < 2):
                jefe['hp'] -= 1; p.vy = FUERZA_SALTO
                partes += explosion(ws(jefe['wx']) + 4, jefe['wy'], color=4)
                aplicar_splash(p, b['wx'], b['wy'], partes)
                puntos += 40
                msg = '\xa1KERNEL_0 DA\xd1ADO! HP:{}  +40pts'.format(jefe['hp']); msg_t = 60
                if jefe['hp'] <= 0:
                    jefe['vivo'] = False
                    for dx in range(-3, 4):
                        partes += explosion(ws(jefe['wx']) + 4 + dx, jefe['wy'],
                                            color=random.choice([1, 7]))
                    msg = '\xa1KERNEL_0 DESTRUIDO!'; msg_t = 90

        activos = []
        for pr in proyectiles:
            pr['wx'] += pr['vx']; pr['wy'] += pr['vy']
            spx = ws(pr['wx'])
            if 0 <= spx < ANCHO and TECHO < pr['wy'] < ALTO:
                safestr(stdscr, int(pr['wy']), spx, '\xbb', curses.color_pair(1) | curses.A_BOLD)
                if abs(p.x - pr['wx']) < 2 and abs(p.y - pr['wy']) < 2 and p.inv == 0:
                    if p.recarga == 0:
                        p.vidas -= 1; p.inv = 80
                        if p.vidas <= 0:
                            p.x = float(ws(p.x)); p.morir()
                            animacion_muerte(stdscr, p, ALTO); return ('game_over', puntos)
                        msg = '\xa1DA\xd1O! {}♥'.format(p.vidas); msg_t = 40
                    continue
                activos.append(pr)
        proyectiles[:] = activos

        live_reg = [e for e in enemigos if e.get('vivo') and e['tipo'] == '\xa7']
        if not jefe['vivo'] and not live_reg:
            for _ in range(20):
                stdscr.clear()
                safestr(stdscr, ALTO // 2, ANCHO // 2 - 12,
                        '>> CARGANDO NIVEL 5... <<',
                        curses.color_pair(4) | curses.A_BOLD)
                for pt in partes:
                    pt.update()
                    pt.draw(stdscr)
                stdscr.refresh(); time.sleep(0.05)
            return ('nivel_sig', puntos)

        balas_vivas = []
        for b in balas:
            b['wx'] += b['vx']; b['vida'] -= 1
            bsx = ws(b['wx'])
            # Explotar al expirar o salir de pantalla
            if b['vida'] <= 0 or bsx < 0 or bsx >= ANCHO:
                edge_x = max(0, min(ANCHO - 1, bsx))
                partes += explosion(edge_x, b['wy'])
                aplicar_splash(p, b['wx'], b['wy'], partes)
                continue
            hit = False
            for e in [x for x in enemigos if x.get('vivo') and x['tipo'] == '\xa7']:
                if abs(b['wx'] - e['wx']) < 2 and abs(b['wy'] - e['wy']) < 2:
                    partes += explosion(bsx, b['wy']); e['vivo'] = False
                    aplicar_splash(p, b['wx'], b['wy'], partes)
                    puntos += 15; msg = '\xa1ELIMINADO! +15'; msg_t = 40; hit = True; break
            if not hit and jefe['vivo']:
                if abs(b['wx'] - jefe['wx']) < BOSS_W and abs(b['wy'] - jefe['wy']) < 3:
                    jefe['hp'] -= 1; partes += explosion(bsx, b['wy'], color=4)
                    puntos += 40; msg = '\xa1KERNEL_0 DA\xd1ADO! HP:{}'.format(jefe['hp']); msg_t = 60
                    if jefe['hp'] <= 0:
                        jefe['vivo'] = False
                        for dx in range(-3, 4):
                            partes += explosion(ws(jefe['wx']) + 4 + dx, jefe['wy'],
                                                color=random.choice([1, 7]))
                        msg = '\xa1KERNEL_0 DESTRUIDO!'; msg_t = 90
                    hit = True
            if not hit:
                for (x1, x2, py) in plats:
                    if x1 <= int(b['wx']) < x2 and b['wy'] >= py:
                        partes += explosion(bsx, b['wy']); hit = True; break
                        aplicar_splash(p, b['wx'], b['wy'], partes)
            if not hit:
                SPR.draw_sprite(stdscr._screen, 'BULLET', tick % 2, bsx * CELL_W, int(b['wy']) * CELL_H)
                balas_vivas.append(b)
        balas[:] = balas_vivas

        partes = [pt for pt in partes if pt.update()]
        for pt in partes:
            pt.draw(stdscr)

        if aterr > 0:
            aterr -= 1; p_state = 'land'; p_frame = 0
        elif p.fight_t > 0:
            p_state = 'fight'; p_frame = (15 - p.fight_t) // 5
        elif not p.suelo:
            p_state = 'jump' if p.vy < 0 else 'fall'; p_frame = 0
        elif p.corriendo:
            p_state = 'run'; p_frame = (tick // 3) % 4
        else:
            p_state = 'walk'; p_frame = (tick // 5) % 4
        color_override = (255, 60, 60) if p.recarga > 0 else None
        if p.inv > 0 and tick % 4 < 2:
            color_override = (255, 80, 80)
        iy = int(round(p.y))
        px_pixel = ws(p.x) * CELL_W
        py_pixel = iy * CELL_H
        SPR.draw_player(stdscr._screen, p_state, p_frame, px_pixel, py_pixel, color_override)

        if p.recarga > 0 and tick % 2 == 0:
            safestr(stdscr, iy, ws(p.x) + random.choice([-1, 1]),
                    random.choice(['*', '\xb0', '+']), curses.color_pair(1))

        # Lanzallamas (tecla X mantenida)
        keys_pg_draw = pygame.key.get_pressed()
        if keys_pg_draw[pygame.K_x] and p.armado:
            p.llamas = True
            p.llama_t += 1
            dir_sign = p.dir
            for dist in range(1, 21):
                fire_wx = p.x + dist * dir_sign
                fire_sx = ws(fire_wx)
                if fire_sx < 0 or fire_sx >= ANCHO:
                    break
                fire_h = (dist // 5) + 1
                for row_off in range(fire_h):
                    fy = int(p.y) - row_off
                    if fy < 0:
                        continue
                    ch = random.choice(['~', '^', '*', '\xb0', '`', ',', 'v', '|'])
                    if dist < 5:
                        col = random.choice([curses.color_pair(1), curses.color_pair(7)])
                    elif dist < 10:
                        col = random.choice([curses.color_pair(7), curses.color_pair(4)])
                    elif dist < 15:
                        col = random.choice([curses.color_pair(4), curses.color_pair(2)])
                    else:
                        col = random.choice([curses.color_pair(2), curses.color_pair(3)])
                    safestr(stdscr, fy, fire_sx, ch, col | curses.A_BOLD)
                    for e in [x for x in enemigos if x.get('vivo', False)]:
                        if int(e['wx'] - cam_x) == fire_sx and int(e['wy']) == fy:
                            e['vivo'] = False
                            puntos += 5
                            partes += explosion(fire_sx, fy, color=7)
        else:
            p.llamas = False
            p.llama_t = 0

        stdscr.refresh()

        p.corriendo = False
        keys_pg = pygame.key.get_pressed()
        if keys_pg[pygame.K_RIGHT]:
            p.dir = 1
            vel = 2.7 if (keys_pg[pygame.K_LSHIFT] or keys_pg[pygame.K_RSHIFT]) else 1.5
            if vel > 1.5: p.corriendo = True
            p.x = min(p.x + vel, float(world_w - 1))
        elif keys_pg[pygame.K_LEFT]:
            p.dir = -1
            vel = 2.7 if (keys_pg[pygame.K_LSHIFT] or keys_pg[pygame.K_RSHIFT]) else 1.5
            if vel > 1.5: p.corriendo = True
            p.x = max(p.x - vel, cam_x + 2.0)
        key = stdscr.getch()
        if key == ord(' ') and p.suelo:
            p.vy = FUERZA_SALTO; p.vx = p.dir * 0.9; p.suelo = False
            partes += [Particula(ws(p.x), p.y + 1, random.choice(['`', "'"]),
                                  random.uniform(-0.4, 0.4), 0.1, 6, 4) for _ in range(4)]
        elif key == ord('z'):
            b = p.disparar()
            if b: balas.append(b)
        elif key == ord('f') and p.fight_t == 0:
            p.fight_t = 15
        elif key == ord('q'):
            return ('quit', puntos)

        prev_y = p.y; p.vy += GRAVEDAD; p.y += p.vy
        if not p.suelo:
            p.x = max(cam_x + 2.0, min(float(world_w - 1), p.x + p.vx))
        p.suelo = False

        if p.y < TECHO:
            p.y, p.vy = float(TECHO), 0.0
        if p.y > ALTO:
            p.vidas -= 1
            if p.vidas <= 0:
                p.x = float(ws(p.x)); p.morir()
                animacion_muerte(stdscr, p, ALTO); return ('game_over', puntos)
            p.x = cam_x + 3.0; p.y, p.vy, p.vx, p.suelo = 18.0, 0.0, 0.0, True
            partes += explosion(ws(p.x), ALTO, color=7)
            msg = '\xa1CA\xcfSTE AL ABISMO! {}♥'.format(p.vidas); msg_t = 50
        elif p.vy >= 0:
            pc_y = plat_col(prev_y, p.y, p.x, plats)
            if pc_y is not None:
                aterr = 4; partes += polvo_aterrizaje(ws(p.x), pc_y)
                p.y, p.vy, p.vx, p.suelo = pc_y, 0.0, 0.0, True

        if en_nube(p.x, p.y, nubes):
            p.recarga = RECARGA_MAX
        elif p.recarga > 0:
            p.recarga -= 1
        if p.inv > 0: p.inv -= 1
        if p.disparo_t > 0: p.disparo_t -= 1
        if p.fight_t > 0: p.fight_t -= 1

        tick += 1
        time.sleep(FPS)

# ─────────────────────────────────────────────────
#  NIVEL 5 — Kernel del Caos (final)
# ─────────────────────────────────────────────────
def nivel5(stdscr):
    curses.set_bg_color(130, 0, 0)
    SUELO_ALTO = ALTO
    world_w = 400
    cam_vel = 0.7
    cam_x = 0.0

    def ws(wx): return int(wx - cam_x)

    plats = [
        (0, 22, 18), (18, 23, 14), (34, 39, 10), (52, 57, 7),
        (68, 73, 14), (84, 89, 18), (100, 105, 11), (116, 121, 7),
        (132, 137, 14), (148, 153, 10), (164, 169, 7), (180, 185, 14),
        (196, 201, 18), (212, 217, 11), (228, 233, 7), (244, 249, 14),
        (260, 265, 10), (276, 281, 7), (292, 297, 14), (308, 313, 18),
        (324, 329, 11), (340, 345, 7), (356, 361, 14), (372, 377, 10),
    ]
    nubes = gen_nubes(10, 4)
    p = Jugador(3, 18); p.suelo = True
    partes = []
    msg = ''; msg_t = 0; aterr = 0; tick = 0; puntos = 0
    balas = []; proyectiles = []; mal_t = 0

    jefe = {'wx': 360.0, 'wy': 7.0, 'hp': 5, 'vivo': True, 'dir': 1}
    enemigos = [
        {'tipo': '\xa7', 'wx':  22.0, 'wy': 14.0, 'vivo': True},
        {'tipo': '~',    'wx':  55.0, 'wy': 10.0, 'vivo': True, 'hp': 2},
        {'tipo': '\xa7', 'wx':  90.0, 'wy': 11.0, 'vivo': True},
        {'tipo': '~',    'wx': 130.0, 'wy':  7.0, 'vivo': True, 'hp': 2},
        {'tipo': '\xa7', 'wx': 175.0, 'wy': 14.0, 'vivo': True},
        {'tipo': '~',    'wx': 215.0, 'wy': 10.0, 'vivo': True, 'hp': 2},
        {'tipo': '\xa7', 'wx': 260.0, 'wy': 11.0, 'vivo': True},
        {'tipo': '~',    'wx': 305.0, 'wy':  7.0, 'vivo': True, 'hp': 2},
    ]
    armas = [
        {'wx':  30.0, 'wy': 17.0, 'recogida': False},
        {'wx': 160.0, 'wy': 13.0, 'recogida': False},
        {'wx': 300.0, 'wy': 10.0, 'recogida': False},
    ]

    while True:
        cam_x = min(cam_x + cam_vel, world_w - ANCHO)
        p.x = max(p.x, cam_x + 2)

        stdscr.clear()
        h, w = stdscr.getmaxyx()

        dibujar_hud(stdscr, 5, p.vidas, p.recarga, puntos, p.armado)
        if jefe['vivo']:
            barra = '\u2588' * jefe['hp'] + '\u2591' * (5 - jefe['hp'])
            safestr(stdscr, 0, 38, '\xa7KERNEL\xa7[{}]'.format(barra),
                    curses.color_pair(1) | curses.A_BOLD)
        if msg_t > 0:
            safestr(stdscr, 1, 0, msg, curses.color_pair(6) | curses.A_BOLD)
            msg_t -= 1

        abyss = ('~\u2248' * (ANCHO // 2 + 1))[:ANCHO]
        safestr(stdscr, ALTO, 0, abyss, curses.color_pair(1))
        safestr(stdscr, ALTO + 1, 0, '\u2593' * ANCHO, curses.color_pair(1))

        rng2 = random.Random(tick // 4)
        for _ in range(12):
            by = rng2.randint(TECHO + 1, ALTO - 1)
            bx = rng2.randint(0, ANCHO - 1)
            safestr(stdscr, by, bx, rng2.choice(['0', '1', '\xa7', ':']), curses.color_pair(1))

        dibujar_fondo_fuego(stdscr, tick, ANCHO, ALTO - 1, cam_x)
        dibujar_plats(stdscr, plats, curses.color_pair(7), cam_x)

        if tick % 2 == 0:
            for n in nubes:
                n['wx'] -= n['vel']
                if n['wx'] + NUBE_W < cam_x:
                    n['wx'] = cam_x + ANCHO + random.randint(1, 6)
                    n['y'] = random.randint(TECHO, 8)
        dibujar_nubes(stdscr, nubes, tick, curses.color_pair(1), cam_x)

        for a in armas:
            if not a['recogida']:
                sax = ws(a['wx'])
                if 0 <= sax < ANCHO:
                    SPR.draw_sprite(stdscr._screen, 'WEAPON_F', tick % 2, sax * CELL_W, int(a['wy']) * CELL_H)
                if abs(p.x - a['wx']) < 2 and abs(p.y - a['wy']) < 2:
                    p.armado = True; a['recogida'] = True
                    msg = '\xa1ARMA F recogida! Z=disparar'; msg_t = 50

        # Fight punch hitbox
        if p.fight_t == 12:
            for e in enemigos:
                if e.get('vivo', False) and abs(p.x - e['wx']) < 3 and abs(p.y - e['wy']) < 1:
                    e['vivo'] = False
                    partes += explosion(ws(e['wx']), e['wy'], color=4)
                    puntos += 20; msg = '\xa1PUNETAZO! +20'; msg_t = 40

        nuevos_proyectiles = []
        vivos = []
        for e in enemigos:
            if not e.get('vivo', True):
                continue
            t = e['tipo']
            if t == '\xa7':
                if tick % 2 == 0:
                    e['wx'] += 0.8 if e['wx'] < p.x else -0.8
                # Disparo hacia el jugador cada ~80 ticks
                e['shoot_cd'] = e.get('shoot_cd', random.randint(40, 80)) - 1
                if e['shoot_cd'] <= 0 and abs(e['wx'] - p.x) < 20:
                    dx = 1.0 if p.x > e['wx'] else -1.0
                    nuevos_proyectiles.append({
                        'tipo': '!',
                        'wx': e['wx'] + dx,
                        'wy': e['wy'],
                        'vx': dx * 1.5,
                        'vy': 0.0,
                        'vivo': True,
                        'timer': 0
                    })
                    e['shoot_cd'] = random.randint(60, 100)
                sex = ws(e['wx'])
                if 0 <= sex < ANCHO - 1:
                    SPR.draw_sprite(stdscr._screen, 'ENEMY_CHASER', tick % 2, sex * CELL_W, (int(e['wy']) - 1) * CELL_H)
            elif t == '~':
                # Glitch: random movement
                if tick % 3 == 0:
                    e['wx'] += random.uniform(-1.0, 1.0)
                    e['wy'] += random.uniform(-0.3, 0.3)
                    e['wy'] = max(TECHO + 1.0, min(float(ALTO - 2), e['wy']))
                sex = ws(e['wx'])
                if 0 <= sex < ANCHO - 1:
                    ch = '~' if tick % 4 < 2 else '\u2248'
                    safestr(stdscr, int(e['wy']), sex, ch,
                            curses.color_pair(7) | curses.A_BOLD)
            elif t == '!':
                e['wx'] += e.get('vx', -1.3)
                sex = ws(e['wx'])
                if sex < 0 or sex >= ANCHO:
                    continue
                SPR.draw_sprite(stdscr._screen, 'ENEMY_BANG', tick % 2, sex * CELL_W, (int(e['wy']) - 1) * CELL_H)

            if abs(p.x - e['wx']) < 2 and abs(p.y - e['wy']) < 2 and p.inv == 0:
                if p.recarga > 0:
                    if t == '~':
                        e['hp'] = e.get('hp', 1) - 1
                        if e['hp'] <= 0:
                            e['vivo'] = False
                        partes += explosion(ws(e['wx']), e['wy'], color=7)
                    else:
                        e['vivo'] = False
                        partes += explosion(ws(e['wx']), e['wy'], color=4)
                    puntos += 20; msg = '\xa1ELIMINADO! +20'; msg_t = 40
                    if not e.get('vivo', True):
                        continue
                else:
                    p.vidas -= 1; p.inv = 90
                    if p.vidas <= 0:
                        p.x = float(ws(p.x)); p.morir()
                        animacion_muerte(stdscr, p, ALTO); return ('game_over', puntos)
                    msg = '\xa1DA\xd1O! {}♥'.format(p.vidas); msg_t = 40
            vivos.append(e)
        enemigos[:] = vivos
        enemigos.extend(nuevos_proyectiles)

        # ! random spawn
        if tick % 50 == 0:
            enemigos.append({
                'tipo': '!',
                'wx': float(cam_x + random.randint(5, ANCHO - 5)),
                'wy': float(random.randint(TECHO + 2, ALTO - 3)),
                'vx': random.choice([-1.4, 1.4]), 'vy': 0.0,
                'vivo': True, 'timer': 0
            })
        for e in [x for x in enemigos if x.get('tipo') == '!' and x.get('vivo', False)]:
            sex = ws(e['wx'])
            if 0 <= sex < ANCHO:
                SPR.draw_sprite(stdscr._screen, 'ENEMY_BANG', tick % 2, sex * CELL_W, (int(e['wy']) - 1) * CELL_H)
            if abs(p.x - e['wx']) < 2 and abs(p.y - e['wy']) < 2 and p.inv == 0:
                p.vidas -= 1; p.inv = 80; e['vivo'] = False
                if p.vidas <= 0:
                    p.x = float(ws(p.x)); p.morir()
                    animacion_muerte(stdscr, p, ALTO); return ('game_over', puntos)
                msg = '\xa1DA\xd1O! {}♥'.format(p.vidas); msg_t = 40
        enemigos[:] = [e for e in enemigos if e.get('vivo', True)]

        # §KERNEL§ boss (final)
        if jefe['vivo']:
            mal_t += 1
            jefe['wx'] += jefe['dir'] * 0.5
            if jefe['wx'] > 370 or jefe['wx'] < 348:
                jefe['dir'] *= -1
            sjx = ws(jefe['wx'])
            if -14 < sjx < ANCHO:
                blink = jefe['hp'] <= 2 and tick % 3 < 2
                col = curses.color_pair(7) | curses.A_BOLD if blink else curses.color_pair(1) | curses.A_BOLD
                safestr(stdscr, int(jefe['wy']),     max(0, sjx), '\xa7KERNEL\xa7', col)
                safestr(stdscr, int(jefe['wy']) + 1, max(0, sjx), '|\xbb \xbb \xbb \xbb|', col)
                safestr(stdscr, int(jefe['wy']) + 2, max(0, sjx), '|       |', col)
            # Triple spread every 60 ticks
            if mal_t % 60 == 0:
                for i in range(3):
                    proyectiles.append({'wx': float(jefe['wx']),
                                        'wy': float(jefe['wy']) + i * 0.5,
                                        'vx': -1.8, 'vy': (i - 1) * 0.15})
            if (p.recarga > 0 and p.vy > 0 and
                    abs(p.x - jefe['wx']) < 8 and abs(p.y - jefe['wy']) < 3):
                jefe['hp'] -= 1; p.vy = FUERZA_SALTO
                partes += explosion(ws(jefe['wx']) + 4, jefe['wy'], color=4)
                aplicar_splash(p, b['wx'], b['wy'], partes)
                puntos += 50
                msg = '\xa1\xa7KERNEL\xa7 DA\xd1ADO! HP:{}  +50pts'.format(jefe['hp']); msg_t = 60
                if jefe['hp'] <= 0:
                    jefe['vivo'] = False
                    for dx in range(-5, 6):
                        partes += explosion(ws(jefe['wx']) + 4 + dx, jefe['wy'],
                                            color=random.choice([1, 4, 6, 7]))
                    msg = '\xa1\xa7KERNEL\xa7 DESTRUIDO! VICTORIA!'; msg_t = 120

        activos = []
        for pr in proyectiles:
            pr['wx'] += pr['vx']; pr['wy'] += pr['vy']
            spx = ws(pr['wx'])
            if 0 <= spx < ANCHO and TECHO < pr['wy'] < ALTO:
                safestr(stdscr, int(pr['wy']), spx, '\xbb', curses.color_pair(1) | curses.A_BOLD)
                if abs(p.x - pr['wx']) < 2 and abs(p.y - pr['wy']) < 2 and p.inv == 0:
                    if p.recarga == 0:
                        p.vidas -= 1; p.inv = 80
                        if p.vidas <= 0:
                            p.x = float(ws(p.x)); p.morir()
                            animacion_muerte(stdscr, p, ALTO); return ('game_over', puntos)
                        msg = '\xa1DA\xd1O! {}♥'.format(p.vidas); msg_t = 40
                    continue
                activos.append(pr)
        proyectiles[:] = activos

        # Victory when boss defeated
        live_reg = [e for e in enemigos if e.get('vivo') and e['tipo'] in ('\xa7', '~')]
        if not jefe['vivo'] and not live_reg:
            for _ in range(30):
                stdscr.clear()
                safestr(stdscr, ALTO // 2, ANCHO // 2 - 10,
                        '\xa1\xa1VICTORIA!!',
                        curses.color_pair(4) | curses.A_BOLD)
                for pt in partes:
                    pt.update()
                    pt.draw(stdscr)
                stdscr.refresh(); time.sleep(0.05)
            return ('victoria', puntos)

        balas_vivas = []
        for b in balas:
            b['wx'] += b['vx']; b['vida'] -= 1
            bsx = ws(b['wx'])
            # Explotar al expirar o salir de pantalla
            if b['vida'] <= 0 or bsx < 0 or bsx >= ANCHO:
                edge_x = max(0, min(ANCHO - 1, bsx))
                partes += explosion(edge_x, b['wy'])
                aplicar_splash(p, b['wx'], b['wy'], partes)
                continue
            hit = False
            for e in [x for x in enemigos if x.get('vivo') and x['tipo'] in ('\xa7', '~')]:
                if abs(b['wx'] - e['wx']) < 2 and abs(b['wy'] - e['wy']) < 2:
                    partes += explosion(bsx, b['wy'])
                    aplicar_splash(p, b['wx'], b['wy'], partes)
                    if e['tipo'] == '~':
                        e['hp'] = e.get('hp', 1) - 1
                        if e['hp'] <= 0:
                            e['vivo'] = False
                    else:
                        e['vivo'] = False
                    puntos += 20; msg = '\xa1ELIMINADO! +20'; msg_t = 40; hit = True; break
            if not hit and jefe['vivo']:
                if abs(b['wx'] - jefe['wx']) < 8 and abs(b['wy'] - jefe['wy']) < 3:
                    jefe['hp'] -= 1; partes += explosion(bsx, b['wy'], color=4)
                    puntos += 50; msg = '\xa1\xa7KERNEL\xa7 DA\xd1ADO! HP:{}'.format(jefe['hp']); msg_t = 60
                    if jefe['hp'] <= 0:
                        jefe['vivo'] = False
                        for dx in range(-5, 6):
                            partes += explosion(ws(jefe['wx']) + 4 + dx, jefe['wy'],
                                                color=random.choice([1, 4, 6, 7]))
                        msg = '\xa1VICTORIA!'; msg_t = 120
                    hit = True
            if not hit:
                for (x1, x2, py) in plats:
                    if x1 <= int(b['wx']) < x2 and b['wy'] >= py:
                        partes += explosion(bsx, b['wy']); hit = True; break
                        aplicar_splash(p, b['wx'], b['wy'], partes)
            if not hit:
                SPR.draw_sprite(stdscr._screen, 'BULLET', tick % 2, bsx * CELL_W, int(b['wy']) * CELL_H)
                balas_vivas.append(b)
        balas[:] = balas_vivas

        partes = [pt for pt in partes if pt.update()]
        for pt in partes:
            pt.draw(stdscr)

        if aterr > 0:
            aterr -= 1; p_state = 'land'; p_frame = 0
        elif p.fight_t > 0:
            p_state = 'fight'; p_frame = (15 - p.fight_t) // 5
        elif not p.suelo:
            p_state = 'jump' if p.vy < 0 else 'fall'; p_frame = 0
        elif p.corriendo:
            p_state = 'run'; p_frame = (tick // 3) % 4
        else:
            p_state = 'walk'; p_frame = (tick // 5) % 4
        color_override = (255, 60, 60) if p.recarga > 0 else None
        if p.inv > 0 and tick % 4 < 2:
            color_override = (255, 80, 80)
        iy = int(round(p.y))
        px_pixel = ws(p.x) * CELL_W
        py_pixel = iy * CELL_H
        SPR.draw_player(stdscr._screen, p_state, p_frame, px_pixel, py_pixel, color_override)

        if p.recarga > 0 and tick % 2 == 0:
            safestr(stdscr, iy, ws(p.x) + random.choice([-1, 1]),
                    random.choice(['*', '\xb0', '+']), curses.color_pair(1))

        # Lanzallamas (tecla X mantenida)
        keys_pg_draw = pygame.key.get_pressed()
        if keys_pg_draw[pygame.K_x] and p.armado:
            p.llamas = True
            p.llama_t += 1
            dir_sign = p.dir
            for dist in range(1, 21):
                fire_wx = p.x + dist * dir_sign
                fire_sx = ws(fire_wx)
                if fire_sx < 0 or fire_sx >= ANCHO:
                    break
                fire_h = (dist // 5) + 1
                for row_off in range(fire_h):
                    fy = int(p.y) - row_off
                    if fy < 0:
                        continue
                    ch = random.choice(['~', '^', '*', '\xb0', '`', ',', 'v', '|'])
                    if dist < 5:
                        col = random.choice([curses.color_pair(1), curses.color_pair(7)])
                    elif dist < 10:
                        col = random.choice([curses.color_pair(7), curses.color_pair(4)])
                    elif dist < 15:
                        col = random.choice([curses.color_pair(4), curses.color_pair(2)])
                    else:
                        col = random.choice([curses.color_pair(2), curses.color_pair(3)])
                    safestr(stdscr, fy, fire_sx, ch, col | curses.A_BOLD)
                    for e in [x for x in enemigos if x.get('vivo', False)]:
                        if int(e['wx'] - cam_x) == fire_sx and int(e['wy']) == fy:
                            e['vivo'] = False
                            puntos += 5
                            partes += explosion(fire_sx, fy, color=7)
        else:
            p.llamas = False
            p.llama_t = 0

        stdscr.refresh()

        p.corriendo = False
        keys_pg = pygame.key.get_pressed()
        if keys_pg[pygame.K_RIGHT]:
            p.dir = 1
            vel = 2.7 if (keys_pg[pygame.K_LSHIFT] or keys_pg[pygame.K_RSHIFT]) else 1.5
            if vel > 1.5: p.corriendo = True
            p.x = min(p.x + vel, float(world_w - 1))
        elif keys_pg[pygame.K_LEFT]:
            p.dir = -1
            vel = 2.7 if (keys_pg[pygame.K_LSHIFT] or keys_pg[pygame.K_RSHIFT]) else 1.5
            if vel > 1.5: p.corriendo = True
            p.x = max(p.x - vel, cam_x + 2.0)
        key = stdscr.getch()
        if key == ord(' ') and p.suelo:
            p.vy = FUERZA_SALTO; p.vx = p.dir * 0.9; p.suelo = False
            partes += [Particula(ws(p.x), p.y + 1, random.choice(['`', "'"]),
                                  random.uniform(-0.4, 0.4), 0.1, 6, 4) for _ in range(4)]
        elif key == ord('z'):
            b = p.disparar()
            if b: balas.append(b)
        elif key == ord('f') and p.fight_t == 0:
            p.fight_t = 15
        elif key == ord('q'):
            return ('quit', puntos)

        prev_y = p.y; p.vy += GRAVEDAD; p.y += p.vy
        if not p.suelo:
            p.x = max(cam_x + 2.0, min(float(world_w - 1), p.x + p.vx))
        p.suelo = False

        if p.y < TECHO:
            p.y, p.vy = float(TECHO), 0.0
        if p.y > ALTO:
            p.vidas -= 1
            if p.vidas <= 0:
                p.x = float(ws(p.x)); p.morir()
                animacion_muerte(stdscr, p, ALTO); return ('game_over', puntos)
            p.x = cam_x + 3.0; p.y, p.vy, p.vx, p.suelo = 18.0, 0.0, 0.0, True
            partes += explosion(ws(p.x), ALTO, color=7)
            msg = '\xa1CA\xcfSTE AL ABISMO! {}♥'.format(p.vidas); msg_t = 50
        elif p.vy >= 0:
            pc_y = plat_col(prev_y, p.y, p.x, plats)
            if pc_y is not None:
                aterr = 4; partes += polvo_aterrizaje(ws(p.x), pc_y)
                p.y, p.vy, p.vx, p.suelo = pc_y, 0.0, 0.0, True

        if en_nube(p.x, p.y, nubes):
            p.recarga = RECARGA_MAX
        elif p.recarga > 0:
            p.recarga -= 1
        if p.inv > 0: p.inv -= 1
        if p.disparo_t > 0: p.disparo_t -= 1
        if p.fight_t > 0: p.fight_t -= 1

        tick += 1
        time.sleep(FPS)

# ─────────────────────────────────────────────────
#  PANTALLA GAME OVER ANIMADA
# ─────────────────────────────────────────────────
def pantalla_game_over(stdscr, puntos=0):
    frames = 0
    stdscr.nodelay(True)
    lineas = [
        "  \u2554\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2557  ",
        "  \u2551  \u2716  PROCESO TERMINADO  \u2716  \u2551  ",
        "  \u2560\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2563  ",
        "  \u2551  \xa7MALWARE\xa7 ha ganado.     \u2551  ",
        "  \u2551  La terminal permanece    \u2551  ",
        "  \u2551  CORRUPTA para siempre.   \u2551  ",
        "  \u2551  Puntos: {:>6d}             \u2551  ".format(puntos),
        "  \u255a\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u255d  ",
    ]
    while frames < 80:
        stdscr.clear()
        h, w = stdscr.getmaxyx()
        for i, l in enumerate(lineas):
            col = 7 if (frames // 6 + i) % 2 == 0 else 1
            safestr(stdscr, h // 2 - 4 + i,
                    max(0, w // 2 - len(l) // 2), l,
                    curses.color_pair(col) | curses.A_BOLD)
        for _ in range(6):
            ry = random.randint(0, h - 2)
            rx = random.randint(0, w - 2)
            safestr(stdscr, ry, rx, random.choice(['\xa7', '%', '#', '!', '*', '\xb0']),
                    curses.color_pair(random.choice([1, 7])))
        stdscr.refresh(); time.sleep(0.05); frames += 1
    stdscr.nodelay(False)
    safestr(stdscr, h // 2 + 5, w // 2 - 14,
            '\u2014 Presiona cualquier tecla \u2014',
            curses.color_pair(3) | curses.A_BOLD)
    stdscr.refresh(); stdscr.getch(); stdscr.nodelay(True)

# ─────────────────────────────────────────────────
#  PANTALLA DE VICTORIA
# ─────────────────────────────────────────────────
def pantalla_victoria(stdscr, puntos=0):
    frames = 0
    stdscr.nodelay(True)
    lineas = [
        "  \u2554\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2557  ",
        "  \u2551   \u2605 \u2605 \u2605  VICTORIA  \u2605 \u2605 \u2605   \u2551  ",
        "  \u2560\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2563  ",
        "  \u2551  \xa1El Gran Cursor recuperado! \u2551  ",
        "  \u2551  La terminal ha sido         \u2551  ",
        "  \u2551  RESTAURADA.  > _            \u2551  ",
        "  \u2551  Puntos: {:>6d}             \u2551  ".format(puntos),
        "  \u255a\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u255d  ",
    ]
    colores = [3, 4, 2, 5, 3, 4, 2]
    while frames < 100:
        stdscr.clear()
        h, w = stdscr.getmaxyx()
        for i, l in enumerate(lineas):
            col = colores[(i + frames // 10) % len(colores)]
            safestr(stdscr, h // 2 - 4 + i,
                    max(0, w // 2 - len(l) // 2), l,
                    curses.color_pair(col) | curses.A_BOLD)
        for _ in range(5):
            ry = random.randint(1, h // 2 - 5)
            rx = random.randint(2, w - 3)
            for ch, dy, dx in [('*', 0, 0), ('\xb0', -1, 0), ('o', 1, 0),
                                ('+', 0, -1), ('+', 0, 1)]:
                safestr(stdscr, ry + dy, rx + dx, ch,
                        curses.color_pair(random.choice([3, 4, 2, 5, 6])))
        stdscr.refresh(); time.sleep(0.05); frames += 1
    stdscr.nodelay(False)
    safestr(stdscr, h // 2 + 5, w // 2 - 14,
            '\u2014 Presiona cualquier tecla \u2014',
            curses.color_pair(3) | curses.A_BOLD)
    stdscr.refresh(); stdscr.getch(); stdscr.nodelay(True)

# ─────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────
def main(stdscr):
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_RED,     -1)
    curses.init_pair(2, curses.COLOR_WHITE,   -1)
    curses.init_pair(3, curses.COLOR_CYAN,    -1)
    curses.init_pair(4, curses.COLOR_YELLOW,  -1)
    curses.init_pair(5, curses.COLOR_GREEN,   -1)
    curses.init_pair(6, curses.COLOR_MAGENTA, -1)
    curses.init_pair(7, curses.COLOR_RED,     -1)
    curses.init_pair(8, curses.COLOR_BLACK,   -1)
    if curses.COLORS >= 256:
        curses.init_pair(8, 240, -1)

    curses.curs_set(0)
    stdscr.keypad(True)
    stdscr.nodelay(True)

    midi = _asset('dnb_8bit_loop.mid')
    musica = MusicaFondo(midi)
    musica.iniciar()

    start_nivel = pantalla_intro(stdscr)

    niveles = [
        (1, nivel1,  None,                    None),
        (2, nivel2,  2, '>> NUCLEO CORRUPTO <<'),
        (3, nivel3,  3, '>> FIREWALL INFERNAL <<'),
        (4, nivel4,  4, '>> RAM CORRUPTA <<'),
        (5, nivel5,  5, '>> KERNEL DEL CAOS <<'),
    ]

    resultado = 'nivel_sig'
    puntos_totales = 0
    for num, fn, trans_num, trans_titulo in niveles:
        if num < start_nivel:
            continue
        if trans_num and num == start_nivel and num > 1:
            pantalla_transicion(stdscr, trans_num, trans_titulo)
        elif trans_num and num > start_nivel:
            if resultado != 'nivel_sig':
                break
            pantalla_transicion(stdscr, trans_num, trans_titulo)
        resultado, pts = fn(stdscr)
        puntos_totales += pts
        if resultado != 'nivel_sig':
            break

    musica.detener()

    if resultado == 'victoria':
        pantalla_victoria(stdscr, puntos_totales)
    elif resultado == 'game_over':
        pantalla_game_over(stdscr, puntos_totales)

if __name__ == '__main__':
    import pygame_engine
    pygame_engine.wrapper(main)
