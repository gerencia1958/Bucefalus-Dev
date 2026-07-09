# KF-002 — Modelo Lógico del Conocimiento de KAFU

**Estado:** Aprobado como modelo lógico de referencia. Cualquier ampliación del conjunto de entidades deberá realizarse mediante una revisión explícita de este documento, manteniendo la coherencia del modelo y evitando introducir conceptos especulativos sin una necesidad funcional demostrada.
**Revisión (2026-07-09):** se amplían los atributos de Etiqueta (§1.6) como consecuencia de que KF-003 le reconoce identidad propia. No se añade ninguna entidad nueva; el conjunto sigue siendo nueve.
**Relación con KF-000 y KF-001:** Este documento no sustituye a los anteriores. KF-000 fija los principios; KF-001 fija el modelo de identidad y conocimiento a nivel de arquitectura (Expediente/Documento/Versión/Archivo, historial por eventos, relaciones tipadas, prioridades). KF-002 da un paso más concreto: enumera qué entidades existen, qué información guarda cada una y cómo se conectan entre sí, sin decidir todavía cómo se identifican ni con qué tecnología se implementan.
**Siguiente documento previsto:** KF-003 — Modelo de Identidad, que decidirá qué entidades de este documento tienen identidad propia, cómo se genera esa identidad y cómo migran los datos que ya existen (`tags.json`, `reglas_aprendidas.json`).

---

## 0. Regla de alcance

