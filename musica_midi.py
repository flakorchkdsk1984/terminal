"""
musica_midi.py
==============
Reproduce un archivo MIDI en loop como música de fondo
para el juego ASCII. Reemplaza la llamada a mpg123/mp3.

Dependencias:
    pip install pygame

Uso en animacion.py:
    from musica_midi import MusicaFondo
    musica = MusicaFondo('dnb_8bit_loop.mid')
    musica.iniciar()
    # ... juego ...
    musica.detener()
"""

import threading
import os

class MusicaFondo:
    def __init__(self, archivo_midi: str):
        self.archivo = os.path.abspath(archivo_midi)
        self._hilo = None
        self._activo = False

    def iniciar(self):
        """Inicia la reproducción en un hilo separado (no bloquea curses)."""
        try:
            import pygame
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            pygame.mixer.music.load(self.archivo)
            pygame.mixer.music.set_volume(0.75)
            pygame.mixer.music.play(loops=-1)
            self._activo = True
        except Exception:
            pass  # sin audio disponible — el juego continúa sin música

    def detener(self):
        """Detiene la música limpiamente."""
        try:
            import pygame
            pygame.mixer.music.stop()
            pygame.mixer.quit()
        except Exception:
            pass
        self._activo = False

    def volumen(self, nivel: float):
        """Ajusta el volumen (0.0 a 1.0)."""
        try:
            import pygame
            pygame.mixer.music.set_volume(max(0.0, min(1.0, nivel)))
        except Exception:
            pass


# ── Ejemplo de integración en animacion.py ──────────────────────────────────
#
#   import os, curses
#   from musica_midi import MusicaFondo
#
#   def main(stdscr):
#       midi = os.path.join(os.path.dirname(__file__), 'dnb_8bit_loop.mid')
#       musica = MusicaFondo(midi)
#       musica.iniciar()
#
#       # ... tu bucle principal con curses ...
#
#       while True:
#           key = stdscr.getch()
#           if key == ord('q'):
#               musica.detener()
#               break
#           # resto de lógica ...
#
#   curses.wrapper(main)
