# KF-001 — Modelo de Identidad y Conocimiento de KAFU

**Estado:** Congelado como referencia para el desarrollo — vigente mientras no se sustituya explícitamente por otro documento de igual rango.
**Relación con KF-000:** Este documento no sustituye a *KF-000 — Principios Fundacionales de KAFU*; lo desarrolla. Da forma concreta al "Expediente de Conocimiento" que allí se describía en términos de principios, y fija el modelo de datos que los próximos hitos de implementación deberán respetar.
**Relación con H-021:** El Índice de Conocimiento implementado en H-021 no queda invalidado por este documento. Su forma acumulativa (crece según el usuario navega) sigue siendo válida y es exactamente el punto de partida sobre el que se apoya el modelo descrito aquí; lo que cambia es que, además, podrá construirse de una vez sobre un repositorio principal cuando este exista.

---

## 1. Objetivo de este documento

Fijar, antes de que más código dependa de ello, el modelo de entidades e identidad sobre el que se construirá el conocimiento de KAFU. Es mucho más barato discutir y corregir un modelo de datos ahora que rediseñarlo cuando ya existan módulos que asuman su forma actual.

Este documento no describe pantallas, interacción de usuario, ni implementación concreta. Describe entidades, identidad, historial y relaciones: el esqueleto sobre el que se apoyará todo lo demás.

## 2. Las cuatro capas: Expediente, Documento, Versión, Archivo

KAFU distingue cuatro niveles, cada uno resolviendo una ambigüedad distinta:

- **Expediente** — el ámbito de conocimiento más amplio: un proyecto, un asunto, una carpeta de vida. Agrupa uno o más Documentos relacionados entre sí, junto con todo lo que KAFU sabe sobre ese ámbito que no pertenece a un único documento.
- **Documento** — la entidad permanente. Representa *de qué trata* algo, independientemente de su contenido exacto en un momento dado. Sobrevive a que cambie su nombre, su ubicación o su contenido.
- **Versión** — un estado concreto del contenido de un Documento en el tiempo, identificado por su huella de contenido (hash). Un Documento tiene una o más Versiones a lo largo de su vida.
- **Archivo físico** — una copia concreta de una Versión en una ubicación del disco. Una misma Versión puede tener varios Archivos (mismo contenido, distintas rutas: disco local, iCloud, NAS, copia de seguridad, memoria USB...).

Ejemplo:

```
Expediente        "Proyecto El Mundo del Furgón"
  └─ Documento     "Guía del Tacógrafo"
       └─ Versión  5
            ├─ Archivo   /Documentos/Guia.pdf
            └─ Archivo   /iCloud/Guia.pdf
```

El archivo físico es, en este modelo, una propiedad del documento — no lo representa. El documento sigue siendo el mismo aunque uno de sus archivos desaparezca, se mueva o se renombre.

## 3. Identidad permanente

- Toda entidad del sistema (Expediente, Documento y, en el futuro, cualquier otro tipo de entidad — Persona, Proyecto, Concepto...) recibe un identificador interno estable, independiente del nombre, la ruta, la fecha de creación o cualquier otro atributo que pueda cambiar.
- El usuario no necesita ver ni manejar ese identificador interno en el uso normal de KAFU. En pantalla, KAFU muestra siempre un identificador legible y estable (por ejemplo, `DOC-000184`), que es lo único con lo que el usuario interactúa a diario. El identificador interno queda reservado para depuración o soporte, no para el trabajo cotidiano.
- La tecnología concreta del identificador interno es una decisión de implementación, no de arquitectura: este documento solo fija que debe existir, ser estable de por vida y no derivarse nunca del nombre, la ruta, la fecha ni el contenido. La elección exacta (UUID u otra) se resuelve cuando se implemente, no aquí.
- El hash de contenido (por ejemplo, SHA-256) **no es identidad**: identifica una Versión, nunca un Documento. Un Documento puede acumular muchas Versiones con hashes distintos y seguir siendo el mismo Documento.

## 4. Historial mediante eventos

- Cada Documento acumula un registro de eventos de solo adición: un evento, una vez escrito, no se edita ni se borra.
- Tipos de evento mínimos: `creado`, `version_detectada`, `movido`, `renombrado`, `archivado`, `eliminado`, `recuperado`, `purgado`; además de los que ya existen conceptualmente en KAFU — `etiqueta_añadida`, `clasificacion_sugerida`, `clasificacion_aceptada`, `autorizacion_concedida`, entre otros.
- Cada evento registra qué ocurrió, cuándo y quién lo originó (el usuario, una regla del sistema o, en el futuro, un análisis autorizado por IA).
- El estado "actual" de un Documento (nombre, ruta, estado, prioridades) es una vista calculada a partir de sus eventos, no una segunda fuente de verdad independiente que pueda desincronizarse. Por eficiencia, esa vista puede mantenerse cacheada y actualizarse de forma incremental con cada evento nuevo, pero el registro de eventos sigue siendo siempre la referencia definitiva.

## 5. Estados de un Documento

Un Documento puede estar: **Activo**, **Archivado**, **Eliminado**, **Perdido** o **Desconocido**.

