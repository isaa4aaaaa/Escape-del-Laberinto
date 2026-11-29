"""Pruebas de la cámara secreta. Uso: python -m secreto.test_secreto"""

from collections import deque

from .agentes import mover_guardian
from .nivel import INDICE_PATRULLA_INICIAL, NivelSecreto


def probar_guardianes():
    nivel = NivelSecreto()
    assert [t for t, _ in nivel.guardianes] == [1, 2, 3], "Deben estar los tres guardianes"
    # no se enciman: las celdas de otros guardianes cuentan como obstáculo
    pos = mover_guardian(1, nivel, (1, 10), (1, 8), {}, {(1, 9)})
    assert pos != (1, 9), "El escarabajo no debe entrar a la celda de otro guardián"
    # el centinela espera si su siguiente celda está ocupada
    mem = {"indice_patrulla": INDICE_PATRULLA_INICIAL}
    siguiente = mover_guardian(3, nivel, (9, 9), (1, 1), dict(mem), frozenset())
    quieto = mover_guardian(3, nivel, (9, 9), (1, 1), mem, {siguiente})
    assert quieto == (9, 9) and mem["indice_patrulla"] == INDICE_PATRULLA_INICIAL
    print("Guardianes OK")


def probar_ganable():
    """BFS sobre las jugadas del jugador (los guardianes son deterministas)."""
    nivel = NivelSecreto()
    tipos = [t for t, _ in nivel.guardianes]
    inicio = (nivel.inicio_jugador, tuple(p for _, p in nivel.guardianes), INDICE_PATRULLA_INICIAL)
    visit = {inicio}
    q = deque([(inicio, 0)])
    while q:
        (jug, pos, idx), pasos = q.popleft()
        for d in nivel.vecinos(jug):
            if d in pos:
                continue
            if d == nivel.salida:
                print(f"Cámara secreta ganable en {pasos + 1} movimientos ({len(visit)} estados)")
                return
            nuevas, nidx, atrapado = list(pos), idx, False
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
                q.append((estado, pasos + 1))
    raise AssertionError("La cámara secreta debe poder ganarse")


if __name__ == "__main__":
    probar_guardianes()
    probar_ganable()
    print("PRUEBAS DE LA CÁMARA SECRETA CORRECTAS.")
