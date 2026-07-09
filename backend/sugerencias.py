"""Motor de Sugerencias de Clasificación de KAFU (H-020).

Genera sugerencias de clasificación para un archivo o carpeta combinando
varias fuentes independientes, cada una implementada como su propio
módulo/clase. Ninguna fuente de esta fase accede al contenido real de
los documentos: todas trabajan con información ya disponible en el
propio equipo (tipo de elemento, extensión, nombre, carpeta contenedora,
etiquetas ya existentes y reglas que el propio usuario ha enseñado a
KAFU), en línea con KF-000 — Principios Fundacionales de KAFU.

KAFU nunca asigna estas sugerencias automáticamente ni las presenta como
una clasificación definitiva: cada `Sugerencia` incluye un nivel de
confianza, una explicación objetiva y natural de su motivo, y el tipo de
evidencia del que procede (un hecho observable localmente, o, en el
futuro, una interpretación de IA), y es siempre la interfaz (ui.py) quien
deja que el usuario decida —aceptar, rechazar, sustituir por otra
etiqueta o crear una nueva— antes de tocar el sistema de etiquetas.

Las sugerencias que son ciertas pero no aportan valor real de
clasificación (por ejemplo, "Archivo", que no distingue nada) quedan por
debajo de un umbral mínimo de relevancia y no se muestran por defecto
(ver `Sugerencia.relevante` y `MotorSugerenciasClasificacion`).

Arquitectura pensada para tres fuentes que conviven sin conocerse entre
sí y sin necesidad de reescribirse:

    - `FuenteReglasAprendidas`: reglas que el propio usuario enseñó a
      KAFU al marcar "Recordar esta decisión para documentos similares"
      (ver `reglas_aprendidas.py`). Es un sistema independiente del
      motor de IA: solo repite decisiones explícitas ya tomadas por el
      usuario.
    - Las reglas objetivas del sistema (`FuenteTipoElemento`,
      `FuenteReglasLocales`, `FuenteEtiquetasExistentes`): heurísticas
      deterministas basadas en metadatos, no en contenido.
    - `AnalizadorDeContenido`: reservada para el futuro análisis de
      contenido mediante IA, autorizado explícitamente por el usuario.
      No implementada en este hito (`DISPONIBLE = False`).

Cualquier fuente nueva solo necesita heredar de `FuenteDeSugerencias` e
implementar `sugerir(elemento)`; `MotorSugerenciasClasificacion` no
necesita cambios para incorporarla.
"""

import os
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple


class NivelConfianza(str, Enum):
    """Qué tan segura está una fuente de su propia sugerencia.

    Es información para el usuario, nunca una promesa de acierto: KAFU no
    presenta ninguna sugerencia como una clasificación definitiva, sino
    como la opción que considera más probable según la información
    disponible. También determina el orden en que se muestran las
    sugerencias: primero las de mayor evidencia, dejando las más débiles
    al final.
    """

    ALTA = "alta"
    MEDIA = "media"
    BAJA = "baja"

    @property
    def orden(self):
        """Mayor valor = mayor confianza; útil para ordenar y desempatar."""
        return {"alta": 3, "media": 2, "baja": 1}[self.value]


class TipoEvidencia(str, Enum):
    """De dónde procede, en última instancia, una sugerencia.

    KAFU debe transmitir siempre qué parte de una clasificación procede
    de hechos observables en el propio equipo (extensión, nombre,
    ubicación, reglas ya aprendidas del usuario...) y cuál procede de una
    interpretación —por ejemplo, el futuro análisis de contenido mediante
    IA—, que es de naturaleza distinta aunque conviva con las demás
    fuentes. Ninguna fuente activa en este hito usa `INTERPRETACION_IA`
    todavía; queda reservado para cuando `AnalizadorDeContenido` se
    implemente.
    """

    HECHO_OBJETIVO = "hecho_objetivo"
    INTERPRETACION_IA = "interpretacion_ia"

    @property
    def etiqueta_legible(self):
        return {
            "hecho_objetivo": "Hecho objetivo",
            "interpretacion_ia": "Interpretación de IA",
        }[self.value]


