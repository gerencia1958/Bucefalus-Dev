"""Punto único de la carpeta de datos persistentes del usuario en KAFU.

Decisión de arquitectura: KAFU separa con claridad la aplicación (código
fuente) de la información que el propio usuario va generando con su uso
—etiquetas, reglas de clasificación aprendidas y cualquier dato
equivalente que se añada en el futuro—. Toda esa información vive en un
único directorio dedicado, `user_data/`, junto a este módulo.

Este directorio nunca se versiona con Git (ver `.gitignore`): no es
código fuente, es memoria y conocimiento del usuario, coherente con
KF-000 — Principios Fundacionales de KAFU (el usuario conserva siempre la
propiedad de su información).

Cualquier módulo que necesite persistir datos del usuario debe obtener su
ruta a través de `ruta_datos_usuario`, en lugar de construir la ruta por
su cuenta, para que exista un único lugar que decida dónde vive esa
información.
"""

import os

NOMBRE_DIRECTORIO = "user_data"


def ruta_datos_usuario(nombre_archivo):
    """Devuelve la ruta absoluta de `nombre_archivo` dentro del directorio
    de datos persistentes del usuario, creando ese directorio si todavía
    no existe."""
    directorio = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), NOMBRE_DIRECTORIO
    )
    os.makedirs(directorio, exist_ok=True)
    return os.path.join(directorio, nombre_archivo)
