"""
web_server.py — Sirve Terminal Corrupta en el navegador via MJPEG + WebSocket.
Uso: python3 ascii/web_server.py
     Luego abre http://localhost:8081
"""

import os, sys, io, threading, queue, time

# ── Offscreen mode ANTES de que pygame se inicialice ─────────────────────────
os.environ['SDL_VIDEODRIVER']  = 'offscreen'
os.environ['SDL_AUDIODRIVER']  = 'dummy'
os.environ['SDL_NOMOUSE']      = '1'
os.environ['SDL_VIDEODRIVER']  = 'offscreen'
# Evitar conflicto con otro proceso SDL
os.environ['SDL_VIDEO_OFFSCREEN'] = '1'

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
import pygame_engine

# ── Colas compartidas ─────────────────────────────────────────────────────────
FRAME_QUEUE  = queue.Queue(maxsize=1)   # último frame JPEG
_pressed     = set()                    # teclas presionadas ahora

# ── Mapa de KeyboardEvent.key → pygame.K_* ───────────────────────────────────
PG_KEY_MAP = {
    'ArrowUp':    pygame.K_UP,
    'ArrowDown':  pygame.K_DOWN,
    'ArrowLeft':  pygame.K_LEFT,
    'ArrowRight': pygame.K_RIGHT,
    ' ':          pygame.K_SPACE,
    'z':          pygame.K_z,
    'Z':          pygame.K_z,
    'x':          pygame.K_x,
    'X':          pygame.K_x,
    'f':          pygame.K_f,
    'F':          pygame.K_f,
    's':          pygame.K_s,
    'S':          pygame.K_s,
    'q':          pygame.K_q,
    'Q':          pygame.K_q,
    '1':          pygame.K_1,
    '2':          pygame.K_2,
    '3':          pygame.K_3,
    '4':          pygame.K_4,
    '5':          pygame.K_5,
    'Enter':      pygame.K_RETURN,
    'Escape':     pygame.K_ESCAPE,
}

# ── Fake get_pressed para movimiento continuo ─────────────────────────────────
class _FakeKeys:
    def __getitem__(self, key):
        return key in _pressed

_fake_keys = _FakeKeys()
pygame.key.get_pressed = lambda: _fake_keys

# ── Parche Screen.refresh → captura JPEG ─────────────────────────────────────
_orig_refresh = pygame_engine.Screen.refresh

def _patched_refresh(self):
    for scan_y in range(0, pygame_engine.WIN_H, 2):
        self._screen.blit(self._scanline, (0, scan_y))
    pygame.display.flip()
    self._clock.tick(pygame_engine.FPS_CAP)
    self._frame += 1

    surf = pygame.display.get_surface()
    if surf:
        buf = io.BytesIO()
        pygame.image.save(surf, buf, 'JPEG')
        jpg = buf.getvalue()
        try:
            FRAME_QUEUE.get_nowait()
        except queue.Empty:
            pass
        try:
            FRAME_QUEUE.put_nowait(jpg)
        except queue.Full:
            pass

pygame_engine.Screen.refresh = _patched_refresh

# ── Flask ─────────────────────────────────────────────────────────────────────
from flask import Flask, Response, render_template_string, send_from_directory
from flask_sock import Sock
import json

app  = Flask(__name__)
sock = Sock(app)