@dataclass(frozen=True)
class Sugerencia:
    """Una etiqueta candidata, con su motivo, confianza y origen.

    `criterio`, cuando existe, es una tupla `(tipo_criterio, valor_criterio)`
    —por ejemplo `("extension", ".md")` o `("carpeta", "Facturas")`— que
    identifica la señal objetiva y local que dio lugar a la sugerencia.
    Es lo que permite, si el usuario decide "recordar" la decisión,
    convertirla en una regla aprendida reutilizable (ver
    `reglas_aprendidas.py` y `KafuApp._aprender_regla_desde_sugerencia`
    en ui.py). Las fuentes que no se basan en un criterio discreto
    (por ejemplo, el tipo de elemento) dejan `criterio` en `None`.

    `relevante` marca si la sugerencia aporta valor de clasificación real.
    Algunas señales son ciertas al 100% pero no dicen nada útil sobre el
    elemento (por ejemplo, "Archivo" no distingue nada: todo archivo lo
    cumple). Esas se marcan `relevante=False` para que, por defecto,
    `MotorSugerenciasClasificacion` no las muestre — es el umbral mínimo
    de relevancia. Sigue siendo una propiedad de la propia sugerencia, no
    un descarte silencioso: cualquier fuente puede decidir por sí misma si
    su sugerencia cruza ese umbral.
    """

    etiqueta: str
    motivo: str
    fuente: str
    confianza: NivelConfianza = NivelConfianza.MEDIA
    criterio: Optional[Tuple[str, str]] = None
    tipo_evidencia: TipoEvidencia = TipoEvidencia.HECHO_OBJETIVO
    relevante: bool = True


class FuenteDeSugerencias:
    """Interfaz base de cualquier fuente de sugerencias de clasificación.

    Cada fuente concreta hereda de esta clase e implementa `sugerir`,
    devolviendo una lista de `Sugerencia`. El motor no conoce los
    detalles internos de ninguna fuente: solo esta interfaz.
    """

    NOMBRE = "fuente_generica"
    # Permite al motor omitir fuentes todavía no disponibles (por
    # ejemplo, el futuro análisis de contenido) sin tratarlas como error.
    DISPONIBLE = True

    def sugerir(self, elemento):
        """Devuelve una lista de `Sugerencia` para `elemento` (puede ir vacía).

        `elemento` es el diccionario habitual de KAFU:
        {"nombre": ..., "ruta": ..., "es_carpeta": ...}
        """
        raise NotImplementedError


class FuenteReglasAprendidas(FuenteDeSugerencias):
    """Sugiere etiquetas a partir de decisiones que el propio usuario ya
    tomó y pidió recordar ("Recordar esta decisión para documentos
    similares").

    Es un sistema independiente del motor de IA: no infiere nada, solo
    reproduce reglas que el usuario enseñó explícitamente a KAFU. Por
    tratarse de decisiones propias del usuario, sus sugerencias llevan
    siempre la confianza más alta.
    """

    NOMBRE = "reglas_aprendidas"

    def __init__(self, gestor_reglas_aprendidas):
        self.gestor_reglas_aprendidas = gestor_reglas_aprendidas

    def sugerir(self, elemento):
        sugerencias = []
        nombre = elemento.get("nombre", "")
        ruta = elemento.get("ruta", "")

        if not elemento.get("es_carpeta"):
            _, extension = os.path.splitext(nombre)
            extension = extension.lower()
            if extension:
                for etiqueta in self.gestor_reglas_aprendidas.reglas_aplicables(
                    "extension", extension
                ):
                    sugerencias.append(
                        Sugerencia(
                            etiqueta,
                            f"Detectado por una regla aprendida del usuario para "
                            f"archivos con extensión {extension}",
                            self.NOMBRE,
                            NivelConfianza.ALTA,
                            criterio=("extension", extension),
                        )
                    )

        carpeta_contenedora = os.path.basename(os.path.dirname(ruta))
        if carpeta_contenedora:
            for etiqueta in self.gestor_reglas_aprendidas.reglas_aplicables(
                "carpeta", carpeta_contenedora
            ):
                sugerencias.append(
                    Sugerencia(
                        etiqueta,
                        f"Detectado por una regla aprendida del usuario para "
                        f"la carpeta {carpeta_contenedora}",
                        self.NOMBRE,
                        NivelConfianza.ALTA,
                        criterio=("carpeta", carpeta_contenedora),
                    )
                )

        return sugerencias


class FuenteTipoElemento(FuenteDeSugerencias):
    """Sugiere una etiqueta según si el elemento es archivo o carpeta.

    Es una señal cierta al 100%, pero no distingue nada (todo archivo es
    "Archivo"): no aporta valor real de clasificación. Se marca
    `relevante=False` para que, por defecto, no aparezca en el panel —es
    el umbral mínimo de relevancia—, aunque la fuente sigue formando
    parte de la arquitectura de combinación de señales.
    """

    NOMBRE = "tipo_elemento"

    def sugerir(self, elemento):
        if elemento.get("es_carpeta"):
            return [
                Sugerencia(
                    "Carpeta",
                    "Detectado por tratarse de una carpeta",
                    self.NOMBRE,
                    NivelConfianza.ALTA,
                    relevante=False,
                )
            ]
        return [
            Sugerencia(
                "Archivo",
                "Detectado por tratarse de un archivo",
                self.NOMBRE,
                NivelConfianza.ALTA,
                relevante=False,
            )
        ]


