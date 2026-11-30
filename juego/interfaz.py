"""Escape del laberinto: interfaz gráfica (PyGame).

Controles: flechas o WASD para moverse · 1-3 (o clic en cámaras) cambiar nivel ·
U deshacer · R reiniciar nivel · Enter continuar · F11 pantalla completa · Esc salir.
"""

import copy
import math
import os
import random
import sys

import pygame

try:
    from juego.agentes import mover_agente
    from juego.niveles import MOVIMIENTOS, PATRULLA_NIVEL_3, TAM, Nivel
except ImportError:
    from agentes import mover_agente
    from niveles import MOVIMIENTOS, PATRULLA_NIVEL_3, TAM, Nivel

# ------------------------------------------------------------------ medidas
ANCHO, ALTO = 1000, 772
PANEL_W = 240
CELDA = 56
TABLERO_X, TABLERO_Y = 318, 118
TABLERO_LADO = CELDA * TAM
DUR_PASO = 0.16  # segundos por movimiento
FPS = 80
DUR_TRANSICION = 2.6  # segundos de la transición entre cámaras
Y_CAMARAS = 428  # altura de la lista de cámaras en el panel

# ------------------------------------------------------------------ música
# Pistas opcionales: musica/menu.(ogg|mp3|wav) y musica/niveles.(ogg|mp3|wav).
# Si un archivo no existe, el juego funciona igual, en silencio.
CARPETA_MUSICA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "musica")
VOLUMEN_MUSICA = 0.45
CARPETA_SONIDOS = os.path.join(os.path.dirname(CARPETA_MUSICA), "sonidos")


def cargar_sonido(nombre, volumen=0.8):
    ruta = os.path.join(CARPETA_SONIDOS, nombre)
    if not pygame.mixer.get_init() or not os.path.exists(ruta):
        return None
    try:
        sonido = pygame.mixer.Sound(ruta)
        sonido.set_volume(volumen)
        return sonido
    except pygame.error:
        return None


def reproducir_musica(pista, repetir=True):
    """`pista` es un nombre dentro de musica/ o la ruta completa de un archivo."""
    if not pygame.mixer.get_init():
        return
    candidatos = [pista] if os.path.isabs(pista) else [
        os.path.join(CARPETA_MUSICA, f"{pista}.{ext}") for ext in ("ogg", "mp3", "wav")]
    for ruta in candidatos:
        if os.path.exists(ruta):
            try:
                pygame.mixer.music.load(ruta)
                pygame.mixer.music.set_volume(VOLUMEN_MUSICA)
                pygame.mixer.music.play(-1 if repetir else 0, fade_ms=800)
            except pygame.error:
                pass
            return
    pygame.mixer.music.stop()


# ------------------------------------------------------------------ paleta
FONDO = (30, 21, 15)
PIEDRA = (96, 76, 56)
PIEDRA_OSC = (64, 49, 36)
PIEDRA_CLARA = (128, 104, 78)
ARENA_A = (199, 168, 121)
ARENA_B = (188, 156, 110)
BLOQUE = (118, 90, 62)
BLOQUE_TOPE = (152, 121, 86)
CREMA = (243, 228, 196)
CREMA_TENUE = (206, 186, 150)
ORO = (226, 180, 74)
ORO_OSC = (150, 112, 40)
PELIGRO = (190, 64, 44)
TURQUESA = (52, 112, 128)

