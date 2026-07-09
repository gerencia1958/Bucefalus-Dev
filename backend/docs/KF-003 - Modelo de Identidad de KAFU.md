# KF-003 — Modelo de Identidad de KAFU

**Estado:** Aprobado como modelo de identidad de referencia. Cualquier cambio deberá realizarse mediante una revisión explícita de este documento.
**Relación con KF-001 y KF-002:** KF-001 estableció que debe existir una identidad permanente, independiente del nombre, la ruta o el contenido, oculta al usuario tras un identificador legible (§3). KF-002 definió las nueve entidades del modelo lógico sin decidir cuáles de ellas tienen identidad propia ni con qué tecnología. Este documento cierra esa decisión: para cada entidad de KF-002, fija si tiene identidad, de qué tipo, y con qué mecanismo concreto se genera.
**Siguiente paso previsto:** H-022 — primera implementación, que se apoyará en este documento junto con KF-002 sin necesidad de reinterpretar ninguno de los dos.
**Revisión (2026-07-09):** Etiqueta pasa del patrón "identidad por valor" al patrón "identidad propia y visible" (§1, §2, §3), con un formato de código propio por familia. Motivo: el nombre visible de una etiqueta puede evolucionar con el uso (ej. "Texto (.doc)" → "Documento Microsoft Word (.doc)") sin que deba perderse su identidad ni romperse las relaciones que ya la usan — el mismo argumento que ya aplicaba a Documento. Consecuencia en KF-002 §1.6: sus atributos se amplían.

---

## 0. Regla de alcance

Este documento decide identidad: qué entidades la tienen, de qué tipo, y con qué mecanismo se genera. No decide formato de persistencia (JSON, SQLite, estructura de tablas o archivos), ni el algoritmo exacto de la huella de contenido de Versión (por ejemplo, qué función de hash usar), ni interfaces gráficas. Esas decisiones, al ser de implementación, corresponden a H-022.

## 1. Cuatro patrones de identidad

No todas las entidades de KF-002 necesitan el mismo tipo de identidad. Forzarlas a todas al mismo mecanismo habría sido más simple de escribir, pero menos fiel a lo que cada una realmente es. Se distinguen cuatro patrones:

**A. Identidad propia y visible** — la entidad tiene un identificador permanente, y además el usuario la nombra o la busca por él en el uso normal de KAFU.
→ Expediente, Documento, Carpeta, Etiqueta.

**B. Identidad propia, de uso interno** — tiene un identificador permanente, pero el usuario nunca necesita verlo ni escribirlo: se referencia siempre a través de la entidad a la que pertenece (por ejemplo, "el evento de ayer sobre DOC-000184").
→ Evento, Relación.

**C. Identidad derivada** — no tiene sentido fuera del contexto de su entidad padre; su identidad se compone de esa referencia más un rasgo propio, no de un identificador independiente.
→ Versión (documento al que pertenece + huella de contenido), Archivo (versión a la que pertenece + ruta).

**D. Identidad por valor** — el propio contenido de la entidad es su identidad; dos entidades con el mismo valor son, por definición, la misma entidad, no dos duplicadas.
→ Regla (la combinación de tipo de criterio, valor de criterio y etiqueta).

Esta última categoría no es una decisión nueva para Regla: es una formalización de cómo ya se comporta `reglas_aprendidas.json` hoy — `GestorReglasAprendidas.aprender_regla` ya evita duplicados comparando exactamente esos tres valores, no un identificador aparte. Etiqueta, en cambio, no encaja aquí: su nombre visible puede evolucionar (crecimiento natural de la actividad a la que se refiere, ej. "Texto .doc" → "Documento Microsoft Word (.doc)"), y esa evolución no debe romper su identidad ni las relaciones que ya la usan. La regla general para decidir entre los patrones C/D y A queda así: si una entidad puede cambiar de nombre y conviene conservar su historia, tiene identidad propia (A); si es un valor estable que no tiene sentido "renombrar" — como una Regla, o el número de una Versión —, se identifica por su propio valor o por su posición derivada (C/D).

