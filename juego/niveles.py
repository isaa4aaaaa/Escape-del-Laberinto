"""Escenarios del proyecto (anexo del enunciado).

Coordenadas: (x, y) con (1, 1) en la esquina inferior izquierda y (10, 10)
en la superior derecha. La primera fila de texto corresponde a y = 10.
"""

TAM = 10

MAPAS = {
    1: [
        "....#..G.E",
        ".....#....",
        "..#.......",
        "......#...",
        "...#......",
        ".....##...",
        "..##......",
        "......#...",
        "...#..#...",
        "P..#......",
    ],
    2: [
        "......G..E",
        ".##...#...",
        "...#..#...",
        ".#.#......",
        ".#...##...",
        "...#......",
        "##.#.###..",
        "...#......",
        ".##..#..#.",
        "P....#....",
    ],
    3: [
        "......#..E",
        "......#G..",
        "....#.....",
        "......#...",
        "...#......",
        ".....#....",
        ".##..#....",
        ".....#....",
        "..##......",
        "P.........",
    ],
    # Cámara secreta (no forma parte del enunciado): los tres guardianes a la vez.
    # A = escarabajo (A*), B = estatua (alfa-beta), C = centinela (lógica).
    4: [
        "A.....#..E",
        ".##.#...C.",
        "....#.#...",
        ".#.....#..",
        ".#.##.....",
        "....#..#.#",
        "##.....#..",
        "...#.#....",
        ".#...#.##.",
        "P..#.....B",
    ],
}

NOMBRES = {1: "Búsqueda A*", 2: "Minimax alfa-beta", 3: "Agente lógico", 4: "Cámara secreta"}

PATRULLA_NIVEL_3 = [(8, 9), (9, 9), (9, 8), (8, 8)]
PATRULLA_SECRETA = [(9, 9), (8, 9), (8, 8), (9, 8)]
PATRULLAS = {3: PATRULLA_NIVEL_3, 4: PATRULLA_SECRETA}

# Letra del mapa -> tipo de guardián (1: A*, 2: alfa-beta, 3: lógico)
LETRAS_GUARDIAN = {"A": 1, "B": 2, "C": 3}

MOVIMIENTOS = {"arriba": (0, 1), "abajo": (0, -1), "izquierda": (-1, 0), "derecha": (1, 0)}


class Nivel:
    def __init__(self, numero):
        self.numero = numero
        self.nombre = NOMBRES[numero]
        self.muros = set()
        self.guardianes = []  # lista de (tipo, posición inicial)
        self.patrulla = PATRULLAS.get(numero)
        for fila, linea in enumerate(MAPAS[numero]):
            y = TAM - fila
            for col, c in enumerate(linea):
                x = col + 1
                if c == "#":
                    self.muros.add((x, y))
                elif c == "P":
                    self.inicio_jugador = (x, y)
                elif c == "G":
                    self.inicio_agente = (x, y)
                    self.guardianes.append((numero, (x, y)))
                elif c in LETRAS_GUARDIAN:
                    self.guardianes.append((LETRAS_GUARDIAN[c], (x, y)))
                elif c == "E":
                    self.salida = (x, y)
        self.guardianes.sort()
        if not hasattr(self, "inicio_agente"):
            self.inicio_agente = self.guardianes[0][1]

    def libre(self, pos):
        x, y = pos
        return 1 <= x <= TAM and 1 <= y <= TAM and pos not in self.muros

    def vecinos(self, pos):
        """Celdas libres alcanzables en un movimiento (arriba, abajo, izq., der.)."""
        x, y = pos
        return [(x + dx, y + dy) for dx, dy in MOVIMIENTOS.values() if self.libre((x + dx, y + dy))]
