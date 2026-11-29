"""Decoración caótica de la cámara secreta: mezcla las tres guaridas."""

import random

import pygame

from juego.interfaz import (
    CELDA,
    TAM,
    _cabeza_rota,
    _cadena,
    _craneo,
    _escombros,
    _grieta,
    _hueso,
    _huevos,
    _runa,
    _telarana,
    _velas,
)
from juego.niveles import PATRULLA_NIVEL_3


def decorar_secreto(sup, nivel):
    rnd = random.Random(1004)
    reservadas = {nivel.inicio_jugador, nivel.salida} | {p for _, p in nivel.guardianes}
    reservadas |= set(PATRULLA_NIVEL_3)
    libres = [(x, y) for x in range(1, TAM + 1) for y in range(1, TAM + 1)
              if (x, y) not in nivel.muros and (x, y) not in reservadas]
    rnd.shuffle(libres)

    def centro(c):
        return (c[0] - 1) * CELDA + CELDA // 2, (TAM - c[1]) * CELDA + CELDA // 2

    # manchas rojizas
    capa = pygame.Surface((CELDA, CELDA), pygame.SRCALPHA)
    for c in libres[:10]:
        capa.fill((0, 0, 0, 0))
        for _ in range(5):
            pygame.draw.circle(capa, (110, 30, 24, 70),
                               (rnd.randint(8, CELDA - 8), rnd.randint(8, CELDA - 8)), rnd.randint(4, 10))
        x0, y0 = centro(c)
        sup.blit(capa, (x0 - CELDA // 2, y0 - CELDA // 2))
    # telarañas en rincones junto a muros o bordes
    rincones = []
    for (x, y) in libres:
        for dx, dy in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
            if (x + dx, y) in nivel.muros or (x, y + dy) in nivel.muros \
                    or not 1 <= x + dx <= TAM or not 1 <= y + dy <= TAM:
                rincones.append((x, y, dx, dy))
    rnd.shuffle(rincones)
    for x, y, dx, dy in rincones[:10]:
        px = (x - 1) * CELDA + (0 if dx < 0 else CELDA)
        py = (TAM - y) * CELDA + (0 if dy > 0 else CELDA)
        _telarana(sup, px, py, rnd.randint(28, 44), -dx, dy)
    # restos de las tres guaridas
    adornos = [_grieta] * 6 + [_escombros] * 5 + [_runa] * 3
    for c, f in zip(libres[10:], adornos):
        f(sup, *centro(c), rnd)
    resto = libres[10 + len(adornos):]
    for c in resto[:3]:
        _velas(sup, *centro(c), rnd)
    for c in resto[3:6]:
        _craneo(sup, *centro(c))
    for c in resto[6:9]:
        _hueso(sup, *centro(c), rnd)
    for c in resto[9:11]:
        _cabeza_rota(sup, *centro(c))
    for c in resto[11:13]:
        _cadena(sup, *centro(c), rnd)
    for c in resto[13:15]:
        _huevos(sup, *centro(c), rnd)
