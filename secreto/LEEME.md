# Cámara secreta (contenido extra)

Esta carpeta **no forma parte del entregable** del proyecto. Agrega una cuarta
cámara, que se desbloquea al superar las tres cámaras del enunciado, con los tres
guardianes a la vez: escarabajo (A\*), estatua (alfa-beta) y centinela (lógica).

## Cómo quitarla

Borra la carpeta `secreto/` completa. `main.py` detecta que ya no existe y arranca
el juego base sin cambios. No hay que tocar ningún otro archivo.

## Qué contiene

| Archivo | Para qué sirve |
|---|---|
| `nivel.py` | Mapa 10×10 de la cámara y posiciones de los guardianes |
| `agentes.py` | Mueve a los tres guardianes con los agentes de `juego/agentes.py`, sin modificarlos |
| `decoracion.py` | Decoración que mezcla las tres guaridas |
| `juego_secreto.py` | Extiende la interfaz base (`juego/interfaz.py`) a través de sus ganchos |
| `generar_musica.py` | Genera `musica_secreto.wav` por síntesis, sin material de terceros |
| `test_secreto.py` | Pruebas: los guardianes no se enciman y la cámara se puede ganar |

## Uso

- Se desbloquea al terminar la cámara III y dura sólo mientras el juego está abierto:
  al cerrarlo, todo el progreso se reinicia.
- Para entrar: botón **Cámara secreta** en el menú (o tecla `S`). Durante el juego,
  tecla `4` o la tablilla IV del panel.
- Pruebas: `python -m secreto.test_secreto`
- Regenerar la música: `python -m secreto.generar_musica`
