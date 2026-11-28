"""Genera los efectos de sonido del juego (síntesis propia, sin derechos de terceros).

Uso: python sonidos/generar_sonidos.py
"""

import math
import os
import random
import struct
import wave

FREC = 44100
CARPETA = os.path.dirname(os.path.abspath(__file__))


def guardar(nombre, muestras):
    pico = max(1e-9, max(abs(m) for m in muestras))
    with wave.open(os.path.join(CARPETA, nombre), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(FREC)
        w.writeframes(b"".join(struct.pack("<h", int(m / pico * 0.85 * 32767)) for m in muestras))


def click_jugar():
    """Golpe de piedra grave + campanada metálica breve."""
    rnd = random.Random(7)
    dur = 0.9
    muestras = []
    ruido = 0.0
    for i in range(int(FREC * dur)):
        t = i / FREC
        # golpe: seno grave con caída de tono y ruido filtrado
        tono = 70 + 60 * math.exp(-t * 30)
        golpe = math.sin(2 * math.pi * tono * t) * math.exp(-t * 14)
        ruido = ruido * 0.82 + rnd.uniform(-1, 1) * 0.18
        polvo = ruido * math.exp(-t * 22) * 0.9
        # campanada: parciales inarmónicos con caída lenta
        campana = sum(
            a * math.sin(2 * math.pi * f * t)
            for f, a in ((660, 0.5), (1663, 0.25), (2510, 0.12))
        ) * math.exp(-t * 4.5) * min(1, t / 0.004) * 0.45
        muestras.append(golpe + polvo + campana)
    return muestras


if __name__ == "__main__":
    guardar("click.wav", click_jugar())
    print("Generado sonidos/click.wav")