class FuenteEtiquetasExistentes(FuenteDeSugerencias):
    """Sugiere etiquetas que ya se usan en algún otro punto del proyecto.

    Es una señal débil (no está dirigida a este elemento en particular),
    por lo que se marca con confianza baja y queda relegada al final del
    listado; a diferencia del tipo de elemento, sigue aportando valor
    práctico (reutilizar la taxonomía ya existente), así que no se oculta
    tras el umbral de relevancia. No duplica lógica de persistencia:
    delega en `GestorEtiquetas`.
    """

    NOMBRE = "etiquetas_existentes"

    def __init__(self, gestor_etiquetas):
        self.gestor_etiquetas = gestor_etiquetas

    def sugerir(self, elemento):
        return [
            Sugerencia(
                etiqueta,
                "Detectado porque ya se usa en otros elementos del proyecto",
                self.NOMBRE,
                NivelConfianza.BAJA,
            )
            for etiqueta in self.gestor_etiquetas.obtener_todas_las_etiquetas()
        ]


class FuenteReglasLocales(FuenteDeSugerencias):
    """Sugiere etiquetas mediante un conjunto de reglas locales configurables.

    Las reglas combinan tres señales que ya están disponibles sin leer el
    contenido del archivo: su extensión, su nombre y la carpeta que lo
    contiene. Están organizadas como datos (diccionarios), de forma que
    ampliarlas es tan sencillo como añadir una entrada, sin tocar la
    lógica de esta clase ni la de ninguna otra fuente. Al ser heurísticas
    (pueden no aplicar en todos los casos), se marcan con confianza media.
    """

    NOMBRE = "reglas_locales"

    # Regla configurable: extensión -> etiqueta sugerida.
    ETIQUETAS_POR_EXTENSION = {
        ".md": "Markdown",
        ".pdf": "PDF",
        ".doc": "Word",
        ".docx": "Word",
        ".xls": "Excel",
        ".xlsx": "Excel",
        ".ppt": "Presentación",
        ".pptx": "Presentación",
        ".txt": "Texto",
        ".jpg": "Imagen",
        ".jpeg": "Imagen",
        ".png": "Imagen",
        ".gif": "Imagen",
        ".py": "Python",
        ".js": "JavaScript",
        ".json": "Datos",
        ".csv": "Datos",
        ".zip": "Comprimido",
        ".rar": "Comprimido",
    }

    # Regla configurable: fragmento de nombre (en minúsculas) -> etiqueta.
    ETIQUETAS_POR_NOMBRE = {
        "readme": "Documentación",
        "licen": "Licencia",
        "factura": "Facturas",
        "contrato": "Contratos",
        "test": "Pruebas",
        "backup": "Copia de seguridad",
    }

    # Regla configurable: nombre de carpeta contenedora -> etiqueta.
    # Si la carpeta no aparece aquí, se sugiere igualmente su propio
    # nombre como pista de ubicación (ver `sugerir`).
    ETIQUETAS_POR_CARPETA = {
        "backend": "Python",
        "frontend": "Interfaz",
        "docs": "Documentación",
        "facturas": "Facturas",
    }

    def sugerir(self, elemento):
        sugerencias = []
        nombre = elemento.get("nombre", "")
        ruta = elemento.get("ruta", "")

        if not elemento.get("es_carpeta"):
            _, extension = os.path.splitext(nombre)
            extension = extension.lower()
            etiqueta_extension = self.ETIQUETAS_POR_EXTENSION.get(extension)
            if etiqueta_extension:
                sugerencias.append(
                    Sugerencia(
                        etiqueta_extension,
                        f"Detectado por la extensión {extension}",
                        self.NOMBRE,
                        NivelConfianza.MEDIA,
                        criterio=("extension", extension),
                    )
                )

        nombre_normalizado = nombre.lower()
        for fragmento, etiqueta in self.ETIQUETAS_POR_NOMBRE.items():
            if fragmento in nombre_normalizado:
                sugerencias.append(
                    Sugerencia(
                        etiqueta,
                        f"Detectado por el nombre del archivo (contiene «{fragmento}»)",
                        self.NOMBRE,
                        NivelConfianza.MEDIA,
                        criterio=("nombre", fragmento),
                    )
                )

        carpeta_contenedora = os.path.basename(os.path.dirname(ruta))
        if carpeta_contenedora:
            etiqueta_carpeta = self.ETIQUETAS_POR_CARPETA.get(
                carpeta_contenedora.lower()
            )
            if not etiqueta_carpeta:
                # Sin regla específica: el propio nombre de la carpeta
                # sigue siendo una pista útil de ubicación.
                etiqueta_carpeta = carpeta_contenedora

            sugerencias.append(
                Sugerencia(
                    etiqueta_carpeta,
                    f"Detectado porque pertenece a la carpeta {carpeta_contenedora}",
                    self.NOMBRE,
                    NivelConfianza.MEDIA,
                    criterio=("carpeta", carpeta_contenedora),
                )
            )

        return sugerencias


