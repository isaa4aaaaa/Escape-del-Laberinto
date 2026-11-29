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

import json

try:
    from juego.agentes import mover_guardian
    from juego.niveles import MOVIMIENTOS, TAM, Nivel
except ImportError:
    from agentes import mover_guardian
    from niveles import MOVIMIENTOS, TAM, Nivel

# ------------------------------------------------------------------ medidas
ANCHO, ALTO = 1000, 772
PANEL_W = 240
CELDA = 56
TABLERO_X, TABLERO_Y = 318, 118
TABLERO_LADO = CELDA * TAM
DUR_PASO = 0.16  # segundos por movimiento

# ------------------------------------------------------------------ música
# Pistas opcionales: musica/menu.(ogg|mp3|wav) y musica/niveles.(ogg|mp3|wav).
# Si un archivo no existe, el juego funciona igual, en silencio.
CARPETA_MUSICA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "musica")
VOLUMEN_MUSICA = 0.45
CARPETA_SONIDOS = os.path.join(os.path.dirname(CARPETA_MUSICA), "sonidos")
ARCHIVO_PROGRESO = os.path.join(os.path.dirname(CARPETA_MUSICA), "progreso.json")


def leer_progreso():
    try:
        with open(ARCHIVO_PROGRESO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def guardar_progreso(datos):
    try:
        with open(ARCHIVO_PROGRESO, "w", encoding="utf-8") as f:
            json.dump(datos, f)
    except OSError:
        pass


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
    if not pygame.mixer.get_init():
        return
    for ext in ("ogg", "mp3", "wav"):
        ruta = os.path.join(CARPETA_MUSICA, f"{pista}.{ext}")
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


def mezclar(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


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


def construir_tablero(nivel):
    sup = pygame.Surface((TABLERO_LADO, TABLERO_LADO))
    for y in range(1, TAM + 1):
        for x in range(1, TAM + 1):
            base = ARENA_A if (x + y) % 2 == 0 else ARENA_B
            tile = textura_piedra(CELDA, CELDA, base, x * 31 + y * 7 + nivel.numero,
                                  grietas=3 if nivel.numero == 4 else 1)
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
        cuerpo = textura_piedra(CELDA - 4, CELDA - 4, BLOQUE, x * 13 + y, grietas=2)
        sup.blit(cuerpo, (px + 2, py + 2))
        tope = textura_piedra(CELDA - 4, CELDA - 16, BLOQUE_TOPE, x * 17 + y * 3, grietas=1)
        sup.blit(tope, (px + 2, py + 2))
        pygame.draw.rect(sup, mezclar(BLOQUE, (0, 0, 0), 0.35), (px + 2, py + 2, CELDA - 4, CELDA - 4), 1)
    decorar_tablero(sup, nivel)
    return sup


# ------------------------------------------------------------------ decoración
# Adornos sólo visuales sobre el piso (no afectan al juego): cada cámara se
# ambienta según su guardián.

def _telarana(sup, cx, cy, radio, dir_x, dir_y):
    """Telaraña anclada en una esquina (cx, cy) que se abre hacia (dir_x, dir_y)."""
    hilo = (240, 236, 226, 200)
    capa = pygame.Surface((CELDA * 2, CELDA * 2), pygame.SRCALPHA)
    ox, oy = CELDA, CELDA
    angulo0 = math.atan2(dir_y, dir_x) - math.pi / 4
    rayos = [angulo0 + k * (math.pi / 2) / 4 for k in range(5)]
    for a in rayos:
        pygame.draw.line(capa, hilo, (ox, oy), (ox + radio * math.cos(a), oy + radio * math.sin(a)), 1)
    for frac in (0.35, 0.6, 0.85):
        puntos = [(ox + radio * frac * math.cos(a), oy + radio * frac * math.sin(a)) for a in rayos]
        pygame.draw.lines(capa, hilo, False, puntos, 1)
    sup.blit(capa, (cx - ox, cy - oy))


def _huevos(sup, cx, cy, rnd):
    for _ in range(rnd.randint(3, 5)):
        x = cx + rnd.randint(-8, 8)
        y = cy + rnd.randint(-6, 6)
        pygame.draw.ellipse(sup, (226, 220, 196), (x - 4, y - 3, 8, 6))
        pygame.draw.ellipse(sup, (180, 172, 146), (x - 4, y - 3, 8, 6), 1)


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
    color = (126, 92, 150)
    pygame.draw.circle(sup, color, (cx, cy), 14, 1)
    pygame.draw.circle(sup, color, (cx, cy), 9, 1)
    for k in range(rnd.choice((3, 5, 6))):
        a = k * 2 * math.pi / 5 + rnd.random()
        pygame.draw.line(sup, color, (cx, cy), (cx + 9 * math.cos(a), cy + 9 * math.sin(a)), 1)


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
    reservadas = {nivel.inicio_jugador, nivel.salida} | {p for _, p in nivel.guardianes}
    reservadas |= set(nivel.patrulla or [])
    libres = [(x, y) for x in range(1, TAM + 1) for y in range(1, TAM + 1)
              if (x, y) not in nivel.muros and (x, y) not in reservadas]
    rnd.shuffle(libres)

    def centro(c):
        return (c[0] - 1) * CELDA + CELDA // 2, (TAM - c[1]) * CELDA + CELDA // 2

    if nivel.numero == 1:
        # Nido del escarabajo: telarañas en rincones junto a muros o bordes, huevos y huesos
        rincones = []
        for (x, y) in libres:
            for dx, dy in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
                lado_x = (x + dx, y) in nivel.muros or not 1 <= x + dx <= TAM
                lado_y = (x, y + dy) in nivel.muros or not 1 <= y + dy <= TAM
                if lado_x or lado_y:
                    rincones.append((x, y, dx, dy))
        rnd.shuffle(rincones)
        for x, y, dx, dy in rincones[:12]:
            px = (x - 1) * CELDA + (0 if dx < 0 else CELDA)
            py = (TAM - y) * CELDA + (0 if dy > 0 else CELDA)
            _telarana(sup, px, py, rnd.randint(32, 44), -dx, dy)
        for c in libres[:4]:
            _huevos(sup, *centro(c), rnd)
        for c in libres[4:8]:
            _hueso(sup, *centro(c), rnd)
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
    elif nivel.numero == 3:
        # Cripta del centinela: runas, velas, cadenas y cráneos
        for c in libres[:4]:
            _runa(sup, *centro(c), rnd)
        for c in libres[4:8]:
            _velas(sup, *centro(c), rnd)
        for c in libres[8:11]:
            _cadena(sup, *centro(c), rnd)
        for c in libres[11:14]:
            _craneo(sup, *centro(c))
    else:
        # Cámara secreta: mezcla caótica de las tres guaridas + manchas rojizas
        capa = pygame.Surface((CELDA, CELDA), pygame.SRCALPHA)
        for c in libres[:10]:
            capa.fill((0, 0, 0, 0))
            for _ in range(5):
                pygame.draw.circle(capa, (110, 30, 24, 70),
                                   (rnd.randint(8, CELDA - 8), rnd.randint(8, CELDA - 8)), rnd.randint(4, 10))
            x0, y0 = centro(c)
            sup.blit(capa, (x0 - CELDA // 2, y0 - CELDA // 2))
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


def construir_friso(ancho, semilla):
    """Banda superior con glifos inventados tallados en la piedra."""
    alto = 52
    sup = textura_piedra(ancho, alto, PIEDRA_CLARA, semilla, grietas=6)
    rnd = random.Random(semilla)
    tinta = mezclar(PIEDRA_CLARA, (0, 0, 0), 0.5)
    luz = mezclar(PIEDRA_CLARA, (255, 255, 255), 0.25)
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
NOMBRE_GUARDIAN = {1: "El escarabajo rastreador", 2: "La estatua estratega", 3: "El centinela del farol",
                   4: "Los tres guardianes juntos"}


# ------------------------------------------------------------------ botones
class Boton:
    def __init__(self, texto, atajo, rect, accion):
        self.texto, self.atajo, self.rect, self.accion = texto, atajo, pygame.Rect(rect), accion
        self.hover = 0.0
        self.presionado = False
        self.cara = textura_piedra(self.rect.w, self.rect.h, PIEDRA, hash(texto) & 0xFFFF, grietas=2)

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
        borde = mezclar(PIEDRA_OSC, ORO, self.hover) if activo else PIEDRA_OSC
        pygame.draw.rect(sup, borde, r, 2, border_radius=6)
        pygame.draw.line(sup, PIEDRA_CLARA, (r.x + 4, r.y + 2), (r.right - 4, r.y + 2))
        color = mezclar(CREMA_TENUE, CREMA, self.hover) if activo else mezclar(PIEDRA_OSC, CREMA_TENUE, 0.4)
        # texto "tallado": luz debajo, tinta encima
        txt = f.render(self.texto, True, color)
        luzt = f.render(self.texto, True, mezclar(PIEDRA, (0, 0, 0), 0.5))
        x = r.x + 16
        y = r.centery - txt.get_height() // 2
        sup.blit(luzt, (x + 1, y + 1))
        sup.blit(txt, (x, y))
        a = fa.render(self.atajo, True, mezclar(color, PIEDRA, 0.35))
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
        self.fondo = textura_piedra(ANCHO, ALTO, FONDO, 1, grietas=40)
        self.panel = textura_piedra(PANEL_W, ALTO, PIEDRA_OSC, 2, grietas=14)
        self.friso = construir_friso(TABLERO_LADO + 24, 9)
        bx, bw = 24, PANEL_W - 48
        self.botones = [
            Boton("Deshacer", "U", (bx, 250, bw, 46), self.deshacer),
            Boton("Reiniciar nivel", "R", (bx, 306, bw, 46), self.reiniciar),
            Boton("Salir", "Esc", (bx, ALTO - 74, bw, 46), self.salir),
        ]
        self.rects_camaras = {
            n: pygame.Rect(24, 392 + 24 + i * 58, PANEL_W - 48, 48)
            for i, n in enumerate((1, 2, 3, 4))
        }
        self.hover_camara = None
        self.completados = set()
        self.secreto = bool(leer_progreso().get("secreto"))
        self.en_menu = True
        self.cargar_nivel(1)
        # menú principal
        self.boton_jugar = pygame.Rect(0, 0, 320, 92)
        self.boton_jugar.center = (ANCHO // 2, ALTO // 2 + 70)
        self.cara_jugar = textura_piedra(self.boton_jugar.w, self.boton_jugar.h, PIEDRA, 31, grietas=3)
        self.hover_jugar = 0.0
        self.boton_secreto = pygame.Rect(0, 0, 320, 58)
        self.boton_secreto.midtop = (ANCHO // 2, self.boton_jugar.bottom + 22)
        self.cara_secreto = textura_piedra(self.boton_secreto.w, self.boton_secreto.h, (70, 40, 36), 33, grietas=4)
        self.hover_secreto = 0.0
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
        self.poner_musica("menu")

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

    def jugar_secreto(self):
        if not self.secreto:
            return
        if self.sonido_click:
            self.sonido_click.play()
        self.en_menu = False
        self.cargar_nivel(4)

    # ---------------------------------------------------------- estado
    def cargar_nivel(self, n):
        self.nivel = Nivel(n)
        self.superficie_tablero = construir_tablero(self.nivel)
        self.reiniciar()
        if not self.en_menu:
            self.poner_musica("secreto" if n == 4 else "niveles")

    def reiniciar(self):
        self.jugador = self.nivel.inicio_jugador
        # Cada guardián: su tipo (1 A*, 2 alfa-beta, 3 lógico), posición y memoria.
        self.tipos = [t for t, _ in self.nivel.guardianes]
        self.agentes = [p for _, p in self.nivel.guardianes]
        self.memorias = [{} for _ in self.agentes]
        self.turno = 0
        self.historial = []
        self.estado = "jugador"  # jugador | anim_jugador | anim_agente | victoria | derrota | final
        self.anim_j = None
        self.anim_a = None
        self.mensaje = "Tu turno. Llega a la salida dorada."
        self.fin_t = 0.0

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
        if self.estado != "jugador" or self.mostrar_ayuda:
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
            nuevo = mover_guardian(tipo, self.nivel, actual, self.jugador, self.memorias[i], otros)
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
            self.estado = "final" if self.nivel.numero >= 3 else "victoria"
            if self.nivel.numero == 3 and not self.secreto:
                self.secreto = True
                self.secreto_nuevo = True
                guardar_progreso({"secreto": True})
            else:
                self.secreto_nuevo = False
            if self.estado == "final":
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
            objetivo = 1.0 if self.secreto and self.boton_secreto.collidepoint(raton) else 0.0
            self.hover_secreto += (objetivo - self.hover_secreto) * min(1, dt * 12)
            return
        for b in self.botones:
            b.actualizar(dt, raton, self.boton_activo(b))
        self.hover_camara = next(
            (n for n, r in self.rects_camaras.items() if r.collidepoint(raton)),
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
                elif e.key in (pygame.K_1, pygame.K_KP1):
                    self.elegir_camara(1)
                elif e.key in (pygame.K_2, pygame.K_KP2):
                    self.elegir_camara(2)
                elif e.key in (pygame.K_3, pygame.K_KP3):
                    self.elegir_camara(3)
                elif e.key in (pygame.K_4, pygame.K_KP4):
                    self.elegir_camara(4)
                elif e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                    self.continuar()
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
                    for n, r in self.rects_camaras.items():
                        if r.collidepoint(pos_l) and n != self.nivel.numero:
                            self.elegir_camara(n)
                            break

    def desbloqueada(self, n):
        # Las cámaras se superan en orden: la n sólo se abre tras superar la n-1.
        # La cámara secreta (4) queda abierta para siempre al terminar el juego.
        if n == 4:
            return self.secreto
        return n == 1 or (n - 1) in self.completados

    def elegir_camara(self, n):
        if self.desbloqueada(n):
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
            elif e.key == pygame.K_s:
                self.jugar_secreto()
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            pos = self.a_lienzo(e.pos)
            if self.boton_jugar.collidepoint(pos):
                self.jugar()
            elif self.secreto and self.boton_secreto.collidepoint(pos):
                self.jugar_secreto()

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

    def continuar(self):
        if self.estado == "victoria":
            self.cargar_nivel(self.nivel.numero + 1)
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
        y0 = 392
        etiqueta = "CÁMARAS (1-4)" if self.secreto else "CÁMARAS (1-3)"
        s.blit(self.f_peque.render(etiqueta, True, CREMA_TENUE), (26, y0))
        nombres = {1: "Búsqueda A*", 2: "Minimax alfa-beta", 3: "Agente lógico", 4: "Cámara secreta"}
        for i, n in enumerate((1, 2, 3, 4) if self.secreto else (1, 2, 3)):
            r = self.rects_camaras[n]
            actual = n == self.nivel.numero
            hecho = n in self.completados
            bloqueada = not self.desbloqueada(n)
            hover = self.hover_camara == n and not actual and not bloqueada
            base = PIEDRA_CLARA if actual else (mezclar(PIEDRA, PIEDRA_CLARA, 0.45) if hover else PIEDRA)
            pygame.draw.rect(s, base, r, border_radius=4)
            borde = ORO if actual else (mezclar(PIEDRA_OSC, ORO, 0.55) if hover else PIEDRA_OSC)
            pygame.draw.rect(s, borde, r, 2, border_radius=4)
            romano = ("I", "II", "III", "IV")[i]
            color = ORO if hecho else (CREMA if actual or hover else CREMA_TENUE)
            if bloqueada:
                color = mezclar(CREMA_TENUE, PIEDRA, 0.6)
            s.blit(self.f_media.render(romano, True, color), (r.x + 12, r.y + 10))
            s.blit(self.f_peque.render(nombres[n], True, color), (r.x + 50, r.y + 16))
            if bloqueada:
                # candado: cuerpo + arco
                cx, cy = r.right - 14, r.centery + 3
                pygame.draw.arc(s, color, (cx - 6, cy - 14, 12, 14), 0, math.pi, 2)
                pygame.draw.rect(s, color, (cx - 8, cy - 7, 16, 12), border_radius=2)
            if hecho:
                pygame.draw.lines(s, ORO, False, [(r.right - 30, r.centery), (r.right - 24, r.centery + 6), (r.right - 14, r.centery - 6)], 3)

    def dibujar_tablero(self, s):
        marco = pygame.Rect(TABLERO_X - 14, TABLERO_Y - 66, TABLERO_LADO + 28, TABLERO_LADO + 80)
        sombra = pygame.Surface(marco.size, pygame.SRCALPHA)
        pygame.draw.rect(sombra, (0, 0, 0, 110), sombra.get_rect(), border_radius=6)
        s.blit(sombra, (marco.x + 6, marco.y + 10))
        pygame.draw.rect(s, PIEDRA_OSC, marco, border_radius=6)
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
            for p in self.nivel.patrulla:
                cx, cy = celda_a_px(p)
                pygame.draw.circle(s, (120, 80, 130), (int(cx), int(cy)), 4)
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
        dibujos = [(jy, lambda: dibujar_explorador(s, jx, jy, self.t))]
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
        accion_texto = ("Agente: " + acciones[0]) if len(acciones) == 1 else "  ·  ".join(acciones)
        detectado = any(m.get("deteccion_logica") for m in self.memorias)
        color_accion = PELIGRO if detectado else CREMA_TENUE
        accion_sup = self.f_peque.render(accion_texto, True, color_accion)
        s.blit(accion_sup, (TABLERO_X + TABLERO_LADO + 12 - accion_sup.get_width(), y + 32))

    def pos_guardian(self, i):
        if self.anim_a is None:
            return self.agentes[i]
        pares, p = self.anim_a
        return self.pos_visual((pares[i][0], pares[i][1], p), self.agentes[i])

    def dibujar_iluminacion(self, s, jugador, guardianes):
        """Penumbra sobre el tablero; la antorcha del jugador abre un círculo de luz."""
        ox, oy = TABLERO_X, TABLERO_Y
        osc = self.oscuridad
        osc.fill((6, 4, 3, OSCURIDAD + (25 if self.nivel.numero == 4 else 0)))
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
        if self.nivel.numero == 4:
            textos = [
                (self.f_ayuda_tit, "¡CÁMARA SECRETA SUPERADA!", ORO, 66),
                (self.f_grande, "¡Leyenda!", CREMA, 134),
                (self.f_ayuda, "Escapaste de los tres guardianes a la vez", CREMA_TENUE, 196),
                (self.f_texto, "Enter: volver al menú", brillo, 254),
            ]
        else:
            textos = [
                (self.f_ayuda_tit, "¡JUEGO COMPLETADO!", ORO, 56),
                (self.f_grande, "¡Felicidades!", CREMA, 118),
                (self.f_ayuda, "Escapaste de las tres cámaras del laberinto", CREMA_TENUE, 174),
                (self.f_texto, "Enter: volver al menú", brillo, 262),
            ]
            if getattr(self, "secreto_nuevo", False):
                textos.append((self.f_ayuda_enc, "Se desbloqueó una cámara secreta en el menú",
                               mezclar(PELIGRO, ORO, 0.5 + 0.5 * math.sin(self.t * 5)), 218))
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

    def dibujar_menu(self, s):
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
        if self.secreto:
            r = self.boton_secreto.move(0, -int(2 * self.hover_secreto))
            s.blit(self.cara_secreto, r)
            if self.hover_secreto > 0.01:
                luz = pygame.Surface(r.size, pygame.SRCALPHA)
                luz.fill((255, 90, 60, int(40 * self.hover_secreto)))
                s.blit(luz, r)
            latido = 0.5 + 0.5 * math.sin(self.t * 2.4)
            pygame.draw.rect(s, mezclar((120, 40, 30), PELIGRO, max(latido, self.hover_secreto)), r, 2, border_radius=8)
            txt = self.f_media.render("Cámara secreta", True, mezclar((220, 170, 150), CREMA, self.hover_secreto))
            s.blit(txt, txt.get_rect(center=r.center))
        ayuda_txt = "Enter o clic para comenzar  ·  F11 pantalla completa  ·  Esc salir"
        if self.secreto:
            ayuda_txt = "Enter: jugar  ·  S: cámara secreta  ·  F11 pantalla completa  ·  Esc salir"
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
                "F11: pantalla completa   ·   Esc: salir",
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
        self.ventana.fill((14, 10, 7))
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
            dt = self.reloj.tick(60) / 1000
            self.eventos()
            self.actualizar(dt)
            self.dibujar()
            frames += 1


if __name__ == "__main__":
    Juego().ejecutar()
