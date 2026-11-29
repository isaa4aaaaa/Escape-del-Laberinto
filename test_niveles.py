"""Pruebas automatizadas de los tres niveles, agentes integrados y reglas de la pauta."""

from collections import deque
from copy import deepcopy

from juego.agentes import (
    decision_alfa_beta_lim,
    eval_estado,
    mover_agente,
    mover_guardian,
    obtener_movimiento_astar,
    obtener_movimiento_logico,
)
from juego.niveles import PATRULLA_NIVEL_3, Nivel


def probar_nivel_1():
    print("=== PRUEBA NIVEL 1: BUSQUEDA A* ===")
    nivel = Nivel(1)
    pos_p = (1, 2)
    pos_g = nivel.inicio_agente
    accion, nueva_pos, ruta = obtener_movimiento_astar(pos_g, pos_p, nivel.muros)
    print(f"Posicion inicial G: {pos_g} -> Objetivo P: {pos_p}")
    print(f"Primer movimiento elegido por A*: {accion} -> Nueva pos G: {nueva_pos}")
    print(f"Longitud de la ruta optima calculada: {len(ruta)}")
    assert accion is not None, "Error: A* no encontro camino"
    assert nueva_pos in nivel.vecinos(pos_g), "Error: movimiento invalido en A*"

    memoria = {}
    pos_integrada = mover_agente(nivel, pos_g, pos_p, memoria)
    assert pos_integrada == nueva_pos
    assert "ultima_accion" in memoria and accion in memoria["ultima_accion"]
    print("Nivel 1 OK!\n")


def probar_nivel_2():
    print("=== PRUEBA NIVEL 2: MINIMAX CON PODA ALFA-BETA (Profundidad 4) ===")
    nivel = Nivel(2)
    pos_p = (2, 1)
    pos_g = nivel.inicio_agente
    accion, nueva_pos = decision_alfa_beta_lim(
        pos_g, pos_p, nivel.muros, nivel.salida, profundidad=4
    )
    print(f"Posicion G: {pos_g} | Posicion P: {pos_p}")
    print(f"Accion seleccionada por Alfa-Beta (prof=4): {accion} -> Nueva pos G: {nueva_pos}")
    assert accion is not None, "Error: Alfa-Beta no devolvio accion"
    assert nueva_pos in nivel.vecinos(pos_g), "Error: movimiento invalido en Alfa-Beta"

    # Verificar que captura inmediata tiene mayor puntaje que captura tardia
    est_captura = {
        "pos_g": (5, 5),
        "pos_p": (5, 5),
        "jugador": "MIN",
        "muros": nivel.muros,
        "salida": nivel.salida,
    }
    assert eval_estado(est_captura, profundidad=3) > eval_estado(est_captura, profundidad=1)

    # Verificar que elige captura inmediata cuando el jugador esta adyacente
    acc_cap, pos_cap = decision_alfa_beta_lim(
        (5, 5), (5, 6), nivel.muros, nivel.salida, profundidad=4
    )
    assert acc_cap == "arriba" and pos_cap == (5, 6)

    memoria = {}
    pos_integrada = mover_agente(nivel, pos_g, pos_p, memoria)
    assert pos_integrada == nueva_pos
    assert "ultima_accion" in memoria and accion in memoria["ultima_accion"]
    print("Nivel 2 OK!\n")


