"""Genera la música de la cámara secreta (síntesis propia, sin material de terceros).

Uso: python -m secreto.generar_musica
"""

import math
import os
import random

from sonidos.generar_sonidos import FREC, guardar_en

SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "musica_secreto.wav")


def musica_secreta():
    """Bucle tenebroso y tenso (~19 s, sin cortes al repetirse):
    dron grave con batido, latido de corazón, tritono que respira y
    un pulso agudo inquietante. Todas las frecuencias y periodos completan
    ciclos enteros en la duración del bucle para que empalme perfecto."""
    rnd = random.Random(77)
    largo = 19.2
    n = int(FREC * largo)

    def ajustar(f):
        return round(f * largo) / largo

    dron = [ajustar(f) for f in (36.71, 37.2, 73.42, 103.83)]  # re, batido, re8, sol# (tritono)
    agudos = [ajustar(f) for f in (587.33, 622.25, 830.61)]     # re, mib, sol#: cluster disonante
    latido_cada = 0.8  # 24 latidos por bucle
    muestras = []
    lp = 0.0
    for i in range(n):
        t = i / FREC
        # dron grave con lenta respiración (periodo = largo / 2)
        resp = 0.65 + 0.35 * math.sin(2 * math.pi * t * 2 / largo)
        v = sum(math.sin(2 * math.pi * f * t) * a for f, a in zip(dron, (1.0, 0.8, 0.5, 0.35))) * 0.35 * resp
        # latido doble: "pum-pum"
        fase = t % latido_cada
        for desfase, fuerza in ((0.0, 1.0), (0.18, 0.7)):
            tt = fase - desfase
            if 0 <= tt < 0.25:
                v += math.sin(2 * math.pi * (48 + 30 * math.exp(-tt * 30)) * tt) * math.exp(-tt * 16) * 0.9 * fuerza
        # cluster agudo que aparece y desaparece (periodo = largo / 4)
        ola = max(0.0, math.sin(2 * math.pi * t * 4 / largo)) ** 3
        trem = 0.6 + 0.4 * math.sin(2 * math.pi * t * 48 / largo)
        v += sum(math.sin(2 * math.pi * f * t) for f in agudos) * 0.05 * ola * trem
        # viento/ruido muy filtrado
        lp = lp * 0.995 + rnd.uniform(-1, 1) * 0.005
        v += lp * 3.0 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 3 / largo))
        muestras.append(v)
    return muestras


if __name__ == "__main__":
    guardar_en(SALIDA, musica_secreta())
    print("Generado secreto/musica_secreto.wav")
