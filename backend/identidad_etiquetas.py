"""Gestor de etiquetas respaldado por el modelo de identidad (H-022, Fase 3).

Sustituye a `tags.GestorEtiquetas` como fuente de verdad para las
etiquetas de KAFU, sin cambiar su interfaz pública: `ui.py` sigue
llamando exactamente a los mismos cuatro métodos —
`obtener_etiquetas`, `anadir_etiqueta`, `obtener_todas_las_etiquetas`,
`obtener_todos_los_elementos_etiquetados` — y recibe las mismas formas
de respuesta. Por debajo, ya no lee ni escribe `tags.json`: usa
Documento, Carpeta, Etiqueta (KF-002, KF-003) y la Relación
`etiquetado_como` (KF-002 §1.9), persistidos en archivos propios dentro
del directorio de datos del usuario.

`tags.json` no se toca desde este módulo. Sigue existiendo como archivo
heredado; la migración a este modelo se hace una sola vez con
`migracion_tags.migrar_tags` (ver `inicializar_fase3.py`).

Un elemento sin ninguna etiqueta todavía no tiene Documento ni Carpeta:
se crea la primera vez que se le añade una etiqueta, no antes.
"""

import json
import os
from dataclasses import asdict
from datetime import date

from entidades import (
    Estado,
    FabricaDeEntidades,
    PrioridadPersonal,
    PrioridadSistema,
    reconstituir_carpeta,
    reconstituir_documento,
    reconstituir_etiqueta,
)
from identidad import GeneradorDeCodigosVisibles
from migracion_tags import _tipo_de_contenido
from relaciones import (
    TIPO_ETIQUETADO_COMO,
    EstadoRelacion,
    etiquetado_como,
    reconstituir_relacion,
)
from user_data import ruta_datos_usuario


class FamiliaRequeridaError(Exception):
    """Se lanza al crear una etiqueta nueva sin indicar su familia.

    KF-003 §3 exige que la familia de una Etiqueta la elija libremente el
    usuario en el momento de creación: no se puede inferir. Este gestor
    nunca la inventa; cuando falta, delega la decisión a quien lo llamó
    (en KAFU, `ui.py`) lanzando esta excepción con el nombre de la
    etiqueta que la necesita.
    """

    def __init__(self, nombre_etiqueta):
        self.nombre_etiqueta = nombre_etiqueta
        super().__init__(
            f"La etiqueta '{nombre_etiqueta}' es nueva y necesita una familia (KF-003 §3)."
        )