Este documento describe únicamente el modelo lógico del conocimiento. No define tecnologías de almacenamiento, formatos de persistencia, algoritmos, identificadores, interfaces gráficas ni decisiones de implementación. Cualquier discusión sobre UUID, JSON, SQLite, hashes o código pertenece a KF-003 o a un hito de implementación (H-###), no a este documento.

Una segunda regla, más técnica, para mantener el modelo coherente consigo mismo: cuando la relación entre dos entidades es intrínseca, de cardinalidad fija y no ambigua (por ejemplo, una Versión pertenece exactamente a un Documento), se modela como un **atributo de referencia** de la entidad hija. Cuando el vínculo es flexible, opcional, posiblemente sugerido por una heurística o revisable por el usuario (por ejemplo, que un Documento pertenezca a un Expediente, o que dos Documentos sean probablemente el mismo), se modela como una **Relación** (§10). Esta distinción evita tener dos mecanismos distintos para el mismo propósito.

## 1. Entidades

Nueve entidades cubren todo lo que KAFU conoce hoy (H-021) más lo que KF-001 ya declaró necesario. No se incluye ninguna entidad especulativa (Persona, Proyecto, Tema...); esas quedan fuera de alcance hasta que exista una necesidad concreta y su propio expediente KF.

### 1.1 Expediente

El ámbito de conocimiento más amplio: un proyecto, un asunto, una carpeta de vida. Agrupa Documentos relacionados entre sí y puede contener conocimiento propio que no pertenece a ningún Documento individual (por ejemplo, una nota general sobre el ámbito).

Atributos:
- **nombre** — título del expediente (ej. "Proyecto El Mundo del Furgón").
- **descripción** — texto libre opcional.
- **fecha de apertura**.
- **estado** — activo / cerrado / archivado.

### 1.2 Documento

La entidad permanente. Representa de qué trata algo, independientemente de su contenido exacto en cada momento (definición ya fijada en KF-001 §2).

Atributos:
- **nombre de referencia** — cómo se refiere KAFU al documento conceptualmente; por defecto, el nombre de su Archivo más reciente, pero puede ser corregido por el usuario sin que eso constituya un nuevo documento.
- **tipo de contenido** — a qué clase de cosa se refiere (texto, hoja de cálculo, imagen, presentación...); informativo, no determina comportamiento por sí mismo.
- **estado** — Activo / Archivado / Eliminado / Perdido / Desconocido (fijado en KF-001 §5).
- **prioridad personal** — P1–P4 (KF-001 §6).
- **prioridad del sistema** — S1–S4 (KF-001 §6).
- **fecha de incorporación** — cuándo pasó a formar parte del conocimiento de KAFU.

### 1.3 Carpeta

Un contenedor del sistema de archivos. Se modela como entidad propia, distinta de Documento, porque su "contenido" no es un texto o archivo versionable: es el conjunto de elementos que agrupa, que cambia constantemente. Una Carpeta puede tener Eventos, Relaciones y Etiquetas igual que un Documento, pero no tiene Versión ni Archivo por debajo.

Atributos:
- **nombre de referencia**.
- **estado** — Activo / Archivado / Eliminado / Perdido / Desconocido (mismo conjunto que Documento, por coherencia).
- **fecha de incorporación**.

### 1.4 Versión

Un estado concreto del contenido de un Documento en el tiempo (KF-001 §2). Cada Versión pertenece exactamente a un Documento (referencia estructural, no Relación).

Atributos:
- **documento** — referencia al Documento al que pertenece.
- **número de versión** — orden dentro de la vida del documento (1, 2, 3...); de uso interno/legible, no es el identificador permanente (eso lo decide KF-003).
- **huella de contenido** — la propiedad que hace que dos Archivos se reconozcan como la misma Versión; el mecanismo concreto (hash, algoritmo) es decisión de KF-003, aquí solo se declara que la Versión tiene esta propiedad.
- **fecha de creación de esta versión** — cuándo se detectó por primera vez este contenido.

### 1.5 Archivo

Una copia física de una Versión en una ubicación concreta del disco (KF-001 §2). Cada Archivo pertenece exactamente a una Versión (referencia estructural).

Atributos:
- **versión** — referencia a la Versión que representa.
- **ruta conocida** — dónde se encontró.
- **nombre de archivo** — el nombre literal en el sistema de archivos (puede diferir del nombre de referencia del Documento).
- **última vez visto** — cuándo KAFU comprobó por última vez que este archivo existía en esa ruta.
- **accesible actualmente** — sí/no, según la última comprobación.

### 1.6 Etiqueta

Un concepto de clasificación, ya existente en KAFU desde H-019. Se formaliza aquí como entidad de pleno derecho — no como una cadena de texto suelta — para que participe del mismo modelo genérico que el resto: se le puede aplicar a Documentos o Carpetas mediante una Relación (§10). Su nombre visible puede evolucionar con el tiempo sin perder su identidad ni romper las relaciones ya establecidas (identidad propia, no por valor — ver KF-003 §1).

Atributos:
- **nombre** — el texto visible de la etiqueta hoy; puede corregirse sin que eso cree una etiqueta distinta.
- **descripción** — texto libre opcional.
- **fecha de creación**.
- **estado** — activa / inactiva (mismo principio que KF-001 §5: retirar una etiqueta cambia su estado, no borra su ficha ni las relaciones que ya la usan).
- **sinónimos** — otros nombres por los que se ha conocido o se conoce esta etiqueta.
- **observaciones** — notas libres.

### 1.7 Regla

Una regla de clasificación aprendida del usuario, ya existente en KAFU desde H-020 (`reglas_aprendidas.json`). No se relaciona con un Documento concreto: se relaciona con un criterio (tipo y valor) que, cuando coincide, sugiere una Etiqueta.

Atributos:
- **tipo de criterio** — por ejemplo, extensión o carpeta contenedora.
- **valor del criterio** — por ejemplo, `.pdf` o `Facturas`.
- **etiqueta sugerida** — a qué Etiqueta apunta la regla.
- **fecha de aprendizaje**.

### 1.8 Evento

Un hecho ya ocurrido sobre cualquier entidad con historial (Documento, Carpeta, Expediente...). Nunca se edita ni se borra una vez escrito (KF-001 §4). Se generaliza aquí a cualquier entidad, no solo a Documento como sugería la redacción original de KF-001, porque el mecanismo es idéntico en todos los casos y evita construirlo dos veces.

Atributos:
- **entidad afectada** — a qué entidad, y de qué tipo, se refiere este evento.
- **tipo de evento** — creado, version_detectada, movido, renombrado, archivado, eliminado, recuperado, purgado, etiqueta_añadida, clasificacion_sugerida, clasificacion_aceptada, autorizacion_concedida, entre otros que puedan añadirse sin romper el modelo.
- **fecha y hora**.
- **origen** — quién lo generó: el usuario, una regla del sistema, o en el futuro un análisis autorizado por IA.
- **datos del evento** — información específica de ese tipo de evento (por ejemplo, el nombre anterior y el nuevo en un evento `renombrado`).

### 1.9 Relación

El vínculo tipado entre dos entidades cualesquiera, tal y como lo define KF-001 §7. Es el mecanismo único para toda conexión que no sea estructural intrínseca (ver regla de alcance, más arriba).

Atributos:
- **origen** — entidad de partida.
- **destino** — entidad de llegada.
- **tipo de relación** — ver catálogo inicial en §10.
- **confianza** — qué tan segura es la relación (alta / media / baja), relevante cuando la propone una heurística.
- **motivo** — explicación objetiva de por qué se propone o se estableció.
- **origen de la relación** — usuario, regla del sistema, o en el futuro IA.
- **estado** — propuesta / confirmada / descartada. Ninguna relación sugerida por una heurística pasa a "confirmada" sin una acción explícita del usuario (KF-001 §7 y §8).
- **fecha**.

## 2. Resumen visual de la estructura

```
Expediente ──(contiene, Relación)──> Documento
                                        │
                                        ├─ tiene (estructural) ─> Versión ──> Archivo (uno o varios)
                                        │
                                        ├─(etiquetado_como, Relación)──> Etiqueta
                                        │
                                        └─ acumula ─> Evento (historial, solo adición)

Carpeta ──(etiquetado_como, Relación)──> Etiqueta
Carpeta ──acumula──> Evento

Regla ──(sugiere)──> Etiqueta            [no vinculada a un Documento concreto; se activa por criterio]

Documento <──(posible_duplicado_de / es_version_de / relacionado_con, Relación)──> Documento
```

## 10. Catálogo inicial de tipos de Relación

No es una lista cerrada — nuevos tipos de relación se añaden sin modificar el modelo, exactamente igual que las categorías del índice en H-021. Los que ya son necesarios para cubrir lo descrito en KF-001 y en el código existente:

- **contiene** — Expediente → Documento (o Carpeta).
- **etiquetado_como** — Documento o Carpeta → Etiqueta.
- **es_version_de** — Documento → Documento, cuando una heurística sugiere que dos documentos distintos son en realidad versiones del mismo (KF-001 §8, Nivel 2). Distinta de la referencia estructural Versión→Documento: aquí se trata de una sugerencia entre dos entidades Documento que hoy se consideran independientes.
- **posible_duplicado_de** — Documento → Documento, sugerida por similitud de contenido (KF-001 §8, Nivel 3, futuro).
- **relacionado_con** — vínculo genérico entre dos Documentos que el usuario o una heurística consideran relevantes entre sí, sin implicar versión ni duplicado.

## 11. Qué no resuelve este documento

No decide cómo se genera ni se almacena la identidad de ninguna entidad — cada una de las nueve puede tener o no un identificador permanente, y de qué tipo, según se decida en KF-003. No decide el mecanismo de la huella de contenido de Versión (hash concreto, algoritmo). No decide formato de persistencia (JSON, SQLite u otro). No describe pantallas ni interacción de usuario. No implementa IA ni análisis de contenido. Todo eso corresponde a KF-003 y a los hitos de implementación que se apoyen en este modelo.

## 12. Observaciones abiertas (no bloqueantes)

Dos preguntas quedan anotadas para una futura revisión, sin que ninguna de las dos invalide el modelo actual ni requiera acción ahora:

- **Archivo y el atributo "accesible actualmente".** Podría no ser un atributo permanente de Archivo, sino el resultado de la última comprobación — es decir, algo más cercano a un Evento que a una propiedad estable. Se deja anotado para revisar cuando se implemente el historial (KF-003 o un hito posterior).
- **Alcance conceptual de Carpeta.** Está justificada como entidad, pero queda abierta la pregunta de si KAFU debe representar carpetas como concepto (con significado propio) o únicamente como contenedores de archivos. La respuesta dependerá de cómo evolucione el sistema; no se resuelve aquí.
