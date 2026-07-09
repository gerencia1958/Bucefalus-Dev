import json
import os

from user_data import ruta_datos_usuario


class GestorEtiquetas:
    """Gestiona la persistencia de etiquetas asociadas a archivos y carpetas.

    Las etiquetas se guardan en un archivo JSON (por defecto `tags.json`,
    dentro del directorio de datos del usuario, `user_data/`; ver
    `user_data.py`) con la forma:

        {
            "/ruta/absoluta/al/elemento": ["etiqueta1", "etiqueta2"],
            ...
        }

    `tags.json` es un dato del usuario, no código fuente de KAFU: vive
    fuera del árbol de la aplicación y no se versiona con Git. Si el
    archivo no existe todavía, se crea automáticamente en cuanto se
    guarda la primera etiqueta.
    """

    def __init__(self, ruta_archivo=None):
        if ruta_archivo is None:
            ruta_archivo = ruta_datos_usuario("tags.json")
        self.ruta_archivo = ruta_archivo
        self._tags = self._cargar()

    # ------------------------------------------------------------------
    # Persistencia
    # ------------------------------------------------------------------
    def _cargar(self):
        if not os.path.exists(self.ruta_archivo):
            return {}

        try:
            with open(self.ruta_archivo, "r", encoding="utf-8") as archivo:
                contenido = json.load(archivo)
        except (json.JSONDecodeError, OSError):
            return {}

        return contenido if isinstance(contenido, dict) else {}

    def _guardar(self):
        with open(self.ruta_archivo, "w", encoding="utf-8") as archivo:
            json.dump(self._tags, archivo, ensure_ascii=False, indent=2, sort_keys=True)

    # ------------------------------------------------------------------
    # Operaciones sobre etiquetas
    # ------------------------------------------------------------------
    def obtener_etiquetas(self, ruta_elemento):
        """Devuelve la lista de etiquetas asociadas a `ruta_elemento`."""
        return list(self._tags.get(ruta_elemento, []))

    def anadir_etiqueta(self, ruta_elemento, etiqueta):
        """Añade `etiqueta` a `ruta_elemento` y persiste el cambio.

        No hace nada si la etiqueta está vacía o ya existía para ese
        elemento. Devuelve la lista de etiquetas resultante.
        """
        etiqueta = (etiqueta or "").strip()
        if not etiqueta:
            return self.obtener_etiquetas(ruta_elemento)

        etiquetas_elemento = self._tags.setdefault(ruta_elemento, [])
        if etiqueta not in etiquetas_elemento:
            etiquetas_elemento.append(etiqueta)
            self._guardar()

        return list(etiquetas_elemento)

    def obtener_todas_las_etiquetas(self):
        """Devuelve, sin duplicados y ordenada, la lista de todas las
        etiquetas usadas en cualquier elemento del proyecto.

        Sirve como base para sugerir etiquetas "ya existentes en el
        proyecto" (ver `sugerencias.py`), sin duplicar aquí ninguna
        lógica de sugerencia: este método solo expone los datos ya
        persistidos.
        """
        todas = set()
        for etiquetas_elemento in self._tags.values():
            todas.update(etiquetas_elemento)

        return sorted(todas, key=str.lower)

    def obtener_todos_los_elementos_etiquetados(self):
        """Devuelve una lista de `(ruta, etiquetas)` para cada elemento
        que tiene al menos una etiqueta asignada.

        Es información de solo lectura ya persistida: no añade ninguna
        lógica nueva de etiquetado. Sirve de base al Índice de
        Conocimiento (ver `indice_conocimiento.py`) para su categoría
        "Expedientes", ya que un elemento con etiquetas es, como mínimo,
        algo sobre lo que KAFU ya ha acumulado conocimiento.
        """
        return [
            (ruta, list(etiquetas))
            for ruta, etiquetas in self._tags.items()
            if etiquetas
        ]
