"""Relación (KF-002 §1.9): el vínculo tipado entre dos entidades cualesquiera.

Implementación mínima que cubre exactamente los atributos que fija
KF-002 §1.9, necesaria a partir de H-022 Fase 2 para representar la
Relación "etiquetado_como" al migrar `tags.json`.

Deliberadamente fuera de este módulo: cualquier tipo de relación basada
en heurística (`es_version_de`, `posible_duplicado_de`, `relacionado_con`
— KF-002 §10). Esas requieren detección por hash o similitud, que sigue
fuera del alcance de H-022 (ver "H-022 - Contrato del Hito.md"). La
única relación que este módulo sabe construir hoy, `etiquetado_como`, no
es una sugerencia por revisar: es un hecho que el usuario ya confirmó al
etiquetar manualmente, y nace ya con estado Confirmada.
"""

from dataclasses import dataclass
from enum import Enum

TIPO_ETIQUETADO_COMO = "etiquetado_como"


class EstadoRelacion(str, Enum):
    """Estado de una Relación (KF-002 §1.9)."""

    PROPUESTA = "Propuesta"
    CONFIRMADA = "Confirmada"
    DESCARTADA = "Descartada"


class Confianza(str, Enum):
    """Nivel de confianza de una Relación (KF-002 §1.9)."""

    ALTA = "Alta"
    MEDIA = "Media"
    BAJA = "Baja"


@dataclass
class Relacion:
    """Vínculo tipado entre dos entidades (KF-002 §1.9).

    `origen` y `destino` son los `id_interno` (UUID) de las entidades
    relacionadas, no las entidades en sí — este módulo no necesita
    conocer la forma exacta de Documento, Carpeta o Etiqueta.
    """

    origen: str
    destino: str
    tipo_relacion: str
    confianza: Confianza
    motivo: str
    quien_la_propuso: str
    estado: EstadoRelacion
    fecha: str


def etiquetado_como(entidad, etiqueta, motivo, fecha):
    """Construye la Relación "etiquetado_como", ya confirmada.

    Pensada para migrar asignaciones que el usuario ya hizo manualmente
    (ej. en `tags.json`): no es una sugerencia nueva a la espera de
    revisión, así que nace directamente con `estado=Confirmada` y
    `confianza=Alta`.
    """
    return Relacion(
        origen=entidad.id_interno,
        destino=etiqueta.id_interno,
        tipo_relacion=TIPO_ETIQUETADO_COMO,
        confianza=Confianza.ALTA,
        motivo=motivo,
        quien_la_propuso="usuario",
        estado=EstadoRelacion.CONFIRMADA,
        fecha=fecha,
    )


def reconstituir_relacion(datos):
    """Reconstruye una Relación ya existente a partir de datos persistidos.

    Relación no tiene identidad propia asignada por una fábrica (KF-003,
    patrón B — uso interno), así que no hay fuga que proteger aquí: es
    una reconstrucción directa.
    """
    return Relacion(
        origen=datos["origen"],
        destino=datos["destino"],
        tipo_relacion=datos["tipo_relacion"],
        confianza=Confianza(datos["confianza"]),
        motivo=datos["motivo"],
        quien_la_propuso=datos["quien_la_propuso"],
        estado=EstadoRelacion(datos["estado"]),
        fecha=datos["fecha"],
    )
