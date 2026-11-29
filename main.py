"""Punto de entrada principal de Escape del Laberinto."""

try:
    # Contenido extra opcional (carpeta secreto/). Si se borra, se juega la versión base.
    from secreto import JuegoConSecreto as Juego
except ImportError:
    from juego.interfaz import Juego


if __name__ == "__main__":
    Juego().ejecutar()
