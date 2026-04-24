import curses
import time
import subprocess
import os
import random

chars = ['/', '|', '\\', '|']

ANCHO = 58
SUELO = 16

PLATAFORMAS = [
    (5,  15, 12),
    (20, 30,  9),
    (35, 45, 12),
    (48, 56,  8),
    (10, 20,  5),
    (28, 40,  5),
]

GRAVEDAD     = 0.3
FUERZA_SALTO = -2.2
TECHO        = 2

NUBE_FORMA = ['  .--.  ', ' (    ) ', "  '--'  "]
NUBE_W = len(NUBE_FORMA[0])
NUBE_H = len(NUBE_FORMA)

def generar_nubes():
    nubes = []
    for _ in range(6):
        nx = random.randint(0, ANCHO)
        ny = random.randint(1, 4)
        nubes.append([nx, ny])
    return nubes

def en_nube(x, y, nubes):
    iy = int(round(y))
    for (nx, ny) in nubes:
        for dy in range(NUBE_H):
            if iy == ny + dy and nx <= x < nx + NUBE_W:
                return True
    return False

def char_salto(vel_y, vel_x):
    """Animación ASCII según la trayectoria del salto."""
    if vel_y < -1.5:
        if vel_x > 0:  return '↗'
        if vel_x < 0:  return '↖'
        return '↑'
    elif vel_y < 0:
        if vel_x > 0:  return '~'
        if vel_x < 0:  return '~'
        return '*'
    elif abs(vel_y) < 0.4:   # pico del salto
        return '¯' if vel_x >= 0 else '¯'
    elif vel_y < 1.5:
        if vel_x > 0:  return '~'
        if vel_x < 0:  return '~'
        return '*'
    else:
        if vel_x > 0:  return '↘'
        if vel_x < 0:  return '↙'
        return '↓'

def main(stdscr):
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_RED,    -1)
    curses.init_pair(2, curses.COLOR_WHITE,  -1)
    curses.init_pair(3, curses.COLOR_CYAN,   -1)
    curses.init_pair(4, curses.COLOR_YELLOW, -1)

    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.keypad(True)

    música = os.path.join(os.path.dirname(__file__), 'adhd.mp3')
    proc = subprocess.Popen(['mpg123', '--loop', '-1', '-q', música],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    x        = 2
    y        = float(SUELO)
    vel_y    = 0.0
    vel_x    = 0.0          # velocidad horizontal de salto diagonal
    idx      = 0
    direccion = 1
    en_suelo = True
    nubes    = generar_nubes()
    tick     = 0
    aterrizaje_frame = 0    # frames del efecto de aterrizaje

    while True:
        stdscr.clear()
        stdscr.addstr(0, 0, "← → mover | ESPACIO saltar diagonal | q salir")

        # mover nubes
        if tick % 4 == 0:
            for nube in nubes:
                nube[0] -= 1
                if nube[0] + NUBE_W < 0:
                    nube[0] = ANCHO
                    nube[1] = random.randint(1, 4)

        # dibujar nubes
        for (nx, ny) in nubes:
            for dy, linea in enumerate(NUBE_FORMA):
                try:
                    stdscr.addstr(ny + dy, nx, linea, curses.color_pair(2))
                except curses.error:
                    pass

        # suelo
        try:
            stdscr.addstr(SUELO + 1, 0, '═' * (ANCHO + 2))
        except curses.error:
            pass

        # plataformas
        for (px1, px2, py) in PLATAFORMAS:
            try:
                stdscr.addstr(py + 1, px1, '▀' * (px2 - px1))
            except curses.error:
                pass

        # elegir carácter y color
        iy = int(round(y))
        if aterrizaje_frame > 0:
            char  = '_'
            color = curses.color_pair(4) | curses.A_BOLD
            aterrizaje_frame -= 1
        elif not en_suelo:
            char  = char_salto(vel_y, vel_x)
            color = curses.color_pair(4) | curses.A_BOLD
        else:
            char  = chars[int(x) % len(chars)]   # cicla con la posición x
            color = curses.color_pair(1) if en_nube(x, y, nubes) else curses.color_pair(3)
            color |= curses.A_BOLD

        try:
            stdscr.addstr(iy, int(x), char, color)
        except curses.error:
            pass

        stdscr.refresh()

        key = stdscr.getch()
        if key == curses.KEY_RIGHT:
            direccion = 1
            if en_suelo:
                x = min(x + 1, ANCHO)
                idx += 1          # cicla / | \ | al caminar
        elif key == curses.KEY_LEFT:
            direccion = -1
            if en_suelo:
                x = max(x - 1, 0)
                idx += 1          # cicla / | \ | al caminar
        elif key == ord(' ') and en_suelo:
            vel_y    = FUERZA_SALTO
            vel_x    = direccion * 0.8   # impulso diagonal
            en_suelo = False
        elif key == ord('q'):
            proc.terminate()
            break

        # física
        prev_y = y
        vel_y += GRAVEDAD
        y     += vel_y

        # movimiento diagonal automático en el aire + cicla animación
        if not en_suelo:
            x = max(0.0, min(float(ANCHO), x + vel_x))
            idx += 1              # cicla animación de salto/caída

        en_suelo = False

        # colisión techo
        if y < TECHO:
            y, vel_y = float(TECHO), 0.0

        # colisión suelo
        if y >= SUELO:
            if not en_suelo:
                aterrizaje_frame = 3
            y, vel_y, vel_x, en_suelo = float(SUELO), 0.0, 0.0, True

        # colisión plataformas
        if vel_y >= 0 and not en_suelo:
            for (px1, px2, py) in PLATAFORMAS:
                if px1 <= int(x) < px2 and round(prev_y) <= py <= round(y):
                    aterrizaje_frame = 3
                    y, vel_y, vel_x, en_suelo = float(py), 0.0, 0.0, True
                    break

        tick += 1
        time.sleep(0.05)

curses.wrapper(main)
