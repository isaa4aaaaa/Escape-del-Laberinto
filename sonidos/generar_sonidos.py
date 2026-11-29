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
    guardar_en(os.path.join(CARPETA, nombre), muestras)


def guardar_en(ruta, muestras):
    pico = max(1e-9, max(abs(m) for m in muestras))
    with wave.open(ruta, "wb") as w:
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


def atrapado():
    """Captura: golpe seco, rugido grave disonante y acorde que cae."""
    rnd = random.Random(51)
    dur = 1.6
    muestras, lp = [], 0.0
    for i in range(int(FREC * dur)):
        t = i / FREC
        lp = lp * 0.9 + rnd.uniform(-1, 1) * 0.1
        golpe = (rnd.uniform(-1, 1) * 0.8 + math.sin(2 * math.pi * 60 * t)) * env(t, 0.002, 18)
        caida = 1 - 0.45 * min(1, t / 1.2)  # el tono desciende
        rugido = sum(
            math.sin(2 * math.pi * f * caida * t + 0.6 * math.sin(2 * math.pi * 7 * t))
            for f in (98.0, 103.8, 146.8)  # sol, sol# y re: choque disonante
        ) / 3
        rugido *= env(t, 0.03, 1.6) * (0.8 + 0.4 * lp * 8)
        muestras.append(golpe + rugido * 0.9)
    return muestras


def nota(f, dur, vol=1.0, tipo="campana"):
    m = []
    for i in range(int(FREC * dur)):
        t = i / FREC
        if tipo == "bajo":
            v = math.sin(2 * math.pi * f * t) + 0.3 * math.sin(2 * math.pi * f * 2 * t)
            v *= env(t, 0.01, 2.5)
        else:
            v = (math.sin(2 * math.pi * f * t) + 0.3 * math.sin(2 * math.pi * f * 2 * t)
                 + 0.12 * math.sin(2 * math.pi * f * 3.01 * t)) * env(t, 0.004, 3.5)
        m.append(v * vol)
    return m


def mezclar_en(dest, src, inicio):
    i0 = int(FREC * inicio)
    if i0 + len(src) > len(dest):
        dest.extend([0.0] * (i0 + len(src) - len(dest)))
    for i, v in enumerate(src):
        dest[i0 + i] += v


def celebracion():
    """Música de juego completado: fanfarria + melodía alegre con bajo (~11 s)."""
    F = {"G3": 196.0, "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.0,
         "A4": 440.0, "B4": 493.88, "C5": 523.25, "D5": 587.33, "E5": 659.25, "G5": 783.99,
         "C3": 130.81, "F3": 174.61, "A3": 220.0}
    pulso = 0.2
    melodia = [
        ("G4", 1), ("C5", 1), ("E5", 1), ("G5", 3),
        ("E5", 1), ("G5", 4), (None, 1),
        ("C5", 1), ("D5", 1), ("E5", 2), ("C5", 1), ("D5", 1), ("E5", 2),
        ("F4", 1), ("A4", 1), ("C5", 2), ("D5", 1), ("C5", 1), ("A4", 2),
        ("G4", 1), ("B4", 1), ("D5", 2), ("G5", 1), ("F4", 1), ("D5", 2),
        ("E5", 1), ("D5", 1), ("C5", 1), ("G4", 1), ("C5", 6),
    ]
    bajos = ["C3", "C3", "C3", "C3", "C3", "F3", "F3", "G3", "G3", "C3", "C3"]
    m = []
    t = 0.0
    for n, d in melodia:
        if n:
            mezclar_en(m, nota(F[n], d * pulso + 0.9, 0.55), t)
        t += d * pulso
    for k, b in enumerate(bajos):
        mezclar_en(m, nota(F[b], 4 * pulso + 0.4, 0.5, "bajo"), k * 4 * pulso)
    mezclar_en(m, nota(F["C4"], 2.0, 0.3), t - 6 * pulso)
    mezclar_en(m, nota(F["E4"], 2.0, 0.3), t - 6 * pulso)
    mezclar_en(m, nota(F["G4"], 2.0, 0.3), t - 6 * pulso)
    return m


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
    sonidos = {
        "click.wav": click_jugar(),
        "paso_jugador.wav": paso_jugador(),
        "paso_escarabajo.wav": paso_escarabajo(),
        "paso_estatua.wav": paso_estatua(),
        "paso_centinela.wav": paso_centinela(),
        "meta.wav": meta_nivel(),
        "atrapado.wav": atrapado(),
    }
    for nombre, muestras in sonidos.items():
        guardar(nombre, muestras)
        print(f"Generado sonidos/{nombre}")
    # La música de celebración va con las demás pistas del juego.
    ruta = os.path.join(os.path.dirname(CARPETA), "musica", "celebracion.wav")
    guardar_en(ruta, celebracion())
    print("Generado musica/celebracion.wav")
    guardar_en(os.path.join(os.path.dirname(ruta), "secreto.wav"), musica_secreta())
    print("Generado musica/secreto.wav")