def probar_nivel_3():
    print("=== PRUEBA NIVEL 3: AGENTE BASADO EN CONOCIMIENTO ===")
    nivel = Nivel(3)
    pos_g = nivel.inicio_agente
    assert pos_g == PATRULLA_NIVEL_3[0] == (8, 9), "El guardian debe iniciar en (8, 9) (Anexo)"
    assert PATRULLA_NIVEL_3 == [(8, 9), (9, 9), (9, 8), (8, 8)], "Ruta de patrullaje del Anexo"
    memoria = {}

    # Caso A: Jugador lejos -> inferencia BC |= A_patrullar y ciclo completo
    esperados = PATRULLA_NIVEL_3[1:] + [PATRULLA_NIVEL_3[0]]
    for esperado in esperados:
        siguiente = mover_agente(nivel, pos_g, (1, 2), memoria)
        print(f"  Patrullaje: {pos_g} -> {siguiente} | {memoria['ultima_accion']}")
        assert siguiente in nivel.vecinos(pos_g), "Movimiento de patrulla invalido"
        assert siguiente == esperado, f"Se esperaba {esperado}, se obtuvo {siguiente}"
        assert memoria["deteccion_logica"] is False
        assert "BC |= A_patrullar" in memoria["ultima_accion"]
        pos_g = siguiente

    # Caso B: Guardar copia de memoria (como hace Deshacer) y probar deteccion adyacente
    memoria_previa = deepcopy(memoria)
    assert pos_g == (8, 9)

    accion, nueva_pos, _, detectado = obtener_movimiento_logico(
        pos_g, (8, 10), nivel.muros, memoria["indice_patrulla"]
    )
    print(f"  Deteccion adyacente en (8,10): detectado={detectado}, accion={accion}, nueva_pos={nueva_pos}")
    assert detectado is True and nueva_pos == (8, 10) and accion == "arriba"

    pos_captura = mover_agente(nivel, pos_g, (8, 10), memoria)
    assert pos_captura == (8, 10)
    assert memoria["deteccion_logica"] is True
    assert "BC |= A_arriba" in memoria["ultima_accion"]
    assert memoria_previa["indice_patrulla"] == 0

    # Caso C: Comprobar por BFS que el nivel 3 sigue siendo resoluble con este patrullaje
    q = deque([(nivel.inicio_jugador, 0)])
    visit = {(nivel.inicio_jugador, 0)}
    resoluble = False
    while q and not resoluble:
        p, idx = q.popleft()
        g = PATRULLA_NIVEL_3[idx]
        for np in nivel.vecinos(p):
            if np == g:
                continue
            if np == nivel.salida:
                resoluble = True
                break
            nidx = (idx + 1) % len(PATRULLA_NIVEL_3)
            if np == PATRULLA_NIVEL_3[nidx]:
                continue
            if (np, nidx) not in visit:
                visit.add((np, nidx))
                q.append((np, nidx))
    assert resoluble, "Error: el nivel 3 no seria resoluble con la ruta actual"
    print("  Verificacion BFS: nivel 3 resoluble!")
    print("Nivel 3 OK!\n")


def probar_nivel_secreto():
    print("=== PRUEBA CAMARA SECRETA: LOS TRES GUARDIANES ===")
    nivel = Nivel(4)
    tipos = [t for t, _ in nivel.guardianes]
    assert tipos == [1, 2, 3], "Deben estar los tres guardianes"

    # Los guardianes no se enciman: las celdas de los otros cuentan como obstaculo
    mem = {}
    pos = mover_guardian(1, nivel, (1, 10), (1, 8), mem, {(1, 9)})
    assert pos != (1, 9), "El escarabajo no debe entrar a la celda de otro guardian"

    # BFS sobre las jugadas del jugador (los guardianes son deterministas):
    # debe existir al menos una forma de escapar.
    inicio = (nivel.inicio_jugador, tuple(p for _, p in nivel.guardianes), 0)
    visit = {inicio}
    q = deque([inicio])
    ganable = False
    while q and not ganable:
        jug, pos, idx = q.popleft()
        for d in nivel.vecinos(jug):
            if d in pos:
                continue
            if d == nivel.salida:
                ganable = True
                break
            nuevas = list(pos)
            nidx = idx
            atrapado = False
            for i, tipo in enumerate(tipos):
                m = {"indice_patrulla": nidx} if tipo == 3 else {}
                otras = {p for j, p in enumerate(nuevas) if j != i}
                nuevas[i] = mover_guardian(tipo, nivel, nuevas[i], d, m, otras)
                if tipo == 3:
                    nidx = m.get("indice_patrulla", nidx)
                if nuevas[i] == d:
                    atrapado = True
                    break
            estado = (d, tuple(nuevas), nidx)
            if not atrapado and estado not in visit:
                visit.add(estado)
                q.append(estado)
    assert ganable, "La camara secreta debe poder ganarse"
    print(f"  Verificacion BFS: camara secreta ganable ({len(visit)} estados explorados)")
    print("Camara secreta OK!\n")


if __name__ == "__main__":
    probar_nivel_1()
    probar_nivel_2()
    probar_nivel_3()
    probar_nivel_secreto()
    print("TODAS LAS PRUEBAS PASARON CORRECTAMENTE.")