# ── HTML de la página ─────────────────────────────────────────────────────────
HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Terminal Corrupta v0.3-beta</title>
<style>
  * { margin:0; padding:0; box-sizing:border-box; }
  body {
    background:#0a0a12;
    color:#aaffaa;
    font-family:'Courier New',monospace;
    display:flex; flex-direction:column;
    align-items:center; min-height:100vh;
    padding:10px;
  }
  h1 { color:#ff4444; font-size:1.1em; margin-bottom:6px;
       text-shadow:0 0 8px #ff0000; letter-spacing:2px; }
  #game-wrap {
    border:2px solid #ff4444;
    box-shadow:0 0 20px #ff000066;
    display:inline-block;
    line-height:0;
  }
  #stream {
    display:block;
    width:816px; height:480px;
    image-rendering:pixelated;
  }
  #controls {
    margin-top:10px;
    display:flex; gap:20px; flex-wrap:wrap; justify-content:center;
  }
  .ctrl-group {
    background:#111122; border:1px solid #333366;
    border-radius:6px; padding:8px 14px;
    font-size:0.78em; line-height:1.8;
  }
  .ctrl-group b { color:#ffdd00; }
  kbd {
    background:#222244; color:#88aaff;
    border:1px solid #4444aa; border-radius:3px;
    padding:1px 5px; font-size:0.85em;
  }
  #status {
    margin-top:8px; font-size:0.8em;
    color:#448844;
  }
  #music-bar {
    margin-top:8px;
    display:flex; align-items:center; gap:10px;
    background:#111122; border:1px solid #333366;
    border-radius:6px; padding:6px 14px;
    font-size:0.8em;
  }
  #music-bar span { color:#ffdd00; }
  #music-bar audio { height:28px; flex:1; min-width:180px; }
  /* D-pad móvil */
  #dpad {
    display:none;
    margin-top:12px;
    position:relative; width:140px; height:140px;
  }
  .dp-btn {
    position:absolute;
    width:44px; height:44px;
    background:#222244; border:2px solid #4444aa;
    border-radius:6px; color:#88aaff;
    font-size:1.4em; cursor:pointer;
    display:flex; align-items:center; justify-content:center;
    user-select:none;
    -webkit-tap-highlight-color:transparent;
  }
  .dp-btn:active { background:#334488; }
  #dp-up   { top:0;   left:48px; }
  #dp-down { bottom:0; left:48px; }
  #dp-left { top:48px; left:0; }
  #dp-right{ top:48px; right:0; }
  #dp-jump { bottom:0; right:0; background:#332200; border-color:#884400; }
  #dp-fire { bottom:0; left:0;  background:#330022; border-color:#880044; }
  @media (max-width:860px) {
    #stream { width:100vw; height:auto; }
    #dpad   { display:block; }
  }
</style>
</head>
<body>
<h1>💀 TERMINAL CORRUPTA v0.3-beta 💀</h1>
<div id="game-wrap">
  <img id="stream" src="/stream" alt="game stream">
</div>
<div id="controls">
  <div class="ctrl-group">
    <b>Moverse</b><br>
    <kbd>←</kbd><kbd>→</kbd> caminar &nbsp;
    <kbd>Shift+→</kbd> correr<br>
    <kbd>↑</kbd> o <kbd>Space</kbd> saltar
  </div>
  <div class="ctrl-group">
    <b>Armas</b><br>
    <kbd>Z</kbd> disparo &nbsp;
    <kbd>X</kbd> lanzallamas<br>
    <kbd>S</kbd> desinfectador &nbsp;
    <kbd>F</kbd> recoger arma
  </div>
  <div class="ctrl-group">
    <b>Menú / niveles</b><br>
    <kbd>1</kbd>–<kbd>5</kbd> nivel directo<br>
    <kbd>Q</kbd> salir de nivel &nbsp;
    <kbd>Esc</kbd> menú
  </div>
</div>
<div id="status">Conectando…</div>
<div id="music-bar">
  <span>🎵 ADHD</span>
  <audio id="bgm" src="/music/adhd.mp3" loop controls autoplay></audio>
</div>

<!-- D-pad táctil (móvil) -->
<div id="dpad">
  <div class="dp-btn" id="dp-up"    data-key="ArrowUp">▲</div>
  <div class="dp-btn" id="dp-down"  data-key="ArrowDown">▼</div>
  <div class="dp-btn" id="dp-left"  data-key="ArrowLeft">◀</div>
  <div class="dp-btn" id="dp-right" data-key="ArrowRight">▶</div>
  <div class="dp-btn" id="dp-jump"  data-key=" ">⬆</div>
  <div class="dp-btn" id="dp-fire"  data-key="z">🔫</div>
</div>

<script>
const ws  = new WebSocket('ws://' + location.host + '/input');
const sta = document.getElementById('status');

ws.onopen  = () => { sta.textContent = '✅ Conectado — enfoca la ventana y usa el teclado'; sta.style.color='#44ff44';
  // Intentar autoplay (requiere interacción previa en algunos navegadores)
  const bgm = document.getElementById('bgm');
  bgm.volume = 0.7;
  bgm.play().catch(() => {}); };
ws.onclose = () => { sta.textContent = '❌ Desconectado'; sta.style.color='#ff4444'; };
ws.onerror = () => { sta.textContent = '⚠ Error de conexión'; sta.style.color='#ffaa00'; };

function send(type, key) {
  if (ws.readyState === WebSocket.OPEN)
    ws.send(JSON.stringify({type, key}));
}

// Teclado
const ALLOWED = new Set([
  'ArrowUp','ArrowDown','ArrowLeft','ArrowRight',' ',
  'z','Z','x','X','f','F','s','S','q','Q',
  '1','2','3','4','5','Enter','Escape'
]);

document.addEventListener('keydown', e => {
  if (ALLOWED.has(e.key)) { e.preventDefault(); send('keydown', e.key); }
});
document.addEventListener('keyup', e => {
  if (ALLOWED.has(e.key)) { e.preventDefault(); send('keyup', e.key); }
});

// D-pad táctil
document.querySelectorAll('.dp-btn').forEach(btn => {
  const key = btn.dataset.key;
  btn.addEventListener('touchstart', e => { e.preventDefault(); send('keydown', key); });
  btn.addEventListener('touchend',   e => { e.preventDefault(); send('keyup',   key); });
  btn.addEventListener('mousedown',  ()  => send('keydown', key));
  btn.addEventListener('mouseup',    ()  => send('keyup',   key));
});
</script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML)


