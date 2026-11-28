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


def env(t, ataque, caida):
    return min(1, t / ataque) * math.exp(-t * caida)


def paso_jugador():
    """Paso suave sobre arena: ruido filtrado corto con un leve golpe."""
    rnd = random.Random(11)
    muestras, lp = [], 0.0
    for i in range(int(FREC * 0.16)):
        t = i / FREC
        lp = lp * 0.6 + rnd.uniform(-1, 1) * 0.4
        golpe = math.sin(2 * math.pi * 110 * t) * env(t, 0.002, 40)
        muestras.append(lp * env(t, 0.003, 35) + golpe * 0.6)
    return muestras


def paso_escarabajo():
    """Nivel 1: patitas rápidas (tres chasquidos secos)."""
    rnd = random.Random(21)
    muestras = []
    for i in range(int(FREC * 0.22)):
        t = i / FREC
        v = 0.0
        for k, inicio in enumerate((0.0, 0.055, 0.11)):
            tt = t - inicio
            if tt >= 0:
                v += rnd.uniform(-1, 1) * env(tt, 0.001, 90) * (1 - 0.2 * k)
                v += math.sin(2 * math.pi * 1800 * tt) * env(tt, 0.001, 120) * 0.3
        muestras.append(v)
    return muestras


def paso_estatua():
    """Nivel 2: piedra que se arrastra y golpea (grave y pesado)."""
    rnd = random.Random(31)
    muestras, lp = [], 0.0
    for i in range(int(FREC * 0.45)):
        t = i / FREC
        lp = lp * 0.93 + rnd.uniform(-1, 1) * 0.07
        arrastre = lp * 4 * (min(1, t / 0.05)) * math.exp(-t * 7)
        golpe = math.sin(2 * math.pi * (55 + 40 * math.exp(-t * 25)) * t) * env(t, 0.004, 9)
        muestras.append(arrastre + golpe)
    return muestras


def paso_centinela():
    """Nivel 3: paso metálico con tintineo del farol."""
    rnd = random.Random(41)
    muestras = []
    for i in range(int(FREC * 0.35)):
        t = i / FREC
        golpe = rnd.uniform(-1, 1) * env(t, 0.002, 45) * 0.7
        golpe += math.sin(2 * math.pi * 140 * t) * env(t, 0.002, 30)
        tin = sum(a * math.sin(2 * math.pi * f * t) for f, a in ((2100, 0.3), (3170, 0.2)))
        muestras.append(golpe + tin * env(t, 0.002, 12))
    return muestras


def campanas(notas, separacion, cola, brillo=1.0):
    """Arpegio de campanas (fundamental + parciales) para fanfarrias cortas."""
    dur = separacion * len(notas) + cola
    muestras = [0.0] * int(FREC * dur)
    for k, f in enumerate(notas):
        inicio = int(FREC * separacion * k)
        for i in range(int(FREC * cola)):
            t = i / FREC
            v = (math.sin(2 * math.pi * f * t)
                 + 0.35 * brillo * math.sin(2 * math.pi * f * 2 * t)
                 + 0.15 * brillo * math.sin(2 * math.pi * f * 3.01 * t))
            muestras[inicio + i] += v * env(t, 0.004, 3.2)
    return muestras


def meta_nivel():
    """Llegar a la salida de una cámara: arpegio ascendente (Do mayor)."""
    return campanas([523.25, 659.25, 783.99, 1046.5], 0.09, 1.1)


def meta_final():
    """Salir del laberinto (cámara III): fanfarria más larga con acorde final."""
    notas = [392.0, 523.25, 659.25, 783.99, 1046.5]
    m = campanas(notas, 0.11, 1.8)
    acorde = campanas([523.25, 659.25, 783.99], 0.0, 1.8, brillo=0.7)
    inicio = int(FREC * 0.11 * len(notas))
    m += [0.0] * max(0, inicio + len(acorde) - len(m))
    for i, v in enumerate(acorde):
        m[inicio + i] += v * 0.8
    return m


if __name__ == "__main__":
    sonidos = {
        "click.wav": click_jugar(),
        "paso_jugador.wav": paso_jugador(),
        "paso_escarabajo.wav": paso_escarabajo(),
        "paso_estatua.wav": paso_estatua(),
        "paso_centinela.wav": paso_centinela(),
        "meta.wav": meta_nivel(),
        "meta_final.wav": meta_final(),
    }
    for nombre, muestras in sonidos.items():
        guardar(nombre, muestras)
        print(f"Generado sonidos/{nombre}")