class AnalizadorDeContenido(FuenteDeSugerencias):
    """Reservada para el análisis del contenido de documentos mediante IA.

    Todavía no implementada: este hito solo deja preparado el hueco en la
    arquitectura. `DISPONIBLE = False` hace que
    `MotorSugerenciasClasificacion` la ignore sin romper el resto de
    fuentes.

    Cuando se implemente:
      - `sugerir()` deberá leer/analizar el contenido real del documento
        y devolver `Sugerencia` candidatas —con su propio nivel de
        confianza, calculado por el propio análisis—, nunca asignarlas.
      - Cada `Sugerencia` que produzca deberá marcar
        `tipo_evidencia=TipoEvidencia.INTERPRETACION_IA`, para que la
        interfaz siga distinguiendo con claridad qué procede de hechos
        observables y qué procede de una interpretación de IA.
      - Esa lectura de contenido SOLO podrá ejecutarse tras la
        autorización explícita del usuario para ese documento concreto,
        solicitada por la interfaz antes de invocar a esta fuente
        (KF-000, principio de autorización y análisis de contenido).
      - Bastará con completar `sugerir()` y cambiar `DISPONIBLE = True`;
        ni el motor ni el resto de fuentes necesitan modificarse.
    """

    NOMBRE = "analizador_contenido"
    DISPONIBLE = False

    def sugerir(self, elemento):
        raise NotImplementedError(
            "El Analizador de Contenido todavía no está implementado."
        )


class MotorSugerenciasClasificacion:
    """Combina las sugerencias de varias fuentes en una única lista.

    El motor no sabe nada de cómo genera sugerencias cada fuente: solo
    exige que implementen `sugerir(elemento)`. Añadir, quitar o sustituir
    fuentes —incluida la futura incorporación del `AnalizadorDeContenido`—
    no requiere cambios aquí.

    Cuando varias fuentes proponen la misma etiqueta, se conserva la
    versión con mayor confianza (por ejemplo, una regla aprendida por el
    usuario prevalece sobre una heurística genérica), y el resultado final
    se ordena mostrando primero las sugerencias con más evidencia
    (confianza alta) y dejando las más débiles al final.

    Por defecto, además, se aplica un umbral mínimo de relevancia: las
    sugerencias marcadas `relevante=False` (ciertas pero sin valor real de
    clasificación, como "Archivo") se omiten, para que el panel solo
    muestre sugerencias realmente útiles.
    """

    def __init__(self, fuentes):
        self.fuentes = list(fuentes)

    def sugerir_clasificacion(self, elemento, incluir_poco_relevantes=False):
        """Devuelve una lista de `Sugerencia` combinando todas las fuentes
        disponibles, sin etiquetas duplicadas y ordenada por confianza
        (de mayor a menor) y, a igualdad de confianza, alfabéticamente.

        `incluir_poco_relevantes` permite, si algún día hiciera falta,
        recuperar también las sugerencias por debajo del umbral mínimo de
        relevancia (por defecto se excluyen)."""
        mejores_por_etiqueta = {}

        for fuente in self.fuentes:
            if not getattr(fuente, "DISPONIBLE", True):
                continue

            try:
                candidatas = fuente.sugerir(elemento) or []
            except NotImplementedError:
                continue

            for sugerencia in candidatas:
                etiqueta = (sugerencia.etiqueta or "").strip()
                if not etiqueta:
                    continue
                if not sugerencia.relevante and not incluir_poco_relevantes:
                    continue

                clave = etiqueta.lower()
                actual = mejores_por_etiqueta.get(clave)
                if actual is None or sugerencia.confianza.orden > actual.confianza.orden:
                    mejores_por_etiqueta[clave] = sugerencia

        return sorted(
            mejores_por_etiqueta.values(),
            key=lambda s: (-s.confianza.orden, s.etiqueta.lower()),
        )
