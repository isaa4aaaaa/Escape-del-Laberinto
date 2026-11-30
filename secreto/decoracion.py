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
    _madriguera,
    _bola_estiercol,
    _caparazon,
    _huellas,
    _musgo,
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

    # vetas caóticas con los colores de los tres guardianes (verde, gris y morado)
    vetas = pygame.Surface(sup.get_size(), pygame.SRCALPHA)
    for _ in range(22):
        color = rnd.choice(((90, 160, 100, 90), (170, 172, 180, 80), (170, 110, 210, 90)))
        x, y = rnd.randrange(sup.get_width()), rnd.randrange(sup.get_height())
        for _ in range(rnd.randint(4, 9)):
            nx, ny = x + rnd.randint(-30, 30), y + rnd.randint(-30, 30)
            pygame.draw.line(vetas, color, (x, y), (nx, ny), rnd.randint(1, 3))
            x, y = nx, ny
    # los bloques quedan limpios para distinguirse bien
    for (mx, my) in nivel.muros:
        pygame.draw.rect(vetas, (0, 0, 0, 0), ((mx - 1) * CELDA, (TAM - my) * CELDA, CELDA, CELDA))
    sup.blit(vetas, (0, 0))
    # manchas rojizas
    capa = pygame.Surface((CELDA, CELDA), pygame.SRCALPHA)
    for c in libres[:10]:
        capa.fill((0, 0, 0, 0))
        for _ in range(5):
            pygame.draw.circle(capa, (110, 30, 24, 70),
                               (rnd.randint(8, CELDA - 8), rnd.randint(8, CELDA - 8)), rnd.randint(4, 10))
        x0, y0 = centro(c)
        sup.blit(capa, (x0 - CELDA // 2, y0 - CELDA // 2))
    # rastros del escarabajo
    bichos = [_madriguera] * 2 + [_bola_estiercol] * 2 + [_caparazon] * 2 + [_huellas] * 3 + [_musgo] * 2
    for c, f in zip(libres[40:], bichos):
        f(sup, *centro(c), rnd)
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