Eliminar un Documento en KAFU nunca borra su ficha: cambia su estado. La información permanece disponible durante al menos un año tras la eliminación. Incluso tras una purga definitiva sobrevive un registro histórico mínimo — identificador legible, nombre, fecha de eliminación, motivo, quién la solicitó, fecha de purga — de forma que la trazabilidad del sistema nunca desaparece del todo.

## 6. Prioridades: dos dimensiones independientes

- **Prioridad Personal** (P1–P4): importancia para el usuario.
- **Prioridad del Sistema** (S1–S4): importancia para el funcionamiento de KAFU.

Un Documento puede tener cualquier combinación — un pasaporte puede ser P1/S4; una base de datos interna de KAFU puede ser P4/S1. El índice y el buscador podrán ordenar por cualquiera de las dos dimensiones o por su combinación.

## 7. Relaciones tipadas: la semilla del grafo de conocimiento

Cualquier vínculo entre dos entidades del sistema —que una Versión sea una revisión de la anterior, que dos Documentos sean probablemente duplicados o, en el futuro, que una Persona participe en un Proyecto— se modela con una única estructura genérica:

```
origen · destino · tipo_de_relación · confianza · motivo · quién_la_propuso · fecha · estado
```

No existen mecanismos aparte para "versiones" y para "relaciones": una nueva versión es, sencillamente, una relación de tipo `es_version_de` entre dos Versiones del mismo Documento. Esto evita construir dos sistemas paralelos y deja el terreno preparado para el grafo de conocimiento sin ningún cambio de modelo el día que se incorporen más tipos de entidades.

Ninguna relación sugerida por una heurística (mismo hash, mismo nombre, similitud calculada por IA) se confirma sola: se propone con su motivo y su nivel de confianza, igual que las sugerencias de clasificación ya implementadas en H-020, y es siempre el usuario quien decide.

## 8. Detección de duplicados y versiones: niveles de evidencia

- **Nivel 1 — Hash idéntico:** mismo contenido exacto. Se agrupan como la misma Versión, con varios Archivos conocidos en distintas ubicaciones.
- **Nivel 2 — Mismo nombre, hash distinto:** sugiere una posible nueva Versión del mismo Documento. Se propone como relación `es_version_de` pendiente de confirmación.
- **Nivel 3 — Similitud de contenido** (futuro, mediante IA autorizada): sugiere una posible relación entre Documentos distintos, con un porcentaje de confianza. Igual que el Nivel 2, nunca se aplica sin que el usuario lo confirme.

KAFU no elimina ni fusiona duplicados automáticamente en ningún nivel: únicamente informa y propone.

## 9. El Índice de Conocimiento como núcleo, no el explorador

- **Repositorio principal:** el usuario elige una carpeta raíz; a partir de ahí KAFU construye su universo de conocimiento. Esta es una decisión de producto, no de código: mientras no exista esa raíz configurada, el índice sigue funcionando de forma acumulativa según el usuario navega, tal y como quedó implementado en H-021.
- Una vez exista un repositorio principal, el índice podrá construirse sobre él al iniciar KAFU, y mantenerse actualizado de tres formas: al arrancar la aplicación, mediante un botón "Actualizar índice", y, cuando sea técnicamente viable sin depender de herramientas externas a la biblioteca estándar de Python, detectando cambios de forma periódica.
- El explorador de carpetas deja de ser la fuente de la verdad: pasa a ser una forma de navegar sobre lo que el índice ya conoce, no el origen de ese conocimiento.

## 10. Persistencia: JSON como punto de partida, SQLite como horizonte

Mientras el volumen de datos sea pequeño, JSON —como ya usa KAFU en `user_data/`— es suficiente y más simple de inspeccionar. Cuando el número de eventos, versiones y relaciones lo justifique, la migración natural es `sqlite3`: biblioteca estándar de Python, un único archivo local, sin dependencias externas, con consultas indexadas reales.

Este documento no fija cuándo ocurre esa transición, solo establece que el modelo de datos —identidad estable, eventos de solo adición, relaciones tipadas— debe diseñarse desde ahora de forma que esa migración sea un cambio de almacenamiento, no un rediseño.

## 11. Qué no resuelve este documento

No describe pantallas ni interacción de usuario. No implementa todavía IA, similitud de contenido ni sincronización entre equipos. No fija la tecnología exacta del identificador interno. Todo eso corresponde a los hitos de implementación que se apoyen en este modelo, no a esta especificación.

## 12. Síntesis para referencia rápida

- Identidad permanente para toda entidad del sistema, oculta al usuario tras un identificador legible.
- Separación clara entre Expediente, Documento, Versión y Archivo.
- Historial basado en eventos de solo adición; el estado actual se calcula a partir de ellos.
- Índice de Conocimiento como núcleo del sistema, independiente del explorador de carpetas.
- Relaciones tipadas entre cualquier entidad, siempre propuestas y nunca confirmadas sin el usuario.
- Prioridad Personal y Prioridad del Sistema como dimensiones independientes.
- Detección de duplicados y versiones mediante niveles de evidencia crecientes (hash, nombre, similitud), nunca con fusión automática.
- Persistencia en JSON mientras sea suficiente, con transición planificada a SQLite.
- Evolución natural hacia un grafo de conocimiento sin necesidad de rediseñar el modelo de datos.
