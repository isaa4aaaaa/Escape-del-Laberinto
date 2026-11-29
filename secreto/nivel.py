"""Mapa de la cámara secreta (extra, fuera del enunciado del proyecto).

A = escarabajo (A*), B = estatua (alfa-beta), C = centinela (lógica).
Mismas convenciones de coordenadas que juego/niveles.py.
"""

from juego.niveles import PATRULLA_NIVEL_3, TAM

NUMERO = 4
NOMBRE = "Cámara secreta"

MAPA = [
    "A........E",
    ".##.#...C.",
    "....#.#...",
    ".#.....#..",
    ".#.##.....",
    "....#..#.#",
    "##.....#..",
    "...#.#....",
    ".#...#.##.",
    "P..#.....B",
]

LETRAS_GUARDIAN = {"A": 1, "B": 2, "C": 3}

# El centinela recorre la misma ronda del nivel 3, pero empieza en (9, 9),
# que es el índice 1 de PATRULLA_NIVEL_3.
INDICE_PATRULLA_INICIAL = PATRULLA_NIVEL_3.index((9, 9))


class NivelSecreto:
    """Misma interfaz que juego.niveles.Nivel, con varios guardianes."""

    def __init__(self):
        self.numero = NUMERO
        self.nombre = NOMBRE
        self.muros = set()
        self.guardianes = []  # (tipo, posición inicial)
        for fila, linea in enumerate(MAPA):
            y = TAM - fila
            for col, c in enumerate(linea):
                x = col + 1
                if c == "#":
                    self.muros.add((x, y))
                elif c == "P":
                    self.inicio_jugador = (x, y)
                elif c == "E":
                    self.salida = (x, y)
                elif c in LETRAS_GUARDIAN:
                    self.guardianes.append((LETRAS_GUARDIAN[c], (x, y)))
        self.guardianes.sort()
        self.inicio_agente = self.guardianes[0][1]

    def libre(self, pos):
        x, y = pos
        return 1 <= x <= TAM and 1 <= y <= TAM and pos not in self.muros

    def vecinos(self, pos):
        x, y = pos
        return [p for p in ((x, y + 1), (x, y - 1), (x - 1, y), (x + 1, y)) if self.libre(p)]
