"""Índice de Conocimiento de KAFU (H-021).

KAFU no busca sobre el sistema de archivos: busca sobre lo que ya
conoce. Este módulo mantiene, en memoria, un índice local con la
información que KAFU ha ido observando y acumulando —nombres de
elementos, rutas, tipo, etiquetas y reglas aprendidas—, de forma que cada
búsqueda del usuario se resuelve consultando este índice y nunca
recorriendo el disco.

Coherente con KF-000 — Principios Fundacionales de KAFU: el índice vive
enteramente en el equipo del usuario, se construye únicamente a partir de
información que KAFU ya tenía (nada nuevo se lee ni se analiza para
construirlo) y refleja el principio de conocimiento acumulativo: crece
con el uso —cada carpeta que el usuario explora enriquece el índice—, en
lugar de reconstruirse desde cero en cada consulta.

Arquitectura pensada para escalar sin rediseñarse: cada categoría de
resultado (Documentos, Carpetas, Etiquetas, Reglas, Expedientes...) se
genera a partir de una fuente de datos independiente, con su propio
método `_entradas_de_...`. Añadir una categoría futura —conceptos,
relaciones, resúmenes o resultados de un análisis por IA— consiste en
añadir un método de ese tipo y registrarlo en `_generadores_de_categorias`;
no requiere tocar el resto del índice, la búsqueda ni la interfaz.
"""

import os
from dataclasses import dataclass
from typing import Optional

CATEGORIA_DOCUMENTOS = "Documentos"
CATEGORIA_CARPETAS = "Carpetas"
CATEGORIA_ETIQUETAS = "Etiquetas"
CATEGORIA_REGLAS = "Reglas"
CATEGORIA_EXPEDIENTES = "Expedientes"


@dataclass(frozen=True)
class EntradaIndice:
    """Un resultado del índice: lo mínimo que hace falta para mostrarlo.

    `elemento`, cuando existe, es el diccionario habitual de KAFU
    (`{"nombre", "ruta", "es_carpeta"}`) y permite reutilizar la lógica ya
    existente de la interfaz —por ejemplo, mostrar su información en el
    panel "Información destacada"— sin duplicarla aquí. Las entradas que
    no representan un elemento concreto (una etiqueta, una regla) lo
    dejan en `None`.
    """

    categoria: str
    titulo: str
    subtitulo: str
    texto_busqueda: str
    elemento: Optional[dict] = None