class GestorEtiquetasConIdentidad:
    def __init__(self, directorio_datos=None):
        self.directorio_datos = directorio_datos or os.path.dirname(
            ruta_datos_usuario("etiquetas.json")
        )
        os.makedirs(self.directorio_datos, exist_ok=True)

        self._generador = GeneradorDeCodigosVisibles()
        self._fabrica = FabricaDeEntidades(self._generador)

        self._documentos = {}  # id_interno -> Documento
        self._carpetas = {}  # id_interno -> Carpeta
        self._etiquetas = {}  # id_interno -> Etiqueta
        self._relaciones = []  # [Relacion, ...]
        self._id_por_ruta = {}  # ruta -> id_interno (Documento o Carpeta)

        self._cargar()

    # ------------------------------------------------------------------
    # API pública — misma forma que tags.GestorEtiquetas
    # ------------------------------------------------------------------
    def obtener_etiquetas(self, ruta_elemento):
        """Devuelve la lista de etiquetas asociadas a `ruta_elemento`."""
        id_entidad = self._id_por_ruta.get(ruta_elemento)
        if id_entidad is None:
            return []
        return [
            self._etiquetas[relacion.destino].nombre
            for relacion in self._relaciones_de(id_entidad)
        ]

    def anadir_etiqueta(self, ruta_elemento, etiqueta, familia=None):
        """Añade `etiqueta` a `ruta_elemento` y persiste el cambio.

        No hace nada si la etiqueta está vacía o ya existía para ese
        elemento. Devuelve la lista de etiquetas resultante — igual que
        `tags.GestorEtiquetas.anadir_etiqueta`.

        `familia` es nuevo respecto a la API anterior, y opcional
        (`None` por defecto) para no romper compatibilidad: solo hace
        falta la primera vez que se crea una etiqueta con ese nombre en
        todo KAFU. Si falta en ese caso, lanza `FamiliaRequeridaError` en
        vez de inventar una.
        """
        etiqueta = (etiqueta or "").strip()
        if not etiqueta:
            return self.obtener_etiquetas(ruta_elemento)

        ya_asignadas = self.obtener_etiquetas(ruta_elemento)
        if etiqueta in ya_asignadas:
            return ya_asignadas

        id_entidad = self._id_por_ruta.get(ruta_elemento)
        if id_entidad is None:
            id_entidad = self._crear_entidad_para_ruta(ruta_elemento)

        entidad_etiqueta = self._buscar_etiqueta_por_nombre(etiqueta)
        if entidad_etiqueta is None:
            if not familia:
                raise FamiliaRequeridaError(etiqueta)
            entidad_etiqueta = self._fabrica.crear_etiqueta(
                nombre=etiqueta, familia=familia, fecha_de_creacion=_hoy()
            )
            self._etiquetas[entidad_etiqueta.id_interno] = entidad_etiqueta

        relacion = etiquetado_como(
            self._entidad_por_id(id_entidad),
            entidad_etiqueta,
            motivo="añadida manualmente desde la interfaz",
            fecha=_hoy(),
        )
        self._relaciones.append(relacion)
        self._guardar()

        return self.obtener_etiquetas(ruta_elemento)

    def obtener_todas_las_etiquetas(self):
        """Devuelve, sin duplicados y ordenada, la lista de todas las
        etiquetas usadas en cualquier elemento conocido por KAFU."""
        return sorted((e.nombre for e in self._etiquetas.values()), key=str.lower)

    def obtener_todos_los_elementos_etiquetados(self):
        """Devuelve `(ruta, etiquetas)` para cada elemento con al menos
        una etiqueta asignada — misma forma que la versión anterior."""
        resultado = []
        for ruta, id_entidad in self._id_por_ruta.items():
            etiquetas = [
                self._etiquetas[r.destino].nombre for r in self._relaciones_de(id_entidad)
            ]
            if etiquetas:
                resultado.append((ruta, etiquetas))
        return resultado

    # ------------------------------------------------------------------
    # Internos
    # ------------------------------------------------------------------
    def _relaciones_de(self, id_entidad):
        return [
            relacion
            for relacion in self._relaciones
            if relacion.origen == id_entidad
            and relacion.tipo_relacion == TIPO_ETIQUETADO_COMO
            and relacion.estado == EstadoRelacion.CONFIRMADA
        ]

    def _entidad_por_id(self, id_entidad):
        return self._documentos.get(id_entidad) or self._carpetas.get(id_entidad)

    def _buscar_etiqueta_por_nombre(self, nombre):
        clave = nombre.strip().lower()
        for etiqueta in self._etiquetas.values():
            if etiqueta.nombre.strip().lower() == clave:
                return etiqueta
        return None

    def _crear_entidad_para_ruta(self, ruta):
        es_carpeta = os.path.isdir(ruta)
        nombre_de_referencia = os.path.basename(os.path.normpath(ruta)) or ruta

        if es_carpeta:
            entidad = self._fabrica.crear_carpeta(
                nombre_de_referencia=nombre_de_referencia,
                fecha_de_incorporacion=_hoy(),
                estado=Estado.ACTIVO,
            )
            self._carpetas[entidad.id_interno] = entidad
        else:
            entidad = self._fabrica.crear_documento(
                nombre_de_referencia=nombre_de_referencia,
                tipo_de_contenido=_tipo_de_contenido(ruta),
                fecha_de_incorporacion=_hoy(),
                prioridad_personal=PrioridadPersonal.P1,
                prioridad_sistema=PrioridadSistema.S1,
                estado=Estado.ACTIVO,
            )
            self._documentos[entidad.id_interno] = entidad

        self._id_por_ruta[ruta] = entidad.id_interno
        return entidad.id_interno

    # ------------------------------------------------------------------
    # Persistencia
    # ------------------------------------------------------------------
    def _cargar(self):
        for datos in self._leer_json("documentos.json", []):
            documento = reconstituir_documento(datos)
            self._documentos[documento.id_interno] = documento
            self._generador.registrar_codigo_existente(documento.codigo_visible)

        for datos in self._leer_json("carpetas.json", []):
            carpeta = reconstituir_carpeta(datos)
            self._carpetas[carpeta.id_interno] = carpeta
            self._generador.registrar_codigo_existente(carpeta.codigo_visible)

        for datos in self._leer_json("etiquetas.json", []):
            etiqueta = reconstituir_etiqueta(datos)
            self._etiquetas[etiqueta.id_interno] = etiqueta
            self._generador.registrar_codigo_existente(etiqueta.codigo_visible)

        for datos in self._leer_json("relaciones.json", []):
            self._relaciones.append(reconstituir_relacion(datos))

        self._id_por_ruta = self._leer_json("identidades_por_ruta.json", {})

    def _guardar(self):
        self._escribir_json(
            "documentos.json", [_a_diccionario(d) for d in self._documentos.values()]
        )
        self._escribir_json(
            "carpetas.json", [_a_diccionario(c) for c in self._carpetas.values()]
        )
        self._escribir_json(
            "etiquetas.json", [_a_diccionario(e) for e in self._etiquetas.values()]
        )
        self._escribir_json(
            "relaciones.json", [_a_diccionario(r) for r in self._relaciones]
        )
        self._escribir_json("identidades_por_ruta.json", self._id_por_ruta)

    def _leer_json(self, nombre_archivo, valor_por_defecto):
        ruta = os.path.join(self.directorio_datos, nombre_archivo)
        if not os.path.exists(ruta):
            return valor_por_defecto
        try:
            with open(ruta, "r", encoding="utf-8") as archivo:
                return json.load(archivo)
        except (json.JSONDecodeError, OSError):
            return valor_por_defecto

    def _escribir_json(self, nombre_archivo, datos):
        ruta = os.path.join(self.directorio_datos, nombre_archivo)
        with open(ruta, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, ensure_ascii=False, indent=2)


def _a_diccionario(entidad):
    datos = asdict(entidad)
    datos.pop("_centinela", None)
    for clave, valor in datos.items():
        if hasattr(valor, "value"):
            datos[clave] = valor.value
    return datos


def _hoy():
    return date.today().isoformat()