## 2. Identificador interno

Aplica a los patrones A, B y C (toda entidad con identidad propia o derivada necesita, en algún momento, un identificador estable con el que referenciarla desde otra entidad — por ejemplo, para que una Relación apunte a un Documento).

- **Mecanismo:** UUID versión 4, generado con la biblioteca estándar de Python (`uuid.uuid4()`). No requiere coordinación entre procesos, no depende de hardware ni de reloj, y no introduce ninguna dependencia externa a KAFU.
- Se genera una única vez, en el momento de creación de la entidad, y no cambia nunca durante su vida.
- No se deriva del nombre, la ruta, la fecha ni el contenido — tal como exige KF-001 §3.
- Al ser aleatorio, un UUID4 no conserva orden cronológico. Esto no es un problema: KAFU ya registra una fecha propia en cada entidad relevante (fecha de apertura, fecha de incorporación, fecha del evento...), y es esa fecha —no el identificador— la que se usa para ordenar. El identificador solo identifica; no ordena.
- Las entidades de identidad derivada (Versión, Archivo) también reciben su propio UUID4 interno, para poder ser referenciadas directamente por una Relación o un Evento sin tener que repetir en cada caso la referencia compuesta a su entidad padre. Lo que las hace "derivadas" no es la ausencia de identificador, sino que no tienen sentido de forma autónoma: una Versión sin Documento no es nada.
- Las entidades de identidad por valor (Regla) no reciben UUID interno: no lo necesitan, porque su propio contenido ya cumple esa función sin ambigüedad.

## 3. Identificador visible

Aplica únicamente al patrón A — las cuatro entidades que el usuario nombra, busca o referencia directamente. No todas comparten el mismo formato: Expediente, Documento y Carpeta usan un correlativo global por tipo; Etiqueta usa un correlativo por familia, porque en su caso el propio código gana en utilidad si agrupa etiquetas afines.

- **Formato general — Expediente, Documento, Carpeta:** `PREFIJO-NNNNNN`, con el número asignado de forma correlativa dentro de cada tipo, empezando en 1.
  - Expediente → `EXP-000001`, `EXP-000002`...
  - Documento → `DOC-000001`, `DOC-000002`...
  - Carpeta → `CAR-000001`, `CAR-000002`...
- **Formato particular — Etiqueta:** `FAMILIA` + tres dígitos, ej. `T001`, `T002`. La familia es un código corto que el propio usuario indica libremente al crear la etiqueta (por ejemplo, "T" para una familia de etiquetas relacionadas con texto); no proviene de un catálogo cerrado ni se infiere automáticamente. El número es correlativo únicamente dentro de esa familia, no a nivel global. El código completo se fija en el momento de creación y no cambia nunca, aunque el atributo `nombre` de la etiqueta se corrija más adelante — es precisamente el problema que motiva este patrón (§1).
- En todos los casos: se asigna una sola vez, en el momento de creación, y no se reutiliza jamás — ni siquiera si la entidad se elimina/desactiva o se purga (coherente con KF-001 §5 y, para Etiqueta, con su atributo `estado` en KF-002 §1.6).
- Es el único identificador con el que el usuario interactúa en el uso diario. El UUID interno queda reservado para depuración o soporte, tal como ya fijaba KF-001 §3.
- Versión y Archivo no reciben identificador visible propio: se referencian en el contexto de su Documento — "la versión 5 de DOC-000184" —, usando el número de versión que KF-002 §1.4 ya definía como legible dentro de ese contexto, no un identificador global aparte.
- Evento y Relación tampoco reciben identificador visible: no son algo que el usuario busque por sí solo, sino algo que aparece siempre colgado de la entidad a la que pertenecen.

## 4. Migración de los datos existentes

