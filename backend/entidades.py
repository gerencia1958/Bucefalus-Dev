"""Entidades con identidad propia de KAFU (H-022, Fase 1: Modelo interno).

Documento, Carpeta y Etiqueta, tal como las define KF-002 (§1.2, §1.3,
§1.6), con la identidad que les asigna KF-003: un identificador interno
estable (`identidad.nuevo_id_interno`) y un identificador visible
(`identidad.GeneradorDeCodigosVisibles`).

Deliberadamente fuera de este módulo, según el alcance de H-022: Expediente,
Versión, Archivo independiente, Evento y Relación. No porque no importen,
sino porque no son imprescindibles para que la identidad permanente
funcione (ver "H-022 - Contrato del Hito.md").

Este módulo define exclusivamente el modelo en memoria. No lee ni
escribe ningún archivo: convertir `tags.json`, el índice y las rutas
observadas a estas clases es responsabilidad de H-022, Fase 2.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List

from identidad import GeneradorDeCodigosVisibles, nuevo_id_interno

# Centinela privado a este módulo: solo FabricaDeEntidades puede producirlo,
# así que es la única vía capaz de construir Documento, Carpeta o Etiqueta
# con éxito. Sin esto, cualquier módulo podría escribir
# `Documento(id_interno="x", codigo_visible="DOC-000001", ...)` con un
# identificador inventado, sin pasar por el generador de KF-003 — una fuga
# de identidad.
_CENTINELA_FABRICA = object()


def _verificar_creacion_autorizada(centinela, nombre_clase):
    if centinela is not _CENTINELA_FABRICA:
        raise RuntimeError(
            f"{nombre_clase} solo puede crearse a través de FabricaDeEntidades "
            "(evita fugas de identidad — KF-003)."
        )


class Estado(str, Enum):
    """Estados de un Documento o una Carpeta (KF-001 §5)."""

    ACTIVO = "Activo"
    ARCHIVADO = "Archivado"
    ELIMINADO = "Eliminado"
    PERDIDO = "Perdido"
    DESCONOCIDO = "Desconocido"


class EstadoEtiqueta(str, Enum):
    """Estados de una Etiqueta (KF-002 §1.6)."""

    ACTIVA = "Activa"
    INACTIVA = "Inactiva"


class PrioridadPersonal(str, Enum):
    """Prioridad Personal, P1-P4 (KF-001 §6)."""

    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class PrioridadSistema(str, Enum):
    """Prioridad del Sistema, S1-S4 (KF-001 §6)."""

    S1 = "S1"
    S2 = "S2"
    S3 = "S3"
    S4 = "S4"


@dataclass
class Documento:
    """Documento (KF-002 §1.2). Identidad propia y visible (KF-003, patrón A).

    `prioridad_personal` y `prioridad_sistema` no tienen valor por
    defecto: KF-001 §6 no fija ninguno, así que inventar uno (ej. "P3
    por defecto") sería una decisión de producto disfrazada de detalle
    técnico. Queda en manos de quien cree el Documento —en H-022, Fase
    2, la propia migración— decidirlo explícitamente.

    `estado` sí tiene valor por defecto (Activo): no es una decisión de
    producto, es una consecuencia casi tautológica de estar creando la
    entidad ahora mismo a partir de algo que existe y es accesible.
    """

    id_interno: str
    codigo_visible: str
    nombre_de_referencia: str
    tipo_de_contenido: str
    fecha_de_incorporacion: str
    prioridad_personal: PrioridadPersonal
    prioridad_sistema: PrioridadSistema
    estado: Estado = Estado.ACTIVO
    _centinela: object = field(default=None, repr=False, compare=False)

    def __post_init__(self):
        _verificar_creacion_autorizada(self._centinela, "Documento")


@dataclass
class Carpeta:
    """Carpeta (KF-002 §1.3). Identidad propia y visible (KF-003, patrón A)."""

    id_interno: str
    codigo_visible: str
    nombre_de_referencia: str
    fecha_de_incorporacion: str
    estado: Estado = Estado.ACTIVO
    _centinela: object = field(default=None, repr=False, compare=False)

    def __post_init__(self):
        _verificar_creacion_autorizada(self._centinela, "Carpeta")


@dataclass
class Etiqueta:
    """Etiqueta (KF-002 §1.6). Identidad propia y visible (KF-003, patrón A).

    El código visible (`codigo_visible`) es permanente y no cambia; el
    `nombre` sí puede corregirse con el tiempo sin que eso cree una
    etiqueta distinta — es precisamente la razón por la que Etiqueta
    tiene identidad propia y no identidad por valor (KF-003 §1).
    """

    id_interno: str
    codigo_visible: str
    nombre: str
    fecha_de_creacion: str
    descripcion: str = ""
    estado: EstadoEtiqueta = EstadoEtiqueta.ACTIVA
    sinonimos: List[str] = field(default_factory=list)
    observaciones: str = ""
    _centinela: object = field(default=None, repr=False, compare=False)

    def __post_init__(self):
        _verificar_creacion_autorizada(self._centinela, "Etiqueta")


class FabricaDeEntidades:
    """Punto único de creación de Documento, Carpeta y Etiqueta.

    Concentra aquí la asignación de identidad (KF-003) para que ninguna
    otra parte de KAFU tenga que saber cómo se genera un identificador
    interno o un código visible.
    """

    def __init__(self, generador_de_codigos=None):
        self._generador = generador_de_codigos or GeneradorDeCodigosVisibles()

    def crear_documento(
        self,
        nombre_de_referencia,
        tipo_de_contenido,
        fecha_de_incorporacion,
        prioridad_personal,
        prioridad_sistema,
        **atributos,
    ):
        return Documento(
            id_interno=nuevo_id_interno(),
            codigo_visible=self._generador.codigo_documento(),
            nombre_de_referencia=nombre_de_referencia,
            tipo_de_contenido=tipo_de_contenido,
            fecha_de_incorporacion=fecha_de_incorporacion,
            prioridad_personal=prioridad_personal,
            prioridad_sistema=prioridad_sistema,
            _centinela=_CENTINELA_FABRICA,
            **atributos,
        )

    def crear_carpeta(self, nombre_de_referencia, fecha_de_incorporacion, **atributos):
        return Carpeta(
            id_interno=nuevo_id_interno(),
            codigo_visible=self._generador.codigo_carpeta(),
            nombre_de_referencia=nombre_de_referencia,
            fecha_de_incorporacion=fecha_de_incorporacion,
            _centinela=_CENTINELA_FABRICA,
            **atributos,
        )

    def crear_etiqueta(self, nombre, familia, fecha_de_creacion, **atributos):
        return Etiqueta(
            id_interno=nuevo_id_interno(),
            codigo_visible=self._generador.codigo_etiqueta(familia),
            nombre=nombre,
            fecha_de_creacion=fecha_de_creacion,
            _centinela=_CENTINELA_FABRICA,
            **atributos,
        )


def reconstituir_documento(datos):
    """Reconstruye un Documento ya existente a partir de datos persistidos.

    A diferencia de `FabricaDeEntidades.crear_documento`, no genera
    identidad nueva: reutiliza la que ya trae `datos` (`id_interno`,
    `codigo_visible`). Pensada exclusivamente para cargar entidades desde
    disco al arrancar KAFU — no crea nada, solo restaura.
    """
    return Documento(
        id_interno=datos["id_interno"],
        codigo_visible=datos["codigo_visible"],
        nombre_de_referencia=datos["nombre_de_referencia"],
        tipo_de_contenido=datos["tipo_de_contenido"],
        fecha_de_incorporacion=datos["fecha_de_incorporacion"],
        prioridad_personal=PrioridadPersonal(datos["prioridad_personal"]),
        prioridad_sistema=PrioridadSistema(datos["prioridad_sistema"]),
        estado=Estado(datos["estado"]),
        _centinela=_CENTINELA_FABRICA,
    )


def reconstituir_carpeta(datos):
    """Equivalente a `reconstituir_documento` para Carpeta."""
    return Carpeta(
        id_interno=datos["id_interno"],
        codigo_visible=datos["codigo_visible"],
        nombre_de_referencia=datos["nombre_de_referencia"],
        fecha_de_incorporacion=datos["fecha_de_incorporacion"],
        estado=Estado(datos["estado"]),
        _centinela=_CENTINELA_FABRICA,
    )


def reconstituir_etiqueta(datos):
    """Equivalente a `reconstituir_documento` para Etiqueta."""
    return Etiqueta(
        id_interno=datos["id_interno"],
        codigo_visible=datos["codigo_visible"],
        nombre=datos["nombre"],
        fecha_de_creacion=datos["fecha_de_creacion"],
        descripcion=datos.get("descripcion", ""),
        estado=EstadoEtiqueta(datos.get("estado", EstadoEtiqueta.ACTIVA.value)),
        sinonimos=list(datos.get("sinonimos", [])),
        observaciones=datos.get("observaciones", ""),
        _centinela=_CENTINELA_FABRICA,
    )
