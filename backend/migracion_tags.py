"""Migración de tags.json al nuevo modelo (H-022, Fase 2).

Convierte el contenido de `tags.json` —hoy indexado por ruta— en
Documento, Carpeta, Etiqueta y Relación con identidad permanente
(KF-002, KF-003).

Regla estricta de esta fase: `tags.json` se abre exclusivamente en
modo lectura y no se modifica en ningún momento. El resultado se
escribe en archivos nuevos e independientes (ver `guardar_resultado`),
de forma que la migración pueda repetirse tantas veces como haga falta
sin ningún riesgo para el original.

Algoritmo (validado con Francisco antes de escribir este módulo):

    Leer tags.json (solo lectura)
    -> por cada ruta:
         ¿existe en disco? -> sí: comprobar si es carpeta o archivo
                            -> no: crear como Documento, estado Perdido,
                               incidencia registrada (no se puede saber
                               con certeza si era carpeta o archivo)
         crear la entidad (Documento o Carpeta) vía FabricaDeEntidades
           (prioridad_personal=P1, prioridad_sistema=S1 — decisión
           explícita de Francisco para todo lo migrado, no un valor
           inventado por la fábrica)
         -> por cada etiqueta de esa ruta:
              ¿ya migrada en esta ejecución? -> sí: reutilizar
                                              -> no: crear con la
                                                 familia que Francisco
                                                 asignó de antemano
                                                 (KF-003 §4: la familia
                                                 no se puede inferir)
              crear Relación "etiquetado_como" (confianza=Alta,
                estado=Confirmada — ya era un hecho confirmado)
    -> guardar Documentos, Carpetas, Etiquetas y Relaciones en archivos
       nuevos
    -> informe: entidades creadas, etiquetas reutilizadas, incidencias
"""

import json
import os
from dataclasses import asdict
from datetime import date

from entidades import Estado, FabricaDeEntidades, PrioridadPersonal, PrioridadSistema
from identidad import GeneradorDeCodigosVisibles
from relaciones import etiquetado_como

_TIPOS_DE_CONTENIDO_CONOCIDOS = {
    ".pdf": "PDF",
    ".doc": "Documento de texto",
    ".docx": "Documento de texto",
    ".txt": "Texto plano",
    ".md": "Documento de texto",
    ".xls": "Hoja de cálculo",
    ".xlsx": "Hoja de cálculo",
    ".rtf": "Documento de texto",
    ".jpg": "Imagen",
    ".jpeg": "Imagen",
    ".png": "Imagen",
    ".ppt": "Presentación",
    ".pptx": "Presentación",
}


class InformeMigracion:
    """Recoge lo que ha ocurrido durante una ejecución de la migración."""

    def __init__(self):
        self.documentos = []
        self.carpetas = []
        self.etiquetas = []
        self.relaciones = []
        self.incidencias = []
        # ruta -> id_interno del Documento/Carpeta creado para ella.
        # Necesario porque ni Documento ni Carpeta guardan su ruta como
        # atributo propio (eso, según KF-002, es propiedad de Archivo, que
        # queda fuera del alcance de H-022) — sin este mapa, H-022 Fase 3
        # no tendría forma de reconocer, al navegar, qué ya se había
        # migrado.
        self.identidades_por_ruta = {}

    def resumen(self):
        return (
            f"Documentos creados: {len(self.documentos)}\n"
            f"Carpetas creadas: {len(self.carpetas)}\n"
            f"Etiquetas creadas: {len(self.etiquetas)}\n"
            f"Relaciones creadas: {len(self.relaciones)}\n"
            f"Incidencias: {len(self.incidencias)}"
        )