Los dos únicos archivos con datos reales del usuario hoy son `tags.json` y `reglas_aprendidas.json`. No existe todavía ningún Documento, Carpeta, Versión, Archivo o Expediente persistido — el índice actual (H-021) vive en memoria y se reconstruye en cada sesión —, así que no hay nada que migrar para esas entidades: se crearán ya con este modelo cuando H-022 las implemente.

- **`reglas_aprendidas.json`** migra sin ninguna transformación. Cada regla ya es, por sí misma, una entidad Regla completa con identidad por valor (§1, patrón D): no referencia ninguna ruta ni depende de ningún Documento concreto, así que no hay nada que reapuntar.
- **`tags.json`** tiene dos partes, y ambas requieren un paso de migración activo — a diferencia de lo que valdría si Etiqueta hubiera mantenido identidad por valor:
  - Cada nombre de etiqueta único debe convertirse en una entidad Etiqueta completa: UUID interno, código visible (familia + número) y los atributos nuevos de KF-002 §1.6. Como la familia la elige libremente el usuario en el momento de creación (§3), no hay forma de inferirla automáticamente para las etiquetas que ya existen — la migración deberá pedir al usuario, una única vez, que asigne una familia a cada etiqueta ya existente. A partir de ese momento, cada etiqueta nueva la pide en el momento de crearse, como cualquier otra.
  - Las asignaciones (qué ruta tiene qué etiquetas) migran después: hoy están indexadas por ruta, pero en el nuevo modelo el vínculo es una Relación `etiquetado_como` (KF-002 §10) entre un Documento o Carpeta y una Etiqueta, ambos identificados por su UUID, no por ruta ni por nombre. La migración debe, para cada ruta que aparezca en `tags.json`, crear (o localizar, si ya existe) el Documento o Carpeta correspondiente, y crear la Relación `etiquetado_como` apuntando al identificador de la Etiqueta ya migrada en el paso anterior. La ruta y el nombre de etiqueta se usan solo como claves de emparejamiento durante la migración, nunca como identidad permanente del resultado.
- Ninguna migración requiere inventar ni adivinar identificadores: los visibles se asignan correlativamente en el momento en que cada Documento o Carpeta se crea por primera vez durante el propio proceso de migración.

## 5. Qué no resuelve este documento

No decide el formato de persistencia (si el contador de identificadores visibles vive en un archivo, en una tabla o en otro sitio). No decide el algoritmo exacto de la huella de contenido de Versión — solo que existe (KF-002 §1.4) y que no es identidad (KF-001 §3). No decide cómo ni cuándo se ejecuta la migración descrita en §4, solo su lógica. No describe pantallas ni interacción de usuario. Todo eso corresponde a H-022.

## 6. Síntesis para referencia rápida

- Cuatro patrones de identidad, no uno solo: propia-visible (Expediente, Documento, Carpeta, Etiqueta), propia-interna (Evento, Relación), derivada (Versión, Archivo), por valor (Regla).
- Regla general para elegir patrón: si el nombre visible puede evolucionar y conviene conservar su historia, identidad propia (A); si es un valor estable que no se "renombra", identidad por valor o derivada (C/D).
- Identificador interno: UUID4 de la biblioteca estándar, inmutable, no derivado de ningún atributo, no usado para ordenar.
- Identificador visible: correlativo por tipo (`PREFIJO-NNNNNN`) para Expediente/Documento/Carpeta; correlativo por familia elegida por el usuario (`FAMILIA` + 3 dígitos, ej. `T001`) para Etiqueta. Nunca se reutiliza. Único identificador que el usuario ve.
- `reglas_aprendidas.json` migra sin cambios. `tags.json` requiere un paso activo: asignar familia a cada etiqueta ya existente (una sola vez, con el usuario) y luego reapuntar sus asignaciones de ruta a identidad de Documento/Carpeta.
- Ninguna entidad nueva, ninguna tecnología de persistencia decidida aquí: ese es, explícitamente, el trabajo de H-022.
