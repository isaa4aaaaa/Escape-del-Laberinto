"""Juego con la cámara secreta (extra). Extiende juego.interfaz.Juego mediante
sus ganchos, sin modificar el código del proyecto."""

import json
import math
import os

import pygame

import juego.interfaz as base
from juego.interfaz import (
    ANCHO,
    CREMA,
    CREMA_TENUE,
    ORO,
    OSCURIDAD,
    PELIGRO,
    Juego,
    construir_tablero,
    mezclar,
    textura_piedra,
)

from .agentes import mover_guardian
from .decoracion import decorar_secreto
from .nivel import INDICE_PATRULLA_INICIAL, NOMBRE, NUMERO, NivelSecreto

CARPETA = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_PROGRESO = os.path.join(CARPETA, "progreso.json")
MUSICA = os.path.join(CARPETA, "musica_secreto.wav")

base.NOMBRE_GUARDIAN[NUMERO] = "Los tres guardianes juntos"
base.NOMBRES_CAMARA[NUMERO] = NOMBRE
base.ROMANOS[NUMERO] = "IV"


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


class JuegoConSecreto(Juego):
    def __init__(self):
        self.secreto = bool(leer_progreso().get("secreto"))
        self.secreto_nuevo = False
        super().__init__()
        self.boton_secreto = pygame.Rect(0, 0, 320, 58)
        self.boton_secreto.midtop = (ANCHO // 2, self.boton_jugar.bottom + 22)
        self.cara_secreto = textura_piedra(self.boton_secreto.w, self.boton_secreto.h, (70, 40, 36), 33, grietas=4)
        self.hover_secreto = 0.0
        self.actualizar_camaras()

    def actualizar_camaras(self):
        self.camaras = [1, 2, 3, NUMERO] if self.secreto else [1, 2, 3]

    def jugar_secreto(self):
        if not self.secreto:
            return
        if self.sonido_click:
            self.sonido_click.play()
        self.en_menu = False
        self.cargar_nivel(NUMERO)

    # ---------------------------------------------------------- ganchos
    def es_secreta(self):
        return self.nivel.numero == NUMERO

    def crear_nivel(self, n):
        return NivelSecreto() if n == NUMERO else super().crear_nivel(n)

    def crear_tablero(self, nivel):
        if nivel.numero == NUMERO:
            return construir_tablero(nivel, grietas=3, decorar=decorar_secreto)
        return super().crear_tablero(nivel)

    def musica_nivel(self, n):
        return MUSICA if n == NUMERO else super().musica_nivel(n)

    def guardianes_iniciales(self):
        return list(self.nivel.guardianes) if self.es_secreta() else super().guardianes_iniciales()

    def memoria_inicial(self, tipo):
        if self.es_secreta() and tipo == 3:
            return {"indice_patrulla": INDICE_PATRULLA_INICIAL}
        return super().memoria_inicial(tipo)

    def mover(self, i, tipo, otros):
        if self.es_secreta():
            return mover_guardian(tipo, self.nivel, self.agentes[i], self.jugador, self.memorias[i], otros)
        return super().mover(i, tipo, otros)

    def es_final(self, n):
        return n == NUMERO or super().es_final(n)

    def al_terminar(self, n):
        self.secreto_nuevo = n == 3 and not self.secreto
        if self.secreto_nuevo:
            self.secreto = True
            guardar_progreso({"secreto": True})
            self.actualizar_camaras()

    def desbloqueada(self, n):
        if n == NUMERO:
            return self.secreto
        return super().desbloqueada(n)

    def opacidad_oscuridad(self):
        return OSCURIDAD + 25 if self.es_secreta() else super().opacidad_oscuridad()

    def textos_final(self, brillo):
        if self.es_secreta():
            return [
                (self.f_ayuda_tit, "¡CÁMARA SECRETA SUPERADA!", ORO, 66),
                (self.f_grande, "¡Leyenda!", CREMA, 134),
                (self.f_ayuda, "Escapaste de los tres guardianes a la vez", CREMA_TENUE, 196),
                (self.f_texto, "Enter: volver al menú", brillo, 254),
            ]
        textos = super().textos_final(brillo)
        if self.secreto_nuevo:
            textos = [
                (self.f_ayuda_tit, "¡JUEGO COMPLETADO!", ORO, 56),
                (self.f_grande, "¡Felicidades!", CREMA, 118),
                (self.f_ayuda, "Escapaste de las tres cámaras del laberinto", CREMA_TENUE, 174),
                (self.f_ayuda_enc, "Se desbloqueó una cámara secreta en el menú",
                 mezclar(PELIGRO, ORO, 0.5 + 0.5 * math.sin(self.t * 5)), 218),
                (self.f_texto, "Enter: volver al menú", brillo, 262),
            ]
        return textos

    def texto_ayuda_menu(self):
        if self.secreto:
            return "Enter: jugar  ·  S: cámara secreta  ·  F11 pantalla completa  ·  Esc salir"
        return super().texto_ayuda_menu()

    def tecla_extra(self, e):
        if e.key in (pygame.K_4, pygame.K_KP4):
            self.elegir_camara(NUMERO)
            return True
        return super().tecla_extra(e)

    # ---------------------------------------------------------- menú
    def eventos_menu(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_s:
            self.jugar_secreto()
        elif (e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.secreto
              and self.boton_secreto.collidepoint(self.a_lienzo(e.pos))):
            self.jugar_secreto()
        else:
            super().eventos_menu(e)

    def actualizar(self, dt):
        if self.en_menu:
            raton = self.a_lienzo(pygame.mouse.get_pos())
            objetivo = 1.0 if self.secreto and self.boton_secreto.collidepoint(raton) else 0.0
            self.hover_secreto += (objetivo - self.hover_secreto) * min(1, dt * 12)
        super().actualizar(dt)

    def dibujar_menu(self, s):
        super().dibujar_menu(s)
        if not self.secreto:
            return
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