def migrar_tags(ruta_tags_json, familias_por_etiqueta, fabrica=None):
    """Ejecuta la migración completa. Nunca modifica `ruta_tags_json`.

    `familias_por_etiqueta` es un diccionario `{nombre_de_etiqueta: familia}`,
    decidido de antemano por el usuario (KF-003 §4). Cualquier etiqueta que
    no aparezca ahí se registra como incidencia y no se migra — no se le
    inventa una familia.
    """
    fabrica = fabrica or FabricaDeEntidades(GeneradorDeCodigosVisibles())
    informe = InformeMigracion()

    with open(ruta_tags_json, "r", encoding="utf-8") as archivo:
        datos_origen = json.load(archivo)

    etiquetas_ya_migradas = {}  # nombre normalizado -> Etiqueta
    hoy = date.today().isoformat()

    for ruta, nombres_de_etiquetas in datos_origen.items():
        existe = os.path.exists(ruta)
        if existe:
            es_carpeta = os.path.isdir(ruta)
            estado = Estado.ACTIVO
        else:
            es_carpeta = False
            estado = Estado.PERDIDO
            informe.incidencias.append(
                f"Ruta no encontrada en disco: '{ruta}'. Se migró como Documento "
                "con estado Perdido; no se pudo confirmar si era carpeta o archivo."
            )

        nombre_de_referencia = os.path.basename(os.path.normpath(ruta)) or ruta

        if es_carpeta:
            entidad = fabrica.crear_carpeta(
                nombre_de_referencia=nombre_de_referencia,
                fecha_de_incorporacion=hoy,
                estado=estado,
            )
            informe.carpetas.append(entidad)
        else:
            entidad = fabrica.crear_documento(
                nombre_de_referencia=nombre_de_referencia,
                tipo_de_contenido=_tipo_de_contenido(ruta),
                fecha_de_incorporacion=hoy,
                prioridad_personal=PrioridadPersonal.P1,
                prioridad_sistema=PrioridadSistema.S1,
                estado=estado,
            )
            informe.documentos.append(entidad)

        informe.identidades_por_ruta[ruta] = entidad.id_interno

        for nombre in nombres_de_etiquetas:
            clave = nombre.strip().lower()
            etiqueta = etiquetas_ya_migradas.get(clave)
            if etiqueta is None:
                familia = familias_por_etiqueta.get(nombre)
                if not familia:
                    informe.incidencias.append(
                        f"Etiqueta '{nombre}' no tiene familia asignada; no se migró."
                    )
                    continue
                etiqueta = fabrica.crear_etiqueta(
                    nombre=nombre, familia=familia, fecha_de_creacion=hoy
                )
                etiquetas_ya_migradas[clave] = etiqueta
                informe.etiquetas.append(etiqueta)

            informe.relaciones.append(
                etiquetado_como(
                    entidad, etiqueta, motivo="migrado desde tags.json", fecha=hoy
                )
            )

    return informe


def _tipo_de_contenido(ruta):
    """Heurística mínima e informativa (KF-002 §1.2: no determina comportamiento)."""
    _, extension = os.path.splitext(ruta)
    extension = extension.lower()
    return _TIPOS_DE_CONTENIDO_CONOCIDOS.get(
        extension, extension.lstrip(".").upper() or "Desconocido"
    )


def guardar_resultado(informe, directorio_salida):
    """Guarda el resultado en archivos nuevos e independientes.

    Nunca escribe sobre `tags.json` ni sobre ningún archivo existente.
    """
    os.makedirs(directorio_salida, exist_ok=True)

    _guardar_json(
        os.path.join(directorio_salida, "documentos.json"),
        [_a_diccionario(d) for d in informe.documentos],
    )
    _guardar_json(
        os.path.join(directorio_salida, "carpetas.json"),
        [_a_diccionario(c) for c in informe.carpetas],
    )
    _guardar_json(
        os.path.join(directorio_salida, "etiquetas.json"),
        [_a_diccionario(e) for e in informe.etiquetas],
    )
    _guardar_json(
        os.path.join(directorio_salida, "relaciones.json"),
        [_a_diccionario(r) for r in informe.relaciones],
    )
    _guardar_json(os.path.join(directorio_salida, "incidencias.json"), informe.incidencias)
    _guardar_json(
        os.path.join(directorio_salida, "identidades_por_ruta.json"),
        informe.identidades_por_ruta,
    )


def _a_diccionario(entidad):
    datos = asdict(entidad)
    datos.pop("_centinela", None)
    for clave, valor in datos.items():
        if hasattr(valor, "value"):
            datos[clave] = valor.value
    return datos


def _guardar_json(ruta, datos):
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=2)