class IndiceConocimiento:
    """Índice local de lo que KAFU conoce, listo para búsquedas rápidas.

    No accede al disco al buscar. Los "Documentos" y "Carpetas" indexados
    son los que KAFU ha ido observando al navegar (ver
    `registrar_elementos`, pensado para llamarse cada vez que el
    explorador muestra el contenido de una carpeta); las "Etiquetas",
    "Reglas" y "Expedientes" se derivan, en memoria, de `GestorEtiquetas`
    y `GestorReglasAprendidas`, que a su vez ya mantienen sus datos
    cargados en memoria tras leerlos una sola vez de disco. Ninguna
    consulta de búsqueda vuelve a tocar el disco.
    """

    def __init__(self, gestor_etiquetas, gestor_reglas_aprendidas):
        self.gestor_etiquetas = gestor_etiquetas
        self.gestor_reglas_aprendidas = gestor_reglas_aprendidas
        # ruta -> {"nombre", "ruta", "es_carpeta"}; crece con el uso.
        self._elementos_vistos = {}

    # ------------------------------------------------------------------
    # Construcción / acumulación del índice
    # ------------------------------------------------------------------
    def registrar_elementos(self, elementos):
        """Incorpora al índice los elementos que el explorador acaba de
        mostrar.

        No lee nada del disco por sí mismo: recibe los elementos que
        `explorer.cargar_explorador` ya cargó para pintar el Listbox. Es
        la única vía por la que el índice se entera de qué archivos y
        carpetas existen; de ahí que crezca con la navegación en lugar de
        recorrer el disco en cada búsqueda.
        """
        for elemento in elementos:
            ruta = elemento.get("ruta")
            if not ruta:
                continue
            self._elementos_vistos[ruta] = {
                "nombre": elemento.get("nombre", ""),
                "ruta": ruta,
                "es_carpeta": bool(elemento.get("es_carpeta")),
            }

    # ------------------------------------------------------------------
    # Búsqueda
    # ------------------------------------------------------------------
    def buscar(self, consulta, limite_por_categoria=10):
        """Devuelve un diccionario `{categoria: [EntradaIndice, ...]}`
        con las coincidencias de `consulta`, incluyendo solo categorías
        con resultados, en el orden en que se generan las categorías.

        No recorre el disco: consulta exclusivamente las estructuras que
        el índice ya mantiene en memoria (elementos vistos, etiquetas y
        reglas aprendidas).
        """
        consulta_normalizada = (consulta or "").strip().lower()
        if not consulta_normalizada:
            return {}

        resultados = {}
        for categoria, generador in self._generadores_de_categorias():
            coincidencias = [
                entrada
                for entrada in generador()
                if consulta_normalizada in entrada.texto_busqueda
            ]
            coincidencias.sort(key=lambda entrada: entrada.titulo.lower())
            if coincidencias:
                resultados[categoria] = coincidencias[:limite_por_categoria]

        return resultados

    def _generadores_de_categorias(self):
        """Lista de `(categoria, función_que_genera_entradas)`.

        Añadir una categoría nueva —incluida una futura fuente basada en
        IA (conceptos, relaciones, resúmenes)— consiste en añadir una
        entrada aquí; el resto de la búsqueda no cambia.
        """
        return [
            (CATEGORIA_DOCUMENTOS, self._entradas_de_documentos),
            (CATEGORIA_CARPETAS, self._entradas_de_carpetas),
            (CATEGORIA_ETIQUETAS, self._entradas_de_etiquetas),
            (CATEGORIA_REGLAS, self._entradas_de_reglas),
            (CATEGORIA_EXPEDIENTES, self._entradas_de_expedientes),
        ]

    # ------------------------------------------------------------------
    # Generadores de entradas por categoría
    # ------------------------------------------------------------------
    def _entradas_de_documentos(self):
        for elemento in self._elementos_vistos.values():
            if elemento["es_carpeta"]:
                continue
            yield self._entrada_desde_elemento(CATEGORIA_DOCUMENTOS, elemento)

    def _entradas_de_carpetas(self):
        for elemento in self._elementos_vistos.values():
            if not elemento["es_carpeta"]:
                continue
            yield self._entrada_desde_elemento(CATEGORIA_CARPETAS, elemento)

    def _entrada_desde_elemento(self, categoria, elemento):
        etiquetas = self.gestor_etiquetas.obtener_etiquetas(elemento["ruta"])
        subtitulo = elemento["ruta"]
        if etiquetas:
            subtitulo += "  ·  " + ", ".join(etiquetas)

        texto_busqueda = " ".join(
            [elemento["nombre"], elemento["ruta"], *etiquetas]
        ).lower()

        return EntradaIndice(
            categoria=categoria,
            titulo=elemento["nombre"],
            subtitulo=subtitulo,
            texto_busqueda=texto_busqueda,
            elemento=elemento,
        )

    def _entradas_de_etiquetas(self):
        for etiqueta in self.gestor_etiquetas.obtener_todas_las_etiquetas():
            yield EntradaIndice(
                categoria=CATEGORIA_ETIQUETAS,
                titulo=etiqueta,
                subtitulo="Etiqueta",
                texto_busqueda=etiqueta.lower(),
            )

    def _entradas_de_reglas(self):
        for regla in self.gestor_reglas_aprendidas.obtener_todas_las_reglas():
            titulo = (
                f"{regla['tipo_criterio']} = {regla['valor_criterio']} "
                f"→ {regla['etiqueta']}"
            )
            yield EntradaIndice(
                categoria=CATEGORIA_REGLAS,
                titulo=titulo,
                subtitulo="Regla aprendida",
                texto_busqueda=titulo.lower(),
            )

    def _entradas_de_expedientes(self):
        for ruta, etiquetas in self.gestor_etiquetas.obtener_todos_los_elementos_etiquetados():
            nombre = os.path.basename(os.path.normpath(ruta)) or ruta
            subtitulo = ", ".join(etiquetas)
            texto_busqueda = " ".join([nombre, ruta, *etiquetas]).lower()

            yield EntradaIndice(
                categoria=CATEGORIA_EXPEDIENTES,
                titulo=nombre,
                subtitulo=subtitulo,
                texto_busqueda=texto_busqueda,
                # Solo se puede reutilizar el panel de información si el
                # elemento ya fue visto por el explorador en esta sesión.
                elemento=self._elementos_vistos.get(ruta),
            )
