# Escape del Laberinto

Videojuego por turnos hecho en Python con PyGame. El jugador recorre tres laberintos de `10 × 10` celdas, desde `(1, 1)` hasta la salida en `(10, 10)`, y en cada cámara lo persigue un agente inteligente distinto.

## Agentes implementados

Los tres están en [juego/agentes.py](juego/agentes.py).

1. Cámara I, búsqueda A\*: en cada turno recalcula la ruta más corta hacia el jugador (costo unitario, heurística Manhattan) y avanza solo el primer paso.
2. Cámara II, Minimax con poda alfa-beta: el guardián es `MAX` y el jugador `MIN`. Busca hasta 4 movimientos individuales y, en los estados terminales, desempata según la profundidad.
3. Cámara III, agente basado en conocimiento: guarda reglas en lógica proposicional y razona con tablas de verdad. Si el jugador entra a una de sus 4 celdas vecinas, infiere la captura (`BC |= A_<dir>`); si no, infiere que debe seguir patrullando (`BC |= A_patrullar`).

En el nivel 3 el guardián empieza en `(8, 9)` y recorre la ruta del Anexo `(8,9) → (9,9) → (9,8) → (8,8) → (8,9)`, como la define el escenario del profesor.

## Requisitos e instalación

```bash
pip install -r requirements.txt
```

## Ejecución

Para iniciar el juego:

```bash
python main.py
```

También funciona `python juego/interfaz.py`.

Para correr las pruebas automatizadas de los tres niveles:

```bash
python test_niveles.py
```

## Controles

- Flechas o WASD: moverse una celda por turno.
- `1`, `2`, `3`, o clic en las tablillas del panel lateral: cambiar de cámara. Solo se puede ir a las ya desbloqueadas, que se superan en orden I → II → III.
- `U`: deshacer la última jugada.
- `R`: reiniciar la cámara actual.
- `Enter` o `Espacio`: pasar a la siguiente cámara o reintentar.
- `F11` o `Alt + Enter`: pantalla completa.
- `Esc`: salir de pantalla completa o cerrar el juego.
