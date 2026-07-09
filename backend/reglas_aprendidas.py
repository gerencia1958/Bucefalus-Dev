"""Reglas de clasificación aprendidas del usuario (KAFU).

Cuando el usuario activa "Recordar esta decisión para documentos
similares" al aceptar o corregir una sugerencia de clasificación, KAFU no
se limita a aplicar la etiqueta a ese elemento concreto: además registra
aquí una regla que podrá reutilizarse automáticamente en documentos
equivalentes en el futuro.

Este módulo es un sistema deliberadamente independiente de cualquier
motor de IA: solo memoriza decisiones explícitas y ya tomadas por el
propio usuario, nunca infiere nada por su cuenta ni analiza contenido.
Es, junto con las reglas objetivas del sistema (`sugerencias.py`) y el
futuro `AnalizadorDeContenido`, una de las tres fuentes de clasificación
que KAFU está pensado para combinar (ver `sugerencias.FuenteReglasAprendidas`).

Coherente con KF-000 — Principios Fundacionales de KAFU: todo se guarda
localmente, nada sale del equipo, y el usuario es quien decide qué se
recuerda: nunca se aprende una regla sin que el usuario la haya activado
explícitamente.
"""

import json
import os

from user_data import ruta_datos_usuario


class GestorReglasAprendidas:
    """Persiste y consulta reglas de clasificación aprendidas del usuario.

    Cada regla asocia un criterio objetivo y local (por ejemplo, una
    extensión o el nombre de una carpeta contenedora) con una etiqueta.
    Se guardan en un JSON propio (por defecto `reglas_aprendidas.json`,
    dentro del directorio de datos del usuario, `user_data/`; ver
    `user_data.py`) con la forma:

        [
            {"tipo_criterio": "extension", "valor_criterio": ".md", "etiqueta": "Documentación"},
            {"tipo_criterio": "carpeta", "valor_criterio": "Facturas", "etiqueta": "Contabilidad"},
            ...
        ]

    `reglas_aprendidas.json` es un dato del usuario, no código fuente de
    KAFU: vive fuera del árbol de la aplicación y no se versiona con Git.
    Si el archivo no existe todavía, se crea automáticamente en cuanto se
    aprende la primera regla.
    """

    def __init__(self, ruta_archivo=None):
        if ruta_archivo is None:
            ruta_archivo = ruta_datos_usuario("reglas_aprendidas.json")
        self.ruta_archivo = ruta_archivo
        self._reglas = self._cargar()

    # ------------------------------------------------------------------
    # Persistencia
    # ------------------------------------------------------------------
    def _cargar(self):
        if not os.path.exists(self.ruta_archivo):
            return []

        try:
            with open(self.ruta_archivo, "r", encoding="utf-8") as archivo:
                contenido = json.load(archivo)
        except (json.JSONDecodeError, OSError):
            return []

        return contenido if isinstance(contenido, list) else []

    def _guardar(self):
        with open(self.ruta_archivo, "w", encoding="utf-8") as archivo:
            json.dump(self._reglas, archivo, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------
    # Operaciones sobre reglas
    # ------------------------------------------------------------------
    def aprender_regla(self, tipo_criterio, valor_criterio, etiqueta):
        """Registra que, ante `tipo_criterio`/`valor_criterio`, el usuario
        prefiere la etiqueta `etiqueta`. No duplica reglas idénticas."""
        tipo_criterio = (tipo_criterio or "").strip()
        valor_criterio = (valor_criterio or "").strip()
        etiqueta = (etiqueta or "").strip()
        if not tipo_criterio or not valor_criterio or not etiqueta:
            return

        ya_existe = any(
            regla["tipo_criterio"] == tipo_criterio
            and regla["valor_criterio"].lower() == valor_criterio.lower()
            and regla["etiqueta"].lower() == etiqueta.lower()
            for regla in self._reglas
        )
        if ya_existe:
            return

        self._reglas.append(
            {
                "tipo_criterio": tipo_criterio,
                "valor_criterio": valor_criterio,
                "etiqueta": etiqueta,
            }
        )
        self._guardar()

    def reglas_aplicables(self, tipo_criterio, valor_criterio):
        """Devuelve las etiquetas aprendidas para `tipo_criterio`/`valor_criterio`."""
        valor_normalizado = (valor_criterio or "").strip().lower()
        return [
            regla["etiqueta"]
            for regla in self._reglas
            if regla["tipo_criterio"] == tipo_criterio
            and regla["valor_criterio"].lower() == valor_normalizado
        ]

    def obtener_todas_las_reglas(self):
        """Devuelve una copia de todas las reglas aprendidas hasta ahora.

        Información de solo lectura ya persistida: no añade ninguna
        lógica nueva de aprendizaje. Sirve de base al Índice de
        Conocimiento (ver `indice_conocimiento.py`) para su categoría
        "Reglas".
        """
        return [dict(regla) for regla in self._reglas]
