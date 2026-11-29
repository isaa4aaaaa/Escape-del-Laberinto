# Escape del Laberinto

Videojuego por turnos en Python y PyGame en el que un jugador humano debe atravesar tres laberintos de `10 × 10` celdas desde `(1, 1)` hasta la salida `(10, 10)` evitando ser capturado por un agente inteligente distinto en cada cámara.

## Agentes implementados

1. **Cámara I — Búsqueda A\*** ([juego/agentes.py](juego/agentes.py)): recalcula la ruta óptima en cada turno con costo unitario y heurística de distancia Manhattan, ejecutando únicamente el primer paso.
2. **Cámara II — Minimax con poda alfa-beta** ([juego/agentes.py](juego/agentes.py)): búsqueda adversarial con el guardián como `MAX` y el jugador como `MIN`, profundidad máxima de 4 movimientos individuales y desempate por profundidad en estados terminales.
3. **Cámara III — Agente basado en conocimiento** ([juego/agentes.py](juego/agentes.py)): base de conocimiento en lógica proposicional evaluada por tablas de verdad que infiere tanto la acción de captura (`BC |= A_<dir>`) cuando el jugador entra en una de las 4 celdas adyacentes como la acción de patrullaje (`BC |= A_patrullar`).

> **Nivel 3:** el guardián sigue la ruta del Anexo `(8,9) → (9,9) → (9,8) → (8,8) → (8,9)` iniciando en `(8, 9)`, tal como lo define el escenario del profesor.

## Cámara secreta (extra)

Al superar las tres cámaras se desbloquea una **cámara secreta** (no forma parte del
enunciado) con los tres guardianes a la vez, cada uno con su propio algoritmo
(A\*, alfa-beta y agente lógico). Se accede desde el menú (botón *Cámara secreta* o
tecla `S`) o con la tecla `4`. El desbloqueo se guarda en `progreso.json`.

## Requisitos e instalación

```bash
pip install -r requirements.txt
```

## Ejecución

Iniciar el videojuego:

```bash
python main.py
```

(También puede ejecutarse directamente con `python juego/interfaz.py`.)

Ejecutar las pruebas automatizadas de los tres niveles y agentes:

```bash
python test_niveles.py
```

## Controles

- **Flechas** o **WASD**: moverse 1 celda por turno
- **`1`, `2`, `3`** (o clic en las tablillas del panel lateral): cambiar de cámara (solo a las ya desbloqueadas; se superan en orden I → II → III)
- **`U`**: deshacer última jugada
- **`R`**: reiniciar cámara actual
- **`Enter`** / **`Espacio`**: continuar a la siguiente cámara o reintentar
- **`F11`** (o `Alt + Enter`): pantalla completa
- **`Esc`**: salir de pantalla completa / cerrar el juego
