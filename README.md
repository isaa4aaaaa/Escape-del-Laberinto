# Escape del Laberinto

Videojuego por turnos en Python y PyGame en el que un jugador humano debe atravesar tres laberintos de `10 Ã— 10` celdas desde `(1, 1)` hasta la salida `(10, 10)` evitando ser capturado por un agente inteligente distinto en cada cÃ¡mara.

## Agentes implementados

1. **CÃ¡mara I â€” BÃºsqueda A\*** ([juego/agentes.py](juego/agentes.py)): recalcula la ruta Ã³ptima en cada turno con costo unitario y heurÃ­stica de distancia Manhattan, ejecutando Ãºnicamente el primer paso.
2. **CÃ¡mara II â€” Minimax con poda alfa-beta** ([juego/agentes.py](juego/agentes.py)): bÃºsqueda adversarial con el guardiÃ¡n como `MAX` y el jugador como `MIN`, profundidad mÃ¡xima de 4 movimientos individuales y desempate por profundidad en estados terminales.
3. **CÃ¡mara III â€” Agente basado en conocimiento** ([juego/agentes.py](juego/agentes.py)): base de conocimiento en lÃ³gica proposicional evaluada por tablas de verdad que infiere tanto la acciÃ³n de captura (`BC |= A_<dir>`) cuando el jugador entra en una de las 4 celdas adyacentes como la acciÃ³n de patrullaje (`BC |= A_patrullar`).

> **Nivel 3:** el guardián sigue la ruta del Anexo `(8,9) → (9,9) → (9,8) → (8,8) → (8,9)` iniciando en `(8, 9)`, tal como lo define el escenario del profesor.

## Requisitos e instalaciÃ³n

```bash
pip install -r requirements.txt
```

## EjecuciÃ³n

Iniciar el videojuego:

```bash
python main.py
```

(TambiÃ©n puede ejecutarse directamente con `python juego/interfaz.py`.)

Ejecutar las pruebas automatizadas de los tres niveles y agentes:

```bash
python test_niveles.py
```

## Controles

- **Flechas** o **WASD**: moverse 1 celda por turno
- **`1`, `2`, `3`** (o clic en las tablillas del panel lateral): cambiar de cÃ¡mara
- **`U`**: deshacer Ãºltima jugada
- **`R`**: reiniciar cÃ¡mara actual
- **`Enter`** / **`Espacio`**: continuar a la siguiente cÃ¡mara o reintentar
- **`F11`** (o `Alt + Enter`): pantalla completa
- **`Esc`**: salir de pantalla completa / cerrar el juego
