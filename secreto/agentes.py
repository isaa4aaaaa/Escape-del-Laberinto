"""Mueve a los tres guardianes en la cámara secreta usando los agentes del
proyecto (juego/agentes.py) sin modificarlos.

Para que los guardianes no se encimen, las celdas de los otros guardianes se
pasan como obstáculos adicionales mediante un nivel "vista" con más muros.
"""

from types import SimpleNamespace

from juego.agentes import AGENTES


def mover_guardian(tipo, nivel, pos_agente, pos_jugador, memoria, bloqueadas=frozenset()):
    """tipo 1: A*, 2: alfa-beta, 3: lógico. Devuelve la nueva posición."""
    if tipo == 3:
        # El centinela sigue su ronda; si otro guardián ocupa la siguiente celda, espera.
        indice_previo = memoria.get("indice_patrulla", 0)
        nueva = AGENTES[3](nivel, pos_agente, pos_jugador, memoria)
        if nueva in bloqueadas:
            memoria["indice_patrulla"] = indice_previo
            memoria["ultima_accion"] = "BC |= A_patrullar (espera)"
            memoria["deteccion_logica"] = False
            return pos_agente
        return nueva
    vista = SimpleNamespace(muros=nivel.muros | set(bloqueadas), salida=nivel.salida)
    return AGENTES[tipo](vista, pos_agente, pos_jugador, memoria)