def mezclar(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


# Ambientación de cada cámara: arenisca del desierto con un toque del color de su
# guardián. (tinte, fuerza en el piso, fuerza en los bloques)
TINTES = {
    1: ((96, 150, 70), 0.20, 0.16),    # escarabajo: toque verde
    2: ((150, 152, 160), 0.30, 0.24),  # estatua: toque gris piedra
    3: ((136, 92, 168), 0.18, 0.16),   # centinela: toque morado
}


def _tema(tinte, f_piso, f_bloque):
    return (mezclar(ARENA_A, tinte, f_piso), mezclar(ARENA_B, tinte, f_piso),
            mezclar(BLOQUE, tinte, f_bloque), mezclar(BLOQUE_TOPE, tinte, f_bloque))


# (piso A, piso B, bloque, tope del bloque)
TEMAS = {n: _tema(*v) for n, v in TINTES.items()}
TEMAS[4] = ((104, 42, 38), (92, 36, 34), (36, 30, 36), (62, 54, 64))  # secreta: carmesí con obsidiana

# Colores del HUD y la ventana: las cámaras normales usan la piedra de siempre;
# la secreta tiñe todo de carmesí. (oscuro, medio, claro, fondo de la ventana)
HUD_NORMAL = ((64, 49, 36), (96, 76, 56), (128, 104, 78), (30, 21, 15))
HUD = {
    4: ((56, 22, 22), (92, 38, 36), (126, 58, 54), (34, 12, 12)),  # carmesí oscuro
}


def tema_celda(nivel, x, y):
    """Paleta de la celda según la cámara."""
    return TEMAS.get(nivel.numero, TEMAS[4])


TECLAS = {
    pygame.K_UP: "arriba", pygame.K_w: "arriba",
    pygame.K_DOWN: "abajo", pygame.K_s: "abajo",
    pygame.K_LEFT: "izquierda", pygame.K_a: "izquierda",
    pygame.K_RIGHT: "derecha", pygame.K_d: "derecha",
}


def fuente(tam, negrita=False):
    for nombre in ("palatinolinotype", "bookantiqua", "georgia", "timesnewroman"):
        ruta = pygame.font.match_font(nombre, bold=negrita)
        if ruta:
            return pygame.font.Font(ruta, tam)
    return pygame.font.Font(None, tam + 6)


def ease_out(t):
    return 1 - (1 - t) ** 3


def celda_a_px(pos):
    """Centro en píxeles de la celda (x, y); acepta coordenadas fraccionarias."""
    x, y = pos
    return (TABLERO_X + (x - 0.5) * CELDA, TABLERO_Y + (TAM - y + 0.5) * CELDA)


# ------------------------------------------------------------------ texturas
def textura_piedra(w, h, base, semilla, grietas=3):
    rnd = random.Random(semilla)
    sup = pygame.Surface((w, h))
    sup.fill(base)
    for _ in range(w * h // 30):
        d = rnd.randint(-12, 12)
        c = tuple(max(0, min(255, v + d)) for v in base)
        sup.set_at((rnd.randrange(w), rnd.randrange(h)), c)
    oscuro = mezclar(base, (0, 0, 0), 0.25)
    for _ in range(grietas):
        x, y = rnd.randrange(w), rnd.randrange(h)
        for _ in range(rnd.randint(3, 6)):
            nx, ny = x + rnd.randint(-14, 14), y + rnd.randint(-14, 14)
            pygame.draw.line(sup, oscuro, (x, y), (nx, ny), 1)
            x, y = nx, ny
    return sup


def construir_tablero(nivel, grietas=1, decorar=None):
    sup = pygame.Surface((TABLERO_LADO, TABLERO_LADO))
    for y in range(1, TAM + 1):
        for x in range(1, TAM + 1):
            piso_a, piso_b, _, _ = tema_celda(nivel, x, y)
            base = piso_a if (x + y) % 2 == 0 else piso_b
            tile = textura_piedra(CELDA, CELDA, base, x * 31 + y * 7 + nivel.numero, grietas=grietas)
            px, py = (x - 1) * CELDA, (TAM - y) * CELDA
            sup.blit(tile, (px, py))
            pygame.draw.line(sup, mezclar(base, (0, 0, 0), 0.12), (px, py), (px + CELDA, py))
            pygame.draw.line(sup, mezclar(base, (0, 0, 0), 0.12), (px, py), (px, py + CELDA))
    # Salida: losa dorada con escalones
    sx, sy = (nivel.salida[0] - 1) * CELDA, (TAM - nivel.salida[1]) * CELDA
    for i in range(4):
        inset = 6 + i * 6
        color = mezclar(ORO, (60, 40, 20), i * 0.22)
        pygame.draw.rect(sup, color, (sx + inset, sy + inset, CELDA - 2 * inset, CELDA - 2 * inset))
    # Bloques de piedra (obstáculos) con volumen
    for (x, y) in sorted(nivel.muros, key=lambda p: -p[1]):
        px, py = (x - 1) * CELDA, (TAM - y) * CELDA
        sombra = pygame.Surface((CELDA, CELDA), pygame.SRCALPHA)
        sombra.fill((0, 0, 0, 70))
        sup.blit(sombra, (px + 5, py + 6))
        _, _, bloque, bloque_tope = tema_celda(nivel, x, y)
        cuerpo = textura_piedra(CELDA - 4, CELDA - 4, bloque, x * 13 + y, grietas=2)
        sup.blit(cuerpo, (px + 2, py + 2))
        tope = textura_piedra(CELDA - 4, CELDA - 16, bloque_tope, x * 17 + y * 3, grietas=1)
        sup.blit(tope, (px + 2, py + 2))
        pygame.draw.rect(sup, mezclar(bloque, (0, 0, 0), 0.35), (px + 2, py + 2, CELDA - 4, CELDA - 4), 1)
    (decorar or decorar_tablero)(sup, nivel)
    return sup


# ------------------------------------------------------------------ decoración
# Adornos sólo visuales sobre el piso (no afectan al juego): cada cámara se
# ambienta según su guardián.

def _madriguera(sup, cx, cy, rnd):
    """Agujero excavado en el piso con tierra removida alrededor."""
    for _ in range(7):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(10, 16)
        pygame.draw.circle(sup, (78, 64, 40), (int(cx + r * math.cos(a)), int(cy + r * math.sin(a))), rnd.randint(2, 4))
    pygame.draw.ellipse(sup, (52, 40, 26), (cx - 11, cy - 7, 22, 14))
    pygame.draw.ellipse(sup, (18, 14, 10), (cx - 8, cy - 5, 16, 10))


def _bola_estiercol(sup, cx, cy, rnd):
    """Bola que rueda el escarabajo, con su rastro."""
    for k in range(4):
        pygame.draw.circle(sup, (70, 58, 36), (cx - 10 - k * 5, cy + 4 + k), 2)
    r = rnd.randint(6, 9)
    pygame.draw.circle(sup, (92, 70, 42), (cx, cy), r)
    pygame.draw.circle(sup, (118, 92, 56), (cx - 2, cy - 2), r // 2)
    pygame.draw.circle(sup, (60, 46, 28), (cx, cy), r, 1)


def _huellas(sup, cx, cy, rnd):
    """Rastro de patitas: pares de rayitas en zigzag."""
    color = (58, 70, 44)
    a = rnd.uniform(0, 2 * math.pi)
    ux, uy = math.cos(a), math.sin(a)
    for k in range(-3, 4):
        bx, by = cx + ux * k * 6, cy + uy * k * 6
        for lado in (-1, 1):
            px, py = bx - uy * 5 * lado, by + ux * 5 * lado
            pygame.draw.line(sup, color, (px, py), (px + ux * 3 - uy * 2 * lado, py + uy * 3 + ux * 2 * lado), 1)


def _caparazon(sup, cx, cy, rnd):
    """Élitro (ala dura) que el escarabajo dejó caer, verde metálico."""
    lado = rnd.choice((-1, 1))
    puntos = [(cx, cy - 9), (cx + 7 * lado, cy - 4), (cx + 6 * lado, cy + 7), (cx, cy + 9)]
    pygame.draw.polygon(sup, (40, 86, 60), puntos)
    pygame.draw.line(sup, (110, 170, 120), (cx + 2 * lado, cy - 6), (cx + 4 * lado, cy + 5), 2)
    pygame.draw.polygon(sup, (20, 40, 28), puntos, 1)


def _raices(sup, cx, cy, rnd):
    """Raíces que asoman entre las losas."""
    color = (84, 66, 44)
    for _ in range(3):
        x, y = cx + rnd.randint(-14, 14), cy - 14
        for _ in range(4):
            nx, ny = x + rnd.randint(-5, 5), y + rnd.randint(5, 9)
            pygame.draw.line(sup, color, (x, y), (nx, ny), 2)
            x, y = nx, ny


def _huevos(sup, cx, cy, rnd):
    for _ in range(rnd.randint(3, 5)):
        x = cx + rnd.randint(-8, 8)
        y = cy + rnd.randint(-6, 6)
        pygame.draw.ellipse(sup, (214, 224, 186), (x - 4, y - 3, 8, 6))
        pygame.draw.ellipse(sup, (150, 166, 120), (x - 4, y - 3, 8, 6), 1)


def _hueso(sup, cx, cy, rnd, color=(232, 224, 204)):
    a = rnd.uniform(0, math.pi)
    dx, dy = 9 * math.cos(a), 9 * math.sin(a)
    pygame.draw.line(sup, color, (cx - dx, cy - dy), (cx + dx, cy + dy), 3)
    for sx in (-1, 1):
        pygame.draw.circle(sup, color, (int(cx + sx * dx), int(cy + sx * dy)), 3)


def _escombros(sup, cx, cy, rnd):
    for _ in range(rnd.randint(4, 7)):
        x = cx + rnd.randint(-14, 14)
        y = cy + rnd.randint(-12, 12)
        t = rnd.randint(2, 5)
        gris = rnd.randint(105, 140)
        pygame.draw.polygon(sup, (gris, gris + 4, gris + 10),
                            [(x - t, y), (x, y - t), (x + t, y + 1), (x + 1, y + t)])


def _grieta(sup, cx, cy, rnd):
    x, y = cx - 18, cy + rnd.randint(-10, 10)
    color = (110, 88, 62)
    for _ in range(5):
        nx, ny = x + rnd.randint(6, 10), y + rnd.randint(-6, 6)
        pygame.draw.line(sup, color, (x, y), (nx, ny), 2)
        if rnd.random() < 0.4:
            pygame.draw.line(sup, color, (nx, ny), (nx + rnd.randint(-4, 4), ny + rnd.randint(4, 8)), 1)
        x, y = nx, ny


def _musgo(sup, cx, cy, rnd):
    capa = pygame.Surface((CELDA, CELDA), pygame.SRCALPHA)
    for _ in range(9):
        x, y = rnd.randint(10, CELDA - 10), rnd.randint(10, CELDA - 10)
        pygame.draw.circle(capa, (86, 120, 62, 120), (x, y), rnd.randint(3, 7))
    sup.blit(capa, (cx - CELDA // 2, cy - CELDA // 2))


def _cabeza_rota(sup, cx, cy):
    piedra = (124, 128, 136)
    pygame.draw.polygon(sup, piedra, [(cx - 9, cy + 6), (cx + 9, cy + 6), (cx + 6, cy - 8), (cx - 6, cy - 8)])
    pygame.draw.polygon(sup, mezclar(piedra, (255, 255, 255), 0.2), [(cx - 6, cy - 8), (cx + 6, cy - 8), (cx, cy - 14)])
    pygame.draw.line(sup, (80, 82, 90), (cx - 4, cy - 6), (cx + 2, cy + 6), 1)
    for dx in (-3, 3):
        pygame.draw.circle(sup, (60, 56, 60), (cx + dx, cy - 2), 1)


def _runa(sup, cx, cy, rnd):
    # halo violeta para que la runa brille sobre el piso morado
    halo = pygame.Surface((44, 44), pygame.SRCALPHA)
    for r, a in ((21, 30), (17, 45), (13, 35)):
        pygame.draw.circle(halo, (190, 140, 255, a), (22, 22), r)
    sup.blit(halo, (cx - 22, cy - 22))
    color = (236, 206, 255)
    pygame.draw.circle(sup, color, (cx, cy), 14, 2)
    pygame.draw.circle(sup, color, (cx, cy), 9, 1)
    for k in range(rnd.choice((3, 5, 6))):
        a = k * 2 * math.pi / 5 + rnd.random()
        pygame.draw.line(sup, color, (cx, cy), (cx + 9 * math.cos(a), cy + 9 * math.sin(a)), 2)


def _velas(sup, cx, cy, rnd):
    for _ in range(rnd.randint(2, 3)):
        x = cx + rnd.randint(-12, 12)
        y = cy + rnd.randint(-4, 10)
        alto = rnd.randint(8, 14)
        pygame.draw.rect(sup, (232, 222, 196), (x - 2, y - alto, 5, alto))
        pygame.draw.circle(sup, (232, 222, 196), (x, y), 4)  # cera derretida
        pygame.draw.circle(sup, (250, 150, 50), (x, y - alto - 3), 3)
        pygame.draw.circle(sup, (255, 230, 140), (x, y - alto - 3), 1)


def _cadena(sup, cx, cy, rnd):
    color = (90, 90, 96)
    x, y = cx - 18, cy + rnd.randint(-8, 8)
    for k in range(6):
        if k % 2 == 0:
            pygame.draw.ellipse(sup, color, (x, y - 3, 9, 6), 2)
        else:
            pygame.draw.ellipse(sup, color, (x + 1, y - 2, 7, 4), 2)
        x += 6
        y += rnd.randint(-1, 1)


def _craneo(sup, cx, cy):
    hueso = (226, 218, 196)
    pygame.draw.circle(sup, hueso, (cx, cy - 2), 7)
    pygame.draw.rect(sup, hueso, (cx - 4, cy + 2, 8, 5))
    for dx in (-3, 3):
        pygame.draw.circle(sup, (40, 30, 26), (cx + dx, cy - 2), 2)
    pygame.draw.line(sup, (90, 80, 70), (cx - 2, cy + 6), (cx + 2, cy + 6), 1)


def decorar_tablero(sup, nivel):
    rnd = random.Random(1000 + nivel.numero)
    reservadas = {nivel.inicio_jugador, nivel.salida, nivel.inicio_agente}
    libres = [(x, y) for x in range(1, TAM + 1) for y in range(1, TAM + 1)
              if (x, y) not in nivel.muros and (x, y) not in reservadas]
    rnd.shuffle(libres)

    def centro(c):
        return (c[0] - 1) * CELDA + CELDA // 2, (TAM - c[1]) * CELDA + CELDA // 2

    if nivel.numero == 1:
        # Nido del escarabajo: madrigueras, bolas de estiércol, huevos, élitros, rastros y raíces
        piezas = ([_madriguera] * 3 + [_bola_estiercol] * 3 + [_huevos] * 3
                  + [_caparazon] * 3 + [_huellas] * 4 + [_raices] * 2 + [_musgo] * 3)
        for c, f in zip(libres, piezas):
            f(sup, *centro(c), rnd)
    elif nivel.numero == 2:
        # Taller de la estatua: escombros, grietas, musgo y estatuas rotas
        for c in libres[:6]:
            _escombros(sup, *centro(c), rnd)
        for c in libres[6:11]:
            _grieta(sup, *centro(c), rnd)
        for c in libres[11:15]:
            _musgo(sup, *centro(c), rnd)
        for c in libres[15:17]:
            _cabeza_rota(sup, *centro(c))
    else:
        # Cripta del centinela: runas, velas, cadenas y cráneos
        for c in libres[:4]:
            _runa(sup, *centro(c), rnd)
        for c in libres[4:8]:
            _velas(sup, *centro(c), rnd)
        for c in libres[8:11]:
            _cadena(sup, *centro(c), rnd)
        for c in libres[11:14]:
            _craneo(sup, *centro(c))


def construir_friso(ancho, semilla, base=PIEDRA_CLARA):
    """Banda superior con glifos inventados tallados en la piedra."""
    alto = 52
    sup = textura_piedra(ancho, alto, base, semilla, grietas=6)
    rnd = random.Random(semilla)
    tinta = mezclar(base, (0, 0, 0), 0.5)
    luz = mezclar(base, (255, 255, 255), 0.25)
    x = 18
    while x < ancho - 30:
        tipo = rnd.randrange(6)
        cy = alto // 2
        for color, d in ((luz, 1), (tinta, 0)):
            if tipo == 0:
                pygame.draw.circle(sup, color, (x + 9 + d, cy + d), 8, 2)
                pygame.draw.circle(sup, color, (x + 9 + d, cy + d), 2)
            elif tipo == 1:
                pygame.draw.polygon(sup, color, [(x + d, cy + 10 + d), (x + 9 + d, cy - 10 + d), (x + 18 + d, cy + 10 + d)], 2)
            elif tipo == 2:
                for k in range(3):
                    pygame.draw.line(sup, color, (x + d + k * 6, cy - 9 + d), (x + d + k * 6, cy + 9 + d), 2)
            elif tipo == 3:
                pygame.draw.arc(sup, color, (x + d, cy - 10 + d, 18, 20), 0, math.pi, 2)
                pygame.draw.line(sup, color, (x + 9 + d, cy + d), (x + 9 + d, cy + 10 + d), 2)
            elif tipo == 4:
                pygame.draw.lines(sup, color, False, [(x + d, cy + d), (x + 6 + d, cy - 8 + d), (x + 12 + d, cy + d), (x + 18 + d, cy - 8 + d)], 2)
            else:
                pygame.draw.ellipse(sup, color, (x + d, cy - 5 + d, 18, 10), 2)
                pygame.draw.circle(sup, color, (x + 9 + d, cy + d), 2)
        x += 34
    pygame.draw.line(sup, tinta, (0, alto - 1), (ancho, alto - 1), 2)
    return sup


# ------------------------------------------------------------------ iluminación
OSCURIDAD = 150  # opacidad de la penumbra (0-255): oscuro, pero todo sigue visible


def gradiente_radial(radio, color, alfa_max, curva=1.6):
    """Círculo con alfa que cae suavemente del centro al borde."""
    sup = pygame.Surface((radio * 2, radio * 2), pygame.SRCALPHA)
    for r in range(radio, 0, -2):
        a = alfa_max * (1 - r / radio) ** curva
        pygame.draw.circle(sup, (*color, int(a)), (radio, radio), r)
    return sup


def brillo_radial(radio, color, intensidad, curva=1.8):
    """Halo para sumar luz (BLEND_RGB_ADD): el degradado va en el color, sobre negro,
    porque la suma de color ignora el canal alfa."""
    sup = pygame.Surface((radio * 2, radio * 2))
    sup.fill((0, 0, 0))
    for r in range(radio, 0, -1):
        k = intensidad * (1 - r / radio) ** curva
        pygame.draw.circle(sup, tuple(int(c * k) for c in color), (radio, radio), r)
    return sup


# ------------------------------------------------------------------ personajes
def dibujar_sombra(sup, cx, cy, w=30):
    s = pygame.Surface((w, w // 3), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (0, 0, 0, 80), s.get_rect())
    sup.blit(s, (cx - w // 2, cy + 14))


def dibujar_explorador(sup, cx, cy, t):
    """Aventurero: sombrero fedora, chaqueta de cuero, morral, látigo y antorcha."""
    dibujar_sombra(sup, cx, cy)
    cx, cy = int(cx), int(cy)
    cuero = (122, 74, 40)
    cuero_osc = (82, 48, 26)
    caqui = (176, 152, 104)
    piel = (214, 168, 124)
    fieltro = (120, 88, 56)
    fieltro_osc = (78, 56, 34)
    # piernas (pantalón caqui) y botas
    for dx in (-5, 2):
        pygame.draw.rect(sup, caqui, (cx + dx, cy + 6, 5, 9))
        pygame.draw.rect(sup, (58, 38, 24), (cx + dx - 1, cy + 14, 7, 4), border_radius=1)
    # chaqueta de cuero
    torso = [(cx - 9, cy + 8), (cx + 9, cy + 8), (cx + 7, cy - 4), (cx - 7, cy - 4)]
    pygame.draw.polygon(sup, cuero, torso)
    pygame.draw.polygon(sup, cuero_osc, torso, 1)
    pygame.draw.line(sup, cuero_osc, (cx, cy - 3), (cx, cy + 8), 1)  # cierre
    pygame.draw.polygon(sup, (226, 212, 176), [(cx - 3, cy - 4), (cx + 3, cy - 4), (cx, cy + 1)])  # camisa
    # cinturón con látigo enrollado
    pygame.draw.line(sup, (48, 32, 20), (cx - 9, cy + 6), (cx + 9, cy + 6), 2)
    pygame.draw.circle(sup, (70, 44, 24), (cx - 8, cy + 8), 4, 2)
    pygame.draw.circle(sup, (70, 44, 24), (cx - 8, cy + 8), 2, 1)
    # correa y morral
    pygame.draw.line(sup, (150, 124, 84), (cx - 6, cy - 4), (cx + 7, cy + 7), 2)
    pygame.draw.rect(sup, (150, 124, 84), (cx + 5, cy + 5, 6, 6), border_radius=1)
    # brazo con la antorcha
    pygame.draw.line(sup, cuero, (cx + 7, cy - 2), (cx + 12, cy + 5), 3)
    # cabeza
    pygame.draw.circle(sup, piel, (cx, cy - 10), 6)
    pygame.draw.arc(sup, (110, 80, 60), (cx - 4, cy - 10, 8, 6), math.pi, 2 * math.pi, 1)  # barba de días
    for dx in (-2, 2):
        pygame.draw.circle(sup, (40, 28, 20), (cx + dx, cy - 11), 1)
    # sombrero fedora: ala ancha + copa con cinta
    pygame.draw.ellipse(sup, fieltro_osc, (cx - 12, cy - 17, 24, 7))
    pygame.draw.ellipse(sup, fieltro, (cx - 11, cy - 17, 22, 6))
    pygame.draw.rect(sup, fieltro, (cx - 6, cy - 23, 12, 7), border_radius=3)
    pygame.draw.line(sup, fieltro_osc, (cx, cy - 23), (cx, cy - 20), 1)  # pliegue de la copa
    pygame.draw.rect(sup, (52, 34, 22), (cx - 6, cy - 18, 12, 2))  # cinta
    # antorcha con llama viva (misma posición: la iluminación se centra en ella)
    pygame.draw.line(sup, (92, 60, 32), (cx + 12, cy + 8), (cx + 16, cy - 10), 3)
    f = math.sin(t * 14) * 1.5
    pygame.draw.circle(sup, (240, 120, 40), (cx + 16, int(cy - 14 + f / 2)), 5)
    pygame.draw.circle(sup, (255, 214, 110), (cx + 16, int(cy - 15 + f / 2)), 3)


def dibujar_escarabajo(sup, cx, cy, t):
    dibujar_sombra(sup, cx, cy, 34)
    cx, cy = int(cx), int(cy)
    pata = math.sin(t * 10) * 2
    for lado in (-1, 1):
        for k in (-6, 2, 10):
            pygame.draw.line(sup, (30, 34, 26), (cx, cy + k), (cx + lado * 17, int(cy + k + lado * pata)), 2)
    pygame.draw.ellipse(sup, (40, 70, 52), (cx - 12, cy - 8, 24, 26))
    pygame.draw.ellipse(sup, (70, 120, 86), (cx - 9, cy - 5, 8, 12))
    pygame.draw.line(sup, (20, 30, 22), (cx, cy - 7), (cx, cy + 17), 2)
    pygame.draw.circle(sup, (30, 44, 34), (cx, cy - 12), 6)
    pygame.draw.circle(sup, ORO, (cx - 2, cy - 13), 1)
    pygame.draw.circle(sup, ORO, (cx + 2, cy - 13), 1)


def dibujar_estatua(sup, cx, cy, t):
    dibujar_sombra(sup, cx, cy, 34)
    cx, cy = int(cx), int(cy)
    piedra = (112, 116, 124)
    pygame.draw.rect(sup, mezclar(piedra, (0, 0, 0), 0.3), (cx - 14, cy + 10, 28, 8))
    pygame.draw.polygon(sup, piedra, [(cx - 10, cy + 10), (cx + 10, cy + 10), (cx + 6, cy - 14), (cx - 6, cy - 14)])
    pygame.draw.polygon(sup, mezclar(piedra, (255, 255, 255), 0.2), [(cx - 6, cy - 14), (cx + 6, cy - 14), (cx, cy - 22)])
    brillo = int(160 + 90 * (0.5 + 0.5 * math.sin(t * 4)))
    for dx in (-3, 3):
        pygame.draw.circle(sup, (brillo, 40, 30), (cx + dx, cy - 6), 2)
    pygame.draw.line(sup, mezclar(piedra, (0, 0, 0), 0.4), (cx - 5, cy + 2), (cx + 5, cy + 2), 1)


def dibujar_centinela(sup, cx, cy, t):
    dibujar_sombra(sup, cx, cy)
    cx, cy = int(cx), int(cy)
    tunica = (58, 40, 66)
    pygame.draw.polygon(sup, tunica, [(cx - 13, cy + 17), (cx + 13, cy + 17), (cx + 6, cy - 8), (cx - 6, cy - 8)])
    pygame.draw.circle(sup, tunica, (cx, cy - 12), 8)
    pygame.draw.circle(sup, (20, 14, 22), (cx, cy - 11), 5)
    pygame.draw.circle(sup, ORO, (cx - 2, cy - 11), 1)
    pygame.draw.circle(sup, ORO, (cx + 2, cy - 11), 1)
    # farol
    oscila = math.sin(t * 3) * 2
    lx, ly = cx - 15, int(cy + 2 + oscila)
    halo = pygame.Surface((30, 30), pygame.SRCALPHA)
    pygame.draw.circle(halo, (255, 200, 90, 60), (15, 15), 14)
    sup.blit(halo, (lx - 15, ly - 15))
    pygame.draw.rect(sup, ORO, (lx - 4, ly - 5, 8, 10), border_radius=2)
    pygame.draw.rect(sup, (255, 236, 160), (lx - 2, ly - 3, 4, 6))


GUARDIANES = {1: dibujar_escarabajo, 2: dibujar_estatua, 3: dibujar_centinela}
NOMBRE_GUARDIAN = {1: "El escarabajo rastreador", 2: "La estatua estratega", 3: "El centinela del farol"}
NOMBRES_CAMARA = {1: "Búsqueda A*", 2: "Minimax alfa-beta", 3: "Agente lógico"}
ROMANOS = {1: "I", 2: "II", 3: "III"}


def accion_corta(texto):
    """'A*: abajo' -> 'abajo'; 'BC |= A_patrullar (izquierda)' -> 'patrulla'."""
    if "A_patrullar" in texto:
        return "patrulla"
    if texto.startswith("BC |= A_"):
        return "captura " + texto[len("BC |= A_"):].split(" ")[0]
    return texto.split(": ", 1)[-1]


# ------------------------------------------------------------------ botones
class Boton:
    def __init__(self, texto, atajo, rect, accion):
        self.texto, self.atajo, self.rect, self.accion = texto, atajo, pygame.Rect(rect), accion
        self.hover = 0.0
        self.presionado = False
        self.caras = {}
        self.poner_colores((PIEDRA_OSC, PIEDRA, PIEDRA_CLARA))

    def poner_colores(self, colores):
        self.osc, self.med, self.clara = colores
        if colores not in self.caras:
            self.caras[colores] = textura_piedra(self.rect.w, self.rect.h, self.med, hash(self.texto) & 0xFFFF, grietas=2)
        self.cara = self.caras[colores]

    def actualizar(self, dt, raton, activo):
        objetivo = 1.0 if activo and self.rect.collidepoint(raton) else 0.0
        self.hover += (objetivo - self.hover) * min(1, dt * 14)

    def dibujar(self, sup, f, fa, activo):
        r = self.rect.move(0, 2 if self.presionado else 0)
        sombra = pygame.Surface(r.size, pygame.SRCALPHA)
        pygame.draw.rect(sombra, (0, 0, 0, 90), sombra.get_rect(), border_radius=6)
        sup.blit(sombra, (r.x + 2, r.y + 4 - (2 if self.presionado else 0)))
        sup.blit(self.cara, r)
        if self.hover > 0.01:
            luz = pygame.Surface(r.size, pygame.SRCALPHA)
            luz.fill((255, 220, 150, int(28 * self.hover)))
            sup.blit(luz, r)
        borde = mezclar(self.osc, ORO, self.hover) if activo else self.osc
        pygame.draw.rect(sup, borde, r, 2, border_radius=6)
        pygame.draw.line(sup, self.clara, (r.x + 4, r.y + 2), (r.right - 4, r.y + 2))
        color = mezclar(CREMA_TENUE, CREMA, self.hover) if activo else mezclar(self.osc, CREMA_TENUE, 0.4)
        # texto "tallado": luz debajo, tinta encima
        txt = f.render(self.texto, True, color)
        luzt = f.render(self.texto, True, mezclar(self.med, (0, 0, 0), 0.5))
        x = r.x + 16
        y = r.centery - txt.get_height() // 2
        sup.blit(luzt, (x + 1, y + 1))
        sup.blit(txt, (x, y))
        a = fa.render(self.atajo, True, mezclar(color, self.med, 0.35))
        sup.blit(a, (r.right - a.get_width() - 14, r.centery - a.get_height() // 2))


# ------------------------------------------------------------------ juego
def activar_dpi_nativo():
    """En Windows con escala de pantalla (125 %, 150 %...) el sistema estira la
    ventana y la imagen se ve borrosa. Declarar el proceso consciente del DPI
    hace que pygame dibuje en píxeles reales, nítidos."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


class Juego:
    def __init__(self):
        activar_dpi_nativo()
        self.ocultar_jugador = False
        pygame.init()
        pygame.display.set_caption("Escape del laberinto")
        # Se dibuja en un lienzo fijo y se escala a la ventana real.
        self.pantalla = pygame.Surface((ANCHO, ALTO))
        escritorio = pygame.display.get_desktop_sizes()[0]
        escala = min(1.0, escritorio[0] * 0.9 / ANCHO, escritorio[1] * 0.82 / ALTO)
        self.tam_ventana = (int(ANCHO * escala), int(ALTO * escala))
        self.completa = False
        self.ventana = pygame.display.set_mode(self.tam_ventana, pygame.RESIZABLE)
        self.reloj = pygame.time.Clock()
        self.f_titulo = fuente(34, True)
        self.f_grande = fuente(46, True)
        self.f_media = fuente(22, True)
        self.f_texto = fuente(18)
        self.f_peque = fuente(14)
        self.f_ayuda_tit = fuente(30, True)
        self.f_ayuda_enc = fuente(22, True)
        self.f_ayuda = fuente(19)
        self.t = 0.0
        self.paneles = {}
        bx, bw = 24, PANEL_W - 48
        self.botones = [
            Boton("Deshacer", "U", (bx, 250, bw, 46), self.deshacer),
            Boton("Reiniciar nivel", "R", (bx, 306, bw, 46), self.reiniciar),
            Boton("Menú principal", "M", (bx, 362, bw, 46), self.volver_menu),
            Boton("Salir", "Esc", (bx, ALTO - 74, bw, 46), self.salir),
        ]
        self.camaras = [1, 2, 3]  # cámaras que se muestran en el panel
        self.rects_camaras = {
            n: pygame.Rect(24, Y_CAMARAS + 24 + i * 58, PANEL_W - 48, 48)
            for i, n in enumerate(range(1, 5))
        }
        self.hover_camara = None
        self.completados = set()
        self.juego_terminado = False  # tras superar las tres cámaras, todas quedan abiertas
        self.en_menu = True
        self.cargar_nivel(1)
        # menú principal
        self.boton_jugar = pygame.Rect(0, 0, 320, 92)
        self.boton_jugar.center = (ANCHO // 2, ALTO // 2 + 70)
        self.cara_jugar = textura_piedra(self.boton_jugar.w, self.boton_jugar.h, PIEDRA, 31, grietas=3)
        self.hover_jugar = 0.0
        self.pista = None
        try:
            pygame.mixer.init()
        except pygame.error:
            pass
        self.sonido_click = cargar_sonido("click.wav")
        self.sonido_paso = cargar_sonido("paso_jugador.wav", 0.5)
        self.sonidos_guardian = {
            1: cargar_sonido("paso_escarabajo.wav", 0.55),
            2: cargar_sonido("paso_estatua.wav", 0.7),
            3: cargar_sonido("paso_centinela.wav", 0.5),
        }
        self.sonido_meta = cargar_sonido("meta.wav", 0.6)
        self.sonido_construccion = cargar_sonido("construccion.wav", 0.8)
        self.sonido_atrapado = cargar_sonido("atrapado.wav", 0.75)
        self.mostrar_ayuda = False
        # iluminación precalculada
        self.oscuridad = pygame.Surface((TABLERO_LADO, TABLERO_LADO), pygame.SRCALPHA)
        self.luz_antorcha = gradiente_radial(125, (0, 0, 0), 255, 1.1)
        self.luz_media = gradiente_radial(110, (0, 0, 0), 230, 1.2)
        self.luz_chica = gradiente_radial(60, (0, 0, 0), 200, 1.2)
        self.calor_antorcha = brillo_radial(110, (255, 150, 60), 0.32)
        self.calor_oro = brillo_radial(70, (255, 200, 90), 0.35)
        self.halo_rojo = brillo_radial(22, (255, 50, 25), 0.9, 2.2)
        self.halo_verde = brillo_radial(12, (120, 255, 140), 0.55, 2.2)
        self.halo_farol = brillo_radial(80, (255, 190, 90), 0.3)
        rnd = random.Random(5)
        self.confeti = [
            (rnd.uniform(0, ANCHO), rnd.uniform(-ALTO, 0), rnd.uniform(60, 160),
             rnd.uniform(-30, 30), rnd.uniform(0, 6.28),
             rnd.choice((ORO, CREMA, TURQUESA, PELIGRO, (150, 200, 110))))
            for _ in range(110)
        ]
        self.preparar_menu()
        self.poner_musica("menu")

    def preparar_menu(self):
        """Piezas fijas del menú: pilares tallados, dunas, viñeta y brasas."""
        rnd = random.Random(77)
        # pilares de piedra con una columna de glifos tallada
        self.menu_pilar = textura_piedra(84, ALTO, PIEDRA, 77, grietas=24)
        glifos = pygame.transform.rotate(construir_friso(ALTO - 120, 21), 90)
        self.menu_pilar.blit(glifos, glifos.get_rect(center=(42, ALTO // 2)))
        for y in (0, ALTO - 34):  # capitel y basa
            pygame.draw.rect(self.menu_pilar, PIEDRA_CLARA, (0, y, 84, 34))
            pygame.draw.rect(self.menu_pilar, PIEDRA_OSC, (0, y, 84, 34), 2)
        pygame.draw.line(self.menu_pilar, PIEDRA_OSC, (0, 0), (0, ALTO), 3)
        pygame.draw.line(self.menu_pilar, PIEDRA_OSC, (83, 0), (83, ALTO), 3)
        # dunas de arena al pie, con huesos, un cráneo y una vasija rota
        self.menu_dunas = pygame.Surface((ANCHO, 140), pygame.SRCALPHA)
        for capa, (color, alto, fase) in enumerate(((ARENA_B, 36, 0.0), (ARENA_A, 20, 1.7))):
            puntos = [(0, 140)]
            for x in range(0, ANCHO + 20, 20):
                puntos.append((x, 140 - alto - 18 * math.sin(x / 130 + fase) - 8 * math.sin(x / 47 + fase)))
            puntos.append((ANCHO, 140))
            pygame.draw.polygon(self.menu_dunas, mezclar(color, FONDO, 0.62 - capa * 0.12), puntos)
        for x in (190, 300, 720, 820):
            _hueso(self.menu_dunas, x, 126 + rnd.randint(-3, 3), rnd, (176, 164, 140))
        _craneo(self.menu_dunas, 640, 126)
        pygame.draw.polygon(self.menu_dunas, (120, 72, 44), [(560, 136), (552, 118), (562, 104), (584, 106), (590, 122), (580, 138)])
        pygame.draw.line(self.menu_dunas, (70, 40, 24), (564, 112), (576, 132), 2)
        # viñeta: oscurece los bordes como un pergamino viejo
        self.menu_vineta = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        self.menu_vineta.fill((8, 5, 3, 215))
        pasos = 40
        for k in range(pasos):
            u = k / pasos
            w, h = int(ANCHO * 1.35 * (1 - u)), int(ALTO * 1.25 * (1 - u))
            a = int(215 * (1 - u) ** 2.2)
            pygame.draw.ellipse(self.menu_vineta, (8, 5, 3, a), (ANCHO // 2 - w // 2, ALTO // 2 - 20 - h // 2, w, h))
        self.menu_luz = brillo_radial(230, (255, 140, 50), 0.38)
        self.menu_antorchas = (92, ANCHO - 92)
        self.menu_brasas = [
            (rnd.choice(self.menu_antorchas), rnd.uniform(0, 1), rnd.uniform(0.6, 1.3),
             rnd.uniform(-14, 14), rnd.uniform(1, 2.6))
            for _ in range(36)
        ]
        self.menu_polvo = [(rnd.uniform(0, ANCHO), rnd.uniform(0, ALTO), rnd.uniform(4, 12), rnd.uniform(0, 6.28))
                           for _ in range(60)]

    def dibujar_antorcha_menu(self, s, x, y):
        """Antorcha de pared con llama viva (capas que titilan)."""
        pygame.draw.rect(s, (60, 56, 54), (x - 16, y + 46, 32, 8), border_radius=2)
        pygame.draw.line(s, (60, 56, 54), (x, y + 54), (x, y + 70), 4)
        pygame.draw.polygon(s, (96, 60, 34), [(x - 7, y + 8), (x + 7, y + 8), (x + 4, y + 62), (x - 4, y + 62)])
        pygame.draw.rect(s, (70, 64, 60), (x - 10, y + 4, 20, 10), border_radius=3)
        t = self.t
        for color, esc, alto in (((200, 60, 20), 1.0, 46), ((250, 140, 40), 0.72, 36), ((255, 228, 140), 0.42, 22)):
            vaiven = math.sin(t * 9 + esc * 5) * 3 * esc
            h = alto * (1 + 0.12 * math.sin(t * 13 + esc * 7) + 0.06 * math.sin(t * 23))
            w = 15 * esc * (1 + 0.1 * math.sin(t * 17 + esc))
            pygame.draw.polygon(s, color, [
                (x - w, y + 6), (x - w * 0.8, y - h * 0.35), (x + vaiven, y - h),
                (x + w * 0.8, y - h * 0.35), (x + w, y + 6)])
            pygame.draw.circle(s, color, (x, int(y + 2)), int(w))

    def dibujar_menu(self, s):
        # fondo: dunas, pilares y la luz cálida de las antorchas
        for x in self.menu_antorchas:
            s.blit(self.menu_pilar, (x - 42, 0))
        s.blit(self.menu_dunas, (0, ALTO - 140))
        for i, x in enumerate(self.menu_antorchas):
            parpadeo = 1 + 0.08 * math.sin(self.t * 11 + i * 2) + 0.05 * math.sin(self.t * 23 + i)
            lado = int(460 * parpadeo)
            luz = pygame.transform.smoothscale(self.menu_luz, (lado, lado))
            s.blit(luz, luz.get_rect(center=(x, 300)), special_flags=pygame.BLEND_RGB_ADD)
        # polvo que flota en el aire
        for px, py, vel, fase in self.menu_polvo:
            y = (py - self.t * vel) % ALTO
            x = px + math.sin(self.t * 0.5 + fase) * 10
            a = 0.5 + 0.5 * math.sin(self.t + fase)
            pygame.draw.circle(s, mezclar(FONDO, CREMA_TENUE, 0.25 + 0.3 * a), (int(x), int(y)), 1)
        self.dibujar_contenido_menu(s)
        s.blit(self.menu_vineta, (0, 0))
        # antorchas y brasas por encima de la viñeta para que brillen
        for x in self.menu_antorchas:
            self.dibujar_antorcha_menu(s, x, 300)
        for x0, fase, vel, deriva, tam in self.menu_brasas:
            u = (self.t * vel * 0.45 + fase) % 1
            x = x0 + deriva * u + math.sin(self.t * 3 + fase * 9) * 4
            y = 290 - u * 230
            pygame.draw.circle(s, mezclar((255, 200, 90), (120, 30, 10), u), (int(x), int(y)), max(1, int(tam * (1 - u))))

    def poner_musica(self, pista):
        if pista != self.pista:
            self.pista = pista
            reproducir_musica(pista)

    def volver_menu(self):
        self.en_menu = True
        self.mostrar_ayuda = False
        self.completados.clear()
        self.cargar_nivel(1)
        self.poner_musica("menu")

    def jugar(self):
        if self.sonido_click:
            self.sonido_click.play()
        self.en_menu = False
        self.completados.clear()
        self.cargar_nivel(1)
        self.mostrar_ayuda = True

    # ---------------------------------------------------------- estado
    # ---- ganchos: un módulo externo (p. ej. un nivel extra) puede redefinirlos
    def crear_nivel(self, n):
        return Nivel(n)

    def crear_tablero(self, nivel):
        return construir_tablero(nivel)

    def musica_nivel(self, n):
        return "niveles"

    def guardianes_iniciales(self):
        """Lista de (tipo, posición): tipo 1 A*, 2 alfa-beta, 3 lógico."""
        return [(self.nivel.numero, self.nivel.inicio_agente)]

    def memoria_inicial(self, tipo):
        return {}

    def ruta_patrulla(self):
        return PATRULLA_NIVEL_3

    def mover(self, i, tipo, otros):
        return mover_agente(self.nivel, self.agentes[i], self.jugador, self.memorias[i])

    def es_final(self, n):
        return n == 3

    def al_terminar(self, n):
        """Se llama al superar la última cámara."""

    def opacidad_oscuridad(self):
        return OSCURIDAD

    def textos_final(self, brillo):
        return [
            (self.f_ayuda_tit, "¡JUEGO COMPLETADO!", ORO, 66),
            (self.f_grande, "¡Felicidades!", CREMA, 134),
            (self.f_ayuda, "Escapaste de las tres cámaras del laberinto", CREMA_TENUE, 196),
            (self.f_texto, "Enter: volver al menú", brillo, 254),
        ]

    def texto_ayuda_menu(self):
        return "Enter o clic para comenzar  ·  F11 pantalla completa  ·  Esc salir"

    def tecla_extra(self, e):
        """Teclas adicionales durante el juego; devuelve True si la atendió."""
        return False

    # ---------------------------------------------------------- niveles
    def foto_tablero(self):
        """Imagen del tablero actual (con guardianes e iluminación) sin el explorador."""
        temp = pygame.Surface((ANCHO, ALTO))
        temp.blit(self.fondo, (0, 0))
        self.ocultar_jugador = True
        self.dibujar_tablero(temp)
        self.ocultar_jugador = False
        return temp.subsurface((TABLERO_X, TABLERO_Y, TABLERO_LADO, TABLERO_LADO)).copy()

    def iniciar_transicion(self, n):
        """Carga la cámara n: el explorador sale por la derecha y la vista sube en
        diagonal siguiendo el camino mientras la nueva cámara se va formando."""
        camina = self.estado == "victoria" and self.jugador == self.nivel.salida
        viejo = self.foto_tablero()
        self.cargar_nivel(n)
        self.empezar_transicion(viejo, camina)

    def transicion_entrada(self):
        """Entrada a la primera cámara: sin cámara anterior, el explorador llega por el
        pasillo desde la oscuridad mientras la cámara se construye."""
        self.empezar_transicion(None, True)

    def empezar_transicion(self, viejo, camina):
        nuevo = self.foto_tablero()
        self.transicion = {"viejo": viejo, "nuevo": nuevo, "t": 0.0, "camina": camina, "pasos": 0}
        if self.sonido_construccion:
            self.sonido_construccion.play()

    def dibujar_transicion(self, s):
        tr = self.transicion
        if tr is None:
            return
        Lado, C = TABLERO_LADO, CELDA
        k = min(1.0, tr["t"] / DUR_TRANSICION)
        area = pygame.Rect(TABLERO_X, TABLERO_Y, Lado, Lado)

        def tramo(a, b):  # avance suavizado de k dentro del intervalo [a, b]
            u = max(0.0, min(1.0, (k - a) / (b - a)))
            return u * u * (3 - 2 * u)

        # Mundo: cámara vieja en (0, 0); la nueva queda arriba a la derecha, en (L, -L),
        # de modo que la salida (10, 10) y la entrada (1, 1) quedan unidas por un pasillo.
        c = tramo(0.12, 0.88)
        camx, camy = Lado * c, -Lado * c

        def a_pantalla(wx, wy):
            return (area.x + wx - camx, area.y + wy - camy)

        s.set_clip(area)
        s.fill((14, 10, 7), area)
        # cámara vieja: se oscurece al quedar atrás
        x, y = a_pantalla(0, 0)
        pasillo = [(Lado, 0), (Lado, -C)]
        if tr["viejo"] is not None:
            s.blit(tr["viejo"], (x, y))
            sombra = pygame.Surface((Lado, Lado), pygame.SRCALPHA)
            sombra.fill((10, 7, 5, int(200 * tramo(0.3, 0.9))))
            s.blit(sombra, (x, y))
        else:
            # entrada al juego: el pasillo viene desde la oscuridad
            pasillo = [(Lado - C * i, 0) for i in range(4, 0, -1)] + pasillo
        # pasillo de piedra que une ambas cámaras
        for wx, wy in pasillo:
            px, py = a_pantalla(wx, wy)
            pygame.draw.rect(s, PIEDRA_OSC, (px, py, C, C))
            pygame.draw.rect(s, mezclar(PIEDRA_OSC, ORO, 0.25), (px + 3, py + 3, C - 6, C - 6), 2, border_radius=3)
        # cámara nueva: las losetas se forman en ola desde la entrada (1, 1)
        ox, oy = a_pantalla(Lado, -Lado)
        for col in range(TAM):
            for fila in range(TAM):
                orden = col + (TAM - 1 - fila)  # 0 en (1, 1), 18 en (10, 10)
                inicio = 0.25 + 0.55 * orden / (2 * TAM - 2)
                p = max(0.0, min(1.0, (k - inicio) / 0.18))
                if p <= 0:
                    continue
                lado = max(1, int(C * (0.4 + 0.6 * p)))
                pieza = pygame.transform.smoothscale(
                    tr["nuevo"].subsurface((col * C, fila * C, C, C)), (lado, lado))
                if p < 1:
                    pieza.set_alpha(int(255 * p))
                s.blit(pieza, (ox + col * C + (C - lado) / 2, oy + fila * C + (C - lado) / 2))
        # el explorador avanza: a la derecha hasta el pasillo y luego sube a la entrada
        if tr["camina"]:
            u1, u2 = tramo(0.0, 0.35), tramo(0.5, 0.85)
            wx = Lado - C / 2 + C * u1
            wy = C / 2 - C * u2
            if tr["pasos"] == 0 or (tr["pasos"] == 1 and k >= 0.5):
                tr["pasos"] += 1
                if self.sonido_paso:
                    self.sonido_paso.play()
            px, py = a_pantalla(wx, wy)
            dibujar_explorador(s, px, py, self.t)
        s.set_clip(None)
        # nombre de la nueva cámara
        alfa = int(255 * max(0.0, min(1.0, (k - 0.35) * 4, (1 - k) * 5)))
        if alfa > 0:
            for fnt, texto, color, dy in (
                (self.f_grande, f"Cámara {ROMANOS.get(self.nivel.numero, self.nivel.numero)}", ORO, -22),
                (self.f_media, self.nivel.nombre, CREMA, 30),
            ):
                txt = fnt.render(texto, True, color)
                sombra_txt = fnt.render(texto, True, (10, 7, 5))
                txt.set_alpha(alfa)
                sombra_txt.set_alpha(alfa)
                r = txt.get_rect(center=(area.centerx, area.centery + dy))
                s.blit(sombra_txt, r.move(3, 3))
                s.blit(txt, r)

    def aplicar_hud(self, n):
        """Tiñe el panel lateral y sus botones con los colores de la cámara."""
        colores = HUD.get(n, HUD_NORMAL)
        self.hud = colores[:3]
        self.color_ventana = mezclar(colores[3], (0, 0, 0), 0.5)
        if colores not in self.paneles:
            self.paneles[colores] = (
                textura_piedra(PANEL_W, ALTO, colores[0], 2, grietas=14),
                textura_piedra(ANCHO, ALTO, colores[3], 1, grietas=40),
                construir_friso(TABLERO_LADO + 24, 9, colores[2]),
            )
        self.panel, self.fondo, self.friso = self.paneles[colores]
        for b in self.botones:
            b.poner_colores(self.hud)

    def cargar_nivel(self, n):
        self.nivel = self.crear_nivel(n)
        self.aplicar_hud(n)
        self.superficie_tablero = self.crear_tablero(self.nivel)
        self.reiniciar()
        if not self.en_menu:
            self.poner_musica(self.musica_nivel(n))

    def reiniciar(self):
        self.jugador = self.nivel.inicio_jugador
        # Cada guardián: su tipo, posición y memoria (en las cámaras del proyecto hay uno).
        guardianes = self.guardianes_iniciales()
        self.tipos = [t for t, _ in guardianes]
        self.agentes = [p for _, p in guardianes]
        self.memorias = [self.memoria_inicial(t) for t in self.tipos]
        self.turno = 0
        self.historial = []
        self.estado = "jugador"  # jugador | anim_jugador | anim_agente | victoria | derrota | final
        self.anim_j = None
        self.anim_a = None
        self.mensaje = "Tu turno. Llega a la salida dorada."
        self.fin_t = 0.0
        self.transicion = None

    def deshacer(self):
        if self.estado == "jugador" and self.historial:
            self.jugador, agentes, self.memorias, self.turno = self.historial.pop()
            self.agentes = list(agentes)
            self.estado = "jugador"
            self.mensaje = "Jugada deshecha."

    def salir(self):
        pygame.quit()
        sys.exit()

    def mover_jugador(self, direccion):
        if self.estado != "jugador" or self.mostrar_ayuda or self.transicion:
            return
        dx, dy = MOVIMIENTOS[direccion]
        destino = (self.jugador[0] + dx, self.jugador[1] + dy)
        if not self.nivel.libre(destino):
            self.mensaje = "La piedra no cede por ahí."
            return
        self.historial.append((self.jugador, tuple(self.agentes), copy.deepcopy(self.memorias), self.turno))
        if self.sonido_paso:
            self.sonido_paso.play()
        self.anim_j = (self.jugador, destino, 0.0)
        self.jugador = destino
        self.estado = "anim_jugador"

    def turno_agente(self):
        """Cada guardián ejecuta su algoritmo, uno tras otro (los demás le estorban)."""
        pares = []
        for i, tipo in enumerate(self.tipos):
            actual = self.agentes[i]
            otros = {p for j, p in enumerate(self.agentes) if j != i}
            nuevo = self.mover(i, tipo, otros)
            if nuevo != actual and nuevo not in self.nivel.vecinos(actual):
                raise ValueError(f"Movimiento inválido del agente: {actual} -> {nuevo}")
            sonido = self.sonidos_guardian.get(tipo)
            if sonido and nuevo != actual:
                sonido.play()
            pares.append((actual, nuevo))
            self.agentes[i] = nuevo
        self.anim_a = (pares, 0.0)
        self.estado = "anim_agente"

    def resolver(self):
        if self.jugador in self.agentes:
            self.estado, self.fin_t = "derrota", 0.0
            self.historial.clear()  # atrapado: no se puede deshacer, sólo reiniciar
            if self.sonido_atrapado:
                self.sonido_atrapado.play()
            self.mensaje = "Te atraparon."
            return True
        if self.jugador == self.nivel.salida:
            self.completados.add(self.nivel.numero)
            self.estado = "final" if self.es_final(self.nivel.numero) else "victoria"
            if self.estado == "final":
                self.juego_terminado = True
                self.al_terminar(self.nivel.numero)
                self.pista = "celebracion"
                reproducir_musica("celebracion", repetir=False)
            elif self.sonido_meta:
                self.sonido_meta.play()
            self.fin_t = 0.0
            self.mensaje = "¡Escapaste!"
            return True
        return False

    # ---------------------------------------------------------- bucle
    def actualizar(self, dt):
        self.t += dt
        self.fin_t += dt
        raton = self.a_lienzo(pygame.mouse.get_pos())
        if self.en_menu:
            objetivo = 1.0 if self.boton_jugar.collidepoint(raton) else 0.0
            self.hover_jugar += (objetivo - self.hover_jugar) * min(1, dt * 12)
            return
        for b in self.botones:
            b.actualizar(dt, raton, self.boton_activo(b))
        if self.transicion:
            self.transicion["t"] += dt
            if self.transicion["t"] >= DUR_TRANSICION:
                self.transicion = None
        self.hover_camara = next(
            (n for n in self.camaras if self.rects_camaras[n].collidepoint(raton)),
            None,
        )
        if self.estado == "final" and self.fin_t > 16:
            self.volver_menu()
            return
        if self.estado == "anim_jugador":
            a, b, p = self.anim_j
            p += dt / DUR_PASO
            self.anim_j = (a, b, p)
            if p >= 1:
                self.anim_j = None
                if not self.resolver():
                    self.turno_agente()
        elif self.estado == "anim_agente":
            pares, p = self.anim_a
            p += dt / DUR_PASO
            self.anim_a = (pares, p)
            if p >= 1:
                self.anim_a = None
                self.turno += 1
                if not self.resolver():
                    self.estado = "jugador"
                    self.mensaje = "Tu turno."

    def boton_activo(self, b):
        if b.accion == self.deshacer:
            return bool(self.historial) and self.estado == "jugador"
        return True

    def eventos(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.salir()
            elif self.en_menu:
                self.eventos_menu(e)
            elif self.mostrar_ayuda:
                self.eventos_ayuda(e)
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_F11 or (e.key == pygame.K_RETURN and e.mod & pygame.KMOD_ALT):
                    self.alternar_completa()
                elif e.key == pygame.K_ESCAPE:
                    if self.completa:
                        self.alternar_completa()
                    else:
                        self.salir()
                elif e.key == pygame.K_u:
                    self.deshacer()
                elif e.key == pygame.K_r:
                    self.reiniciar()
                elif e.key == pygame.K_m:
                    self.volver_menu()
                elif e.key in (pygame.K_1, pygame.K_KP1):
                    self.elegir_camara(1)
                elif e.key in (pygame.K_2, pygame.K_KP2):
                    self.elegir_camara(2)
                elif e.key in (pygame.K_3, pygame.K_KP3):
                    self.elegir_camara(3)
                elif e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                    self.continuar()
                elif self.tecla_extra(e):
                    pass
                elif e.key in TECLAS:
                    self.mover_jugador(TECLAS[e.key])
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                pos_l = self.a_lienzo(e.pos)
                for b in self.botones:
                    if b.rect.collidepoint(pos_l) and self.boton_activo(b):
                        b.presionado = True
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                pos_l = self.a_lienzo(e.pos)
                clic_boton = False
                for b in self.botones:
                    if b.presionado and b.rect.collidepoint(pos_l):
                        b.accion()
                        clic_boton = True
                    b.presionado = False
                if not clic_boton:
                    for n in self.camaras:
                        if self.rects_camaras[n].collidepoint(pos_l) and n != self.nivel.numero:
                            self.elegir_camara(n)
                            break

    def desbloqueada(self, n):
        # Las cámaras se superan en orden: la n sólo se abre tras superar la n-1.
        # Quien ya terminó el juego (en esta sesión) puede entrar a cualquiera.
        return n == 1 or self.juego_terminado or (n - 1) in self.completados

    def elegir_camara(self, n):
        if self.desbloqueada(n):
            if n != self.nivel.numero and not self.en_menu:
                self.iniciar_transicion(n)
            else:
                self.cargar_nivel(n)

    def eventos_menu(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_F11 or (e.key == pygame.K_RETURN and e.mod & pygame.KMOD_ALT):
                self.alternar_completa()
            elif e.key == pygame.K_ESCAPE:
                if self.completa:
                    self.alternar_completa()
                else:
                    self.salir()
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                self.jugar()
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            if self.boton_jugar.collidepoint(self.a_lienzo(e.pos)):
                self.jugar()

    def eventos_ayuda(self, e):
        if e.type != pygame.KEYDOWN:
            return
        if e.key == pygame.K_F11 or (e.key == pygame.K_RETURN and e.mod & pygame.KMOD_ALT):
            self.alternar_completa()
        elif e.key == pygame.K_ESCAPE and self.completa:
            self.alternar_completa()
        elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.mostrar_ayuda = False
            if self.sonido_click:
                self.sonido_click.play()
            if self.nivel.numero == 1 and self.turno == 0 and not self.historial:
                self.transicion_entrada()

    def continuar(self):
        if self.estado == "victoria":
            self.iniciar_transicion(self.nivel.numero + 1)
        elif self.estado == "derrota":
            self.reiniciar()
        elif self.estado == "final":
            self.volver_menu()

    # ---------------------------------------------------------- dibujo
    def pos_visual(self, anim, actual):
        if anim is None:
            return actual
        (ax, ay), (bx, by), p = anim
        k = ease_out(min(1.0, p))
        return (ax + (bx - ax) * k, ay + (by - ay) * k)

    def dibujar_panel(self, s):
        s.blit(self.panel, (0, 0))
        PIEDRA_OSC, PIEDRA, PIEDRA_CLARA = self.hud
        pygame.draw.line(s, (20, 14, 10), (PANEL_W, 0), (PANEL_W, ALTO), 4)
        pygame.draw.line(s, PIEDRA, (PANEL_W - 3, 0), (PANEL_W - 3, ALTO), 1)
        for i, linea in enumerate(("Escape del", "laberinto")):
            sombra = self.f_titulo.render(linea, True, (20, 14, 10))
            txt = self.f_titulo.render(linea, True, ORO)
            s.blit(sombra, (26, 30 + i * 38))
            s.blit(txt, (24, 28 + i * 38))
        # contador de turnos
        etiqueta = self.f_peque.render("TURNOS", True, CREMA_TENUE)
        s.blit(etiqueta, (26, 128))
        n = self.f_grande.render(str(self.turno), True, CREMA)
        s.blit(n, (24, 146))
        pygame.draw.line(s, PIEDRA, (24, 222), (PANEL_W - 24, 222), 1)
        for b in self.botones:
            b.dibujar(s, self.f_texto, self.f_peque, self.boton_activo(b))
        # mapa de niveles: tablillas clicables (teclas 1-3, y 4 si la secreta está abierta)
        y0 = Y_CAMARAS
        etiqueta = f"CÁMARAS (1-{len(self.camaras)})"
        s.blit(self.f_peque.render(etiqueta, True, CREMA_TENUE), (26, y0))
        for i, n in enumerate(self.camaras):
            r = self.rects_camaras[n]
            actual = n == self.nivel.numero
            hecho = n in self.completados
            bloqueada = not self.desbloqueada(n)
            hover = self.hover_camara == n and not actual and not bloqueada
            base = PIEDRA_CLARA if actual else (mezclar(PIEDRA, PIEDRA_CLARA, 0.45) if hover else PIEDRA)
            pygame.draw.rect(s, base, r, border_radius=4)
            borde = ORO if actual else (mezclar(PIEDRA_OSC, ORO, 0.55) if hover else PIEDRA_OSC)
            pygame.draw.rect(s, borde, r, 2, border_radius=4)
            romano = ROMANOS[n]
            color = ORO if hecho else (CREMA if actual or hover else CREMA_TENUE)
            if bloqueada:
                color = mezclar(CREMA_TENUE, PIEDRA, 0.6)
            s.blit(self.f_media.render(romano, True, color), (r.x + 12, r.y + 10))
            s.blit(self.f_peque.render(NOMBRES_CAMARA[n], True, color), (r.x + 50, r.y + 16))
            if bloqueada:
                # candado: cuerpo + arco
                cx, cy = r.right - 14, r.centery + 3
                pygame.draw.arc(s, color, (cx - 6, cy - 14, 12, 14), 0, math.pi, 2)
                pygame.draw.rect(s, color, (cx - 8, cy - 7, 16, 12), border_radius=2)
            if hecho:
                pygame.draw.lines(s, ORO, False, [(r.right - 21, r.centery), (r.right - 16, r.centery + 5), (r.right - 7, r.centery - 5)], 3)

    def dibujar_tablero(self, s):
        marco = pygame.Rect(TABLERO_X - 14, TABLERO_Y - 66, TABLERO_LADO + 28, TABLERO_LADO + 80)
        sombra = pygame.Surface(marco.size, pygame.SRCALPHA)
        pygame.draw.rect(sombra, (0, 0, 0, 110), sombra.get_rect(), border_radius=6)
        s.blit(sombra, (marco.x + 6, marco.y + 10))
        pygame.draw.rect(s, self.hud[0], marco, border_radius=6)
        s.blit(self.friso, (TABLERO_X - 12, TABLERO_Y - 62))
        # antorchas del friso
        for fx in (TABLERO_X + 60, TABLERO_X + TABLERO_LADO - 60):
            f = math.sin(self.t * 11 + fx) * 1.5
            halo = pygame.Surface((60, 60), pygame.SRCALPHA)
            pygame.draw.circle(halo, (255, 190, 90, 50), (30, 30), 28)
            s.blit(halo, (fx - 30, TABLERO_Y - 66))
            pygame.draw.circle(s, (240, 120, 40), (fx, int(TABLERO_Y - 38 + f)), 6)
            pygame.draw.circle(s, (255, 220, 120), (fx, int(TABLERO_Y - 39 + f)), 3)
        s.blit(self.superficie_tablero, (TABLERO_X, TABLERO_Y))
        # escalera de salida fuera del muro, junto a (10, 10)
        ex, ey = celda_a_px(self.nivel.salida)
        for k in range(5):
            pygame.draw.rect(s, mezclar(ORO_OSC, PIEDRA_CLARA, k / 5), (ex + CELDA // 2 + k * 5, ey - 22 + k * 3, 6, 44 - k * 6))
        # centinela: ruta de patrullaje y zona de detección
        if 3 in self.tipos:
            pulso = 0.5 + 0.5 * math.sin(self.t * 4)
            ruta = [celda_a_px(p) for p in self.ruta_patrulla()]
            # línea punteada que une la ronda
            for (x1, y1), (x2, y2) in zip(ruta, ruta[1:] + ruta[:1]):
                for k in range(1, 6):
                    u = k / 6
                    pygame.draw.circle(s, (200, 150, 255), (int(x1 + (x2 - x1) * u), int(y1 + (y2 - y1) * u)), 2)
            for cx, cy in ruta:
                halo = pygame.Surface((40, 40), pygame.SRCALPHA)
                pygame.draw.circle(halo, (190, 130, 255, int(50 + 50 * pulso)), (20, 20), 16)
                s.blit(halo, (cx - 20, cy - 20))
                pygame.draw.circle(s, (240, 215, 255), (int(cx), int(cy)), 7)
                pygame.draw.circle(s, (150, 80, 210), (int(cx), int(cy)), 7, 2)
            ax, ay = self.pos_guardian(self.tipos.index(3))
            capa = pygame.Surface((CELDA, CELDA), pygame.SRCALPHA)
            capa.fill((255, 200, 90, 46))
            for dx, dy in MOVIMIENTOS.values():
                c = (round(ax) + dx, round(ay) + dy)
                if self.nivel.libre(c):
                    cx, cy = celda_a_px(c)
                    s.blit(capa, (cx - CELDA / 2, cy - CELDA / 2))
        # personajes (el de más abajo se dibuja encima)
        jx, jy = celda_a_px(self.pos_visual(self.anim_j, self.jugador))
        dibujos = [] if self.ocultar_jugador else [(jy, lambda: dibujar_explorador(s, jx, jy, self.t))]
        guardianes_px = []
        for i, tipo in enumerate(self.tipos):
            gx, gy = celda_a_px(self.pos_guardian(i))
            guardianes_px.append((tipo, gx, gy))
            dibujos.append((gy, lambda f=GUARDIANES[tipo], x=gx, y=gy: f(s, x, y, self.t)))
        for _, d in sorted(dibujos, key=lambda x: x[0]):
            d()
        self.dibujar_iluminacion(s, (jx, jy), guardianes_px)
        # barra de estado bajo el tablero
        y = TABLERO_Y + TABLERO_LADO + 22
        titulo = self.f_media.render(f"Cámara {self.nivel.numero}: {self.nivel.nombre}", True, CREMA)
        s.blit(titulo, (TABLERO_X - 12, y))
        guardian = self.f_texto.render(NOMBRE_GUARDIAN[self.nivel.numero], True, CREMA_TENUE)
        s.blit(guardian, (TABLERO_X - 12, y + 30))
        msg = self.f_texto.render(self.mensaje, True, PELIGRO if self.estado == "derrota" else ORO)
        s.blit(msg, (TABLERO_X + TABLERO_LADO + 12 - msg.get_width(), y + 4))
        acciones = [m.get("ultima_accion", "en espera") for m in self.memorias]
        if len(acciones) == 1:
            accion_texto = "Agente: " + acciones[0]
        else:
            # Varios guardianes: forma corta "I: abajo · II: izquierda · III: patrulla"
            accion_texto = "  ·  ".join(
                f"{ROMANOS.get(t, t)}: {accion_corta(a)}" for t, a in zip(self.tipos, acciones))
        detectado = any(m.get("deteccion_logica") for m in self.memorias)
        color_accion = PELIGRO if detectado else CREMA_TENUE
        accion_sup = self.f_peque.render(accion_texto, True, color_accion)
        derecha = TABLERO_X + TABLERO_LADO + 12
        x_accion = derecha - accion_sup.get_width()
        y_accion = y + 32
        if x_accion < TABLERO_X - 12 + guardian.get_width() + 16:
            # No cabe junto al nombre del guardián: va en una línea propia debajo.
            y_accion = y + 54
        s.blit(accion_sup, (x_accion, y_accion))

    def pos_guardian(self, i):
        if self.anim_a is None:
            return self.agentes[i]
        pares, p = self.anim_a
        return self.pos_visual((pares[i][0], pares[i][1], p), self.agentes[i])

    def dibujar_iluminacion(self, s, jugador, guardianes):
        """Penumbra sobre el tablero; la antorcha del jugador abre un círculo de luz."""
        ox, oy = TABLERO_X, TABLERO_Y
        osc = self.oscuridad
        osc.fill((6, 4, 3, self.opacidad_oscuridad()))
        # parpadeo de la llama
        k = 1 + 0.05 * math.sin(self.t * 9) + 0.03 * math.sin(self.t * 23)
        lado = int(250 * k)
        luz = pygame.transform.smoothscale(self.luz_antorcha, (lado, lado))
        jx, jy = jugador[0] - ox + 14, jugador[1] - oy - 12  # centrada en la llama
        osc.blit(luz, luz.get_rect(center=(jx, jy)), special_flags=pygame.BLEND_RGBA_SUB)
        # la salida dorada brilla un poco
        sx, sy = celda_a_px(self.nivel.salida)
        osc.blit(self.luz_chica, self.luz_chica.get_rect(center=(sx - ox, sy - oy)),
                 special_flags=pygame.BLEND_RGBA_SUB)
        # el farol del centinela también ilumina
        for tipo, gx, gy in guardianes:
            if tipo == 3:
                osc.blit(self.luz_media, self.luz_media.get_rect(center=(gx - ox + 12, gy - oy - 12)),
                         special_flags=pygame.BLEND_RGBA_SUB)
        s.blit(osc, (ox, oy))
        # calidez de la luz (suma de color)
        s.blit(self.calor_antorcha, self.calor_antorcha.get_rect(center=(jx + ox, jy + oy)),
               special_flags=pygame.BLEND_RGB_ADD)
        s.blit(self.calor_oro, self.calor_oro.get_rect(center=(sx, sy)),
               special_flags=pygame.BLEND_RGB_ADD)
        # brillos propios de cada guardián, visibles en la oscuridad
        for tipo, gx, gy in guardianes:
            self.brillo_guardian(s, tipo, gx, gy)

    def brillo_guardian(self, s, tipo, gx, gy):
        pulso = 0.5 + 0.5 * math.sin(self.t * 4)
        if tipo == 1:
            for dx in (-2, 2):
                s.blit(self.halo_verde, self.halo_verde.get_rect(center=(gx + dx, gy - 13)),
                       special_flags=pygame.BLEND_RGB_ADD)
                pygame.draw.circle(s, (255, 230, 120), (int(gx + dx), int(gy - 13)), 1)
        elif tipo == 2:
            halo = self.halo_rojo.copy()
            v = int(140 + 115 * pulso)
            halo.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
            for dx in (-3, 3):
                s.blit(halo, halo.get_rect(center=(gx + dx, gy - 6)),
                       special_flags=pygame.BLEND_RGB_ADD)
                pygame.draw.circle(s, (255, int(80 + 100 * pulso), 60), (int(gx + dx), int(gy - 6)), 2)
        else:
            s.blit(self.halo_farol, self.halo_farol.get_rect(center=(gx + 12, gy - 12)),
                   special_flags=pygame.BLEND_RGB_ADD)

    def dibujar_final(self, s):
        k = ease_out(min(1.0, self.fin_t / 0.6))
        velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        velo.fill((10, 7, 5, int(200 * k)))
        s.blit(velo, (0, 0))
        for x0, y0, vel, deriva, fase, color in self.confeti:
            y = (y0 + vel * self.fin_t) % (ALTO + 40) - 20
            x = x0 + deriva * math.sin(self.fin_t * 1.5 + fase)
            ancho = 3 + 3 * abs(math.sin(self.fin_t * 4 + fase))
            pygame.draw.rect(s, color, (int(x), int(y), int(ancho), 9))
        cx = ANCHO // 2
        caja = pygame.Rect(0, 0, 620, 300)
        caja.center = (cx, ALTO // 2 + int((1 - k) * 30))
        cara = textura_piedra(caja.w, caja.h, PIEDRA, 91, grietas=5)
        cara.set_alpha(int(240 * k))
        s.blit(cara, caja)
        pygame.draw.rect(s, ORO, caja, 3, border_radius=6)
        brillo = mezclar(CREMA_TENUE, ORO, 0.5 + 0.5 * math.sin(self.t * 3))
        textos = self.textos_final(brillo)
        for f, texto, color, dy in textos:
            img = f.render(texto, True, color)
            img.set_alpha(int(255 * k))
            s.blit(img, img.get_rect(center=(cx, caja.y + dy)))

    def dibujar_cierre(self, s):
        if self.estado == "final":
            self.dibujar_final(s)
            return
        if self.estado not in ("victoria", "derrota"):
            return
        k = ease_out(min(1.0, self.fin_t / 0.35))
        velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        velo.fill((12, 8, 6, int(170 * k)))
        s.blit(velo, (0, 0))
        subtitulo_victoria = "Enter: siguiente cámara"
        textos = {
            "victoria": ("Escapaste de la cámara", subtitulo_victoria),
            "derrota": ("El guardián te atrapó", "Enter: reiniciar la cámara desde el principio"),
            "final": ("Saliste del laberinto", "Superaste las tres cámaras · Enter: jugar de nuevo"),
        }
        t1, t2 = textos[self.estado]
        color = PELIGRO if self.estado == "derrota" else ORO
        tablilla = pygame.Rect(0, 0, 560, 170)
        tablilla.center = (TABLERO_X + TABLERO_LADO // 2, ALTO // 2 + int((1 - k) * 24))
        cara = textura_piedra(tablilla.w, tablilla.h, PIEDRA, 77, grietas=5)
        cara.set_alpha(int(255 * k))
        s.blit(cara, tablilla)
        pygame.draw.rect(s, color, tablilla, 3, border_radius=4)
        a = self.f_grande.render(t1, True, color)
        b = self.f_texto.render(t2, True, CREMA)
        a.set_alpha(int(255 * k))
        b.set_alpha(int(255 * k))
        s.blit(a, a.get_rect(center=(tablilla.centerx, tablilla.y + 64)))
        s.blit(b, b.get_rect(center=(tablilla.centerx, tablilla.y + 122)))

    def dibujar_contenido_menu(self, s):
        cx = ANCHO // 2
        # friso decorativo y título
        s.blit(self.friso, self.friso.get_rect(center=(cx, 150)))
        f_menu = self.f_menu if hasattr(self, "f_menu") else None
        if f_menu is None:
            self.f_menu = f_menu = fuente(72, True)
        flotar = math.sin(self.t * 1.6) * 4
        for i, linea in enumerate(("Escape del", "laberinto")):
            y = 250 + i * 80 + flotar
            sombra = f_menu.render(linea, True, (14, 9, 6))
            txt = f_menu.render(linea, True, ORO)
            s.blit(sombra, sombra.get_rect(center=(cx + 3, y + 4)))
            s.blit(txt, txt.get_rect(center=(cx, y)))
        sub = self.f_texto.render("Tres cámaras. Tres guardianes. Una salida.", True, CREMA_TENUE)
        s.blit(sub, sub.get_rect(center=(cx, 380)))
        # botón Jugar
        r = self.boton_jugar.move(0, -int(3 * self.hover_jugar))
        sombra = pygame.Surface(r.size, pygame.SRCALPHA)
        pygame.draw.rect(sombra, (0, 0, 0, 110), sombra.get_rect(), border_radius=8)
        s.blit(sombra, (r.x + 3, r.y + 6 + int(3 * self.hover_jugar)))
        s.blit(self.cara_jugar, r)
        if self.hover_jugar > 0.01:
            luz = pygame.Surface(r.size, pygame.SRCALPHA)
            luz.fill((255, 220, 150, int(34 * self.hover_jugar)))
            s.blit(luz, r)
        pygame.draw.rect(s, mezclar(ORO_OSC, ORO, self.hover_jugar), r, 3, border_radius=8)
        txt = self.f_grande.render("Jugar", True, mezclar(CREMA_TENUE, CREMA, self.hover_jugar))
        s.blit(self.f_grande.render("Jugar", True, (20, 14, 10)), txt.get_rect(center=(r.centerx + 2, r.centery + 2)))
        s.blit(txt, txt.get_rect(center=r.center))
        ayuda_txt = self.texto_ayuda_menu()
        ayuda = self.f_peque.render(ayuda_txt, True, CREMA_TENUE)
        s.blit(ayuda, ayuda.get_rect(center=(cx, ALTO - 48)))

    def dibujar_ayuda(self, s):
        velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        velo.fill((10, 7, 5, 130))
        s.blit(velo, (0, 0))
        secciones = [
            ("Objetivo", [
                "Lleva al explorador desde la esquina inferior izquierda",
                "hasta la salida dorada, arriba a la derecha.",
                "Si un guardián entra a tu casilla, te atrapa.",
            ]),
            ("Turnos", [
                "Tú mueves primero una casilla; después se mueve el guardián.",
                "Los bloques de piedra no se pueden atravesar.",
            ]),
            ("Controles", [
                "Flechas o WASD: moverte en las cuatro direcciones",
                "U: deshacer jugada   ·   R: reiniciar cámara",
                "M: volver al menú   ·   F11: pantalla completa   ·   Esc: salir",
            ]),
            ("Cámaras", [
                "I: escarabajo (A*)  ·  II: estatua (alfa-beta)  ·  III: centinela",
                "Supera las tres en orden para salir del laberinto.",
            ]),
        ]
        alto_linea, alto_enc, sep = 26, 30, 14
        alto = 30 + 40 + 22 + 68
        alto += sum(alto_enc + alto_linea * len(l) + sep for _, l in secciones)
        zona = pygame.Rect(PANEL_W, 0, ANCHO - PANEL_W, ALTO)
        caja = pygame.Rect(0, 0, 660, alto)
        caja.center = zona.center
        panel = pygame.Surface(caja.size, pygame.SRCALPHA)
        pygame.draw.rect(panel, (34, 24, 17, 222), panel.get_rect(), border_radius=12)
        s.blit(panel, caja)
        pygame.draw.rect(s, ORO, caja, 2, border_radius=12)
        x, y = caja.x + 40, caja.y + 30
        titulo = self.f_ayuda_tit.render("Cómo escapar del laberinto", True, ORO)
        s.blit(titulo, titulo.get_rect(midtop=(caja.centerx, y)))
        y += 40 + 22
        for encabezado, lineas in secciones:
            s.blit(self.f_ayuda_enc.render(encabezado, True, ORO), (x, y))
            y += alto_enc
            for linea in lineas:
                s.blit(self.f_ayuda.render(linea, True, CREMA), (x + 16, y))
                y += alto_linea
            y += sep
        brillo = 0.5 + 0.5 * math.sin(self.t * 3)
        pie = self.f_ayuda_enc.render("Pulsa Enter para comenzar", True, mezclar(CREMA_TENUE, ORO, brillo))
        s.blit(pie, pie.get_rect(midbottom=(caja.centerx, caja.bottom - 24)))

    def dibujar(self):
        s = self.pantalla
        s.blit(self.fondo, (0, 0))
        if self.en_menu:
            self.dibujar_menu(s)
            self.presentar()
            return
        self.dibujar_tablero(s)
        self.dibujar_transicion(s)
        self.dibujar_panel(s)
        self.dibujar_cierre(s)
        if self.mostrar_ayuda:
            self.dibujar_ayuda(s)
        self.presentar()

    # ---------------------------------------------------------- ventana
    def area_destino(self):
        """Rectángulo donde cabe el lienzo dentro de la ventana, sin deformarlo."""
        vw, vh = self.ventana.get_size()
        k = min(vw / ANCHO, vh / ALTO)
        w, h = int(ANCHO * k), int(ALTO * k)
        return pygame.Rect((vw - w) // 2, (vh - h) // 2, w, h)

    def a_lienzo(self, pos):
        r = self.area_destino()
        return ((pos[0] - r.x) * ANCHO / max(1, r.w), (pos[1] - r.y) * ALTO / max(1, r.h))

    def presentar(self):
        r = self.area_destino()
        self.ventana.fill(self.color_ventana)
        if r.size == (ANCHO, ALTO):
            self.ventana.blit(self.pantalla, r)
        else:
            self.ventana.blit(pygame.transform.smoothscale(self.pantalla, r.size), r)
        pygame.display.flip()

    def alternar_completa(self):
        self.completa = not self.completa
        if self.completa:
            self.ventana = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.ventana = pygame.display.set_mode(self.tam_ventana, pygame.RESIZABLE)

    def ejecutar(self, max_frames=None):
        frames = 0
        while max_frames is None or frames < max_frames:
            dt = self.reloj.tick(FPS) / 1000
            self.eventos()
            self.actualizar(dt)
            self.dibujar()
            frames += 1


if __name__ == "__main__":
    Juego().ejecutar()