GAME_DIR = os.path.dirname(os.path.abspath(__file__))

@app.route('/music/<path:filename>')
def music(filename):
    return send_from_directory(GAME_DIR, filename)


def _gen_frames():
    """Generador MJPEG infinito."""
    while True:
        try:
            jpg = FRAME_QUEUE.get(timeout=1.0)
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + jpg + b'\r\n')
        except queue.Empty:
            continue


@app.route('/stream')
def stream():
    return Response(_gen_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


@sock.route('/input')
def ws_input(ws):
    while True:
        try:
            data = ws.receive(timeout=30)
        except Exception:
            break
        if not data:
            continue
        try:
            msg      = json.loads(data)
            ev_type  = msg.get('type')
            key_name = msg.get('key', '')
            pg_key   = PG_KEY_MAP.get(key_name)
            if pg_key is None:
                continue
            if ev_type == 'keydown':
                _pressed.add(pg_key)
                pygame.event.post(pygame.event.Event(
                    pygame.KEYDOWN,
                    key=pg_key, mod=0, unicode=key_name if len(key_name)==1 else ''))
            elif ev_type == 'keyup':
                _pressed.discard(pg_key)
                pygame.event.post(pygame.event.Event(
                    pygame.KEYUP, key=pg_key, mod=0))
        except Exception:
            pass


def _run_game():
    """Hilo del juego — se reinicia si termina."""
    import juego_8bit
    while True:
        try:
            pygame_engine.wrapper(juego_8bit.main)
        except SystemExit:
            pass
        except Exception as exc:
            print(f"[game] excepción: {exc}", flush=True)
        time.sleep(1)


if __name__ == '__main__':
    print("🎮  Iniciando Terminal Corrupta…")
    game_thread = threading.Thread(target=_run_game, daemon=True)
    game_thread.start()

    # Esperar primer frame
    print("⏳  Esperando primer frame…", end='', flush=True)
    for _ in range(60):
        if not FRAME_QUEUE.empty():
            break
        time.sleep(0.5)
    print(" listo!")

    print("🌐  Abre tu navegador en: http://localhost:8081")
    app.run(host='0.0.0.0', port=8081, debug=False, threaded=True)
