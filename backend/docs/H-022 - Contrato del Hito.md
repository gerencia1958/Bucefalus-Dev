# H-022 — Contrato del Hito

**Naturaleza de este documento:** no es un KF — no define arquitectura, no la modifica — ni es H-022 en sí mismo — no implementa nada. Es el acuerdo de disciplina que gobierna cómo se ejecuta H-022, escrito antes de la primera línea de código, precisamente para no tener que decidir estas reglas en mitad de la implementación.

## Objetivo

Implementar la primera parte del modelo definido por KF-000, KF-001, KF-002 y KF-003.

## No está permitido

- Modificar ningún KF.
- Introducir nuevas entidades.
- Cambiar el modelo lógico.
- Cambiar el modelo de identidad.
- Introducir funcionalidades no previstas en el alcance de este hito.

## Sí está permitido

- Implementar.
- Detectar limitaciones reales del modelo.
- Documentar incidencias.
- Proponer mejoras para futuros KF — proponer, no aplicar.

## Criterio de finalización

H-022 termina cuando implementa exactamente el alcance definido. No cuando aparezcan nuevas ideas.

## Respuesta estándar ante una idea nueva durante la implementación

"Anotada. No pertenece a H-022."

Se registra en la sección siguiente y se continúa con el alcance original. No se debate en ese momento si la idea es buena o mala — eso es precisamente lo que este contrato existe para evitar.

## Ideas para futuros KF

*(vacío al empezar; se completa durante la implementación, nunca antes)*

---

## Alcance de H-022

No se implementa KF-002 completo. Se construye únicamente la columna vertebral sobre la que crecerá el resto: identidad permanente para lo que ya existe hoy en el código, sobre datos reales.

### Entidades en alcance

Documento, Carpeta, Etiqueta. Ninguna más. No son conceptos nuevos: ya existen implícitamente en el código actual (rutas, elementos del explorador, `tags.json`); este hito sustituye su representación antigua por la nueva, no inventa nada.

### Objetivo real del hito

Identidad permanente. Cada Documento, cada Carpeta y cada Etiqueta reciben su identificador definitivo — interno (UUID4) y visible (`DOC-######`, `CAR-######`, `FAMILIA###`) — según KF-003.

### Migración

El valor de H-022 no está en crear datos nuevos, sino en convertir los que ya existen: `tags.json`, el índice en memoria y las rutas observadas pasan a expresarse en el nuevo modelo. Si esto funciona sobre datos reales, la arquitectura queda validada.

### Criterio de compatibilidad

La interfaz sigue funcionando exactamente igual desde fuera. El usuario no debe notar que por debajo ha cambiado el modelo.

### Explícitamente fuera de alcance

Expediente, Versión, Archivo como entidad independiente, huella de contenido / hashes, Eventos históricos, Relaciones complejas, detección de duplicados, IA, SQLite. No porque no importen — porque no son imprescindibles para validar el núcleo.

### Pregunta guía

Ante cualquier duda sobre si algo pertenece a H-022: *¿esto es imprescindible para que la identidad permanente funcione?* Si la respuesta es no, sale del hito y pasa a "Ideas para futuros KF".

### Fases internas

No son hitos separados — son fases dentro de H-022, y no se empieza una sin haber terminado la anterior:

1. **Modelo interno** — definir Documento, Carpeta y Etiqueta como entidades con identidad, según KF-002 y KF-003.
2. **Migración** — convertir `tags.json`, el índice y las rutas actuales a las nuevas entidades.
3. **Adaptación de la interfaz** — `ui.py` pasa a operar sobre las nuevas entidades, sin cambiar la experiencia visible.
4. **Validación** — comprobar que todo sigue funcionando igual desde fuera y que la identidad es estable.

## Fase 2 — cerrada

Aprobada tras verificación en el entorno real del usuario: los documentos y carpetas migrados quedan Activos (no Perdidos), las etiquetas se crean con su código correcto, cero incidencias, y `tags.json` permanece intacto (hash idéntico antes y después). Sin modificaciones a ningún KF.

## Fase 3 — Alcance funcional

*(definido antes de tocar `ui.py`, según el mismo criterio que ya se aplicó a la Fase 2: primero el alcance en lenguaje natural, después el código)*

### ¿Qué partes de la interfaz cambian internamente?

Únicamente el módulo que gestiona etiquetas por debajo de `ui.py`. Hoy, `KafuApp.__init__` instancia `GestorEtiquetas()`, que lee y escribe directamente `tags.json` como `{ruta: [etiquetas]}`. En la Fase 3 esa instancia se sustituye por un gestor nuevo que expone exactamente los mismos métodos que `ui.py` ya invoca — `obtener_etiquetas(ruta)`, `anadir_etiqueta(ruta, etiqueta)`, `obtener_todas_las_etiquetas()`, `obtener_todos_los_elementos_etiquetados()` — pero, por debajo, los resuelve con `FabricaDeEntidades`, `Documento`/`Carpeta`/`Etiqueta` y la Relación `etiquetado_como`, persistidos en archivos propios (`user_data/documentos.json`, `carpetas.json`, `etiquetas.json`, `relaciones.json`), no en `tags.json`.

Un elemento que nunca se ha etiquetado no tiene Documento ni Carpeta todavía. Se crea en el momento en que el usuario lo etiqueta por primera vez — no antes, no de forma masiva sobre todo lo que el usuario navegue.

`explorer.py`, el panel "Información destacada", `MotorSugerenciasClasificacion`, `GestorReglasAprendidas` e `IndiceConocimiento` no cambian: siguen llamando a los mismos métodos del gestor de etiquetas y reciben las mismas formas de respuesta, así que no necesitan saber que por debajo ha cambiado el modelo.

### ¿Qué comportamiento debe permanecer idéntico para el usuario?

Todo. Navegar, abrir documentos, ver "Información destacada", añadir etiquetas, ver y aceptar/rechazar/sustituir sugerencias de clasificación, "Recordar esta decisión", buscar con "Buscar conocimiento…": ningún flujo cambia de apariencia ni de pasos. La Fase 3 no expone códigos visibles (`DOC-…`, `CAR-…`, `T001`…) en ninguna pantalla todavía — eso, si llega, es decisión de un hito futuro, no de este.

### Criterio de finalización

- KAFU arranca y se comporta igual que antes de la Fase 3 en todos sus flujos, verificado con la misma batería de pruebas de regresión ya existente más las nuevas que cubran el gestor sustituido.
- Las etiquetas ya migradas en la Fase 2 se reconocen correctamente al navegar hasta esas rutas reales — migración e interfaz quedan conectadas, no son dos islas separadas.
- `tags.json` deja de recibir escrituras nuevas, pero no se borra ni se toca: queda como archivo heredado, disponible para revertir si hiciera falta.
- Ningún KF se modifica. Ninguna entidad nueva aparece. Ninguna funcionalidad nueva aparece.

## Fase 3 — cerrada

Gestor de etiquetas sustituido por `GestorEtiquetasConIdentidad` (misma API pública, backing store nuevo). Dos ajustes no previstos, documentados y resueltos dentro del alcance: un índice ruta→identidad (`identidades_por_ruta.json`, fuera del modelo de entidades, ya que ruta es propiedad de Archivo y Archivo está fuera de H-022) y un diálogo adicional, solo para etiquetas nunca vistas, pidiendo su familia (KF-003 §3). Regresión completa en verde, incluida la conexión extremo a extremo con lo migrado en Fase 2. Sin modificaciones a ningún KF.

## Fase 4 — Protocolo de validación

*(a diferencia de las fases 1-3, que validaban componentes, la Fase 4 valida el sistema completo en uso real. Por eso el protocolo se define antes de ejecutar nada más, no después.)*

### ¿Qué escenarios representan el uso real de KAFU?

1. Activar el modelo (`inicializar_fase3.py`) y arrancar KAFU normalmente.
2. Navegar hasta un elemento ya migrado en Fase 2 y comprobar que sus etiquetas aparecen solas, sin ninguna acción del usuario.
3. Añadir a un elemento nuevo una etiqueta ya existente — cero diálogos adicionales.
4. Añadir a un elemento una etiqueta completamente nueva — aparece el diálogo de familia, se completa, la etiqueta queda disponible para reutilizar después.
5. Repetir el paso 4 y cancelar el diálogo de familia a mitad — KAFU no se rompe, no queda ningún rastro de la etiqueta cancelada.
6. Aceptar una sugerencia de clasificación con "Recordar esta decisión" y comprobar que se aplica la etiqueta y se aprende la regla, igual que antes de H-022.
7. Buscar en "Buscar conocimiento…" un elemento ya etiquetado y comprobar que aparece y que se puede abrir su información desde el resultado.
8. Cerrar KAFU y volver a abrirlo: todo lo etiquetado en la sesión anterior debe seguir ahí, sin duplicados ni códigos repetidos.
9. Comprobar, al final de toda la sesión, que `tags.json` sigue exactamente igual que antes de empezar (ninguna escritura nueva).

### ¿Qué debe funcionar exactamente para considerar H-022 terminado?

Los nueve escenarios anteriores, sin errores y sin ningún comportamiento visible distinto al que tenía KAFU antes de H-022 — salvo el único cambio ya acordado explícitamente: el diálogo de familia al crear una etiqueta nueva. La identidad debe ser estable entre reinicios (mismos códigos, ninguna duplicación). Los datos migrados en Fase 2 deben verse conectados en la interfaz real, no solo en las pruebas. `tags.json` permanece intacto. Ningún KF ha sido modificado en ningún momento de H-022.

### ¿Qué constituye un fallo bloqueante y qué una mejora futura?

**Bloqueante** (impide cerrar H-022): KAFU no arranca o arranca con errores visibles; alguna etiqueta ya existente deja de mostrarse o se muestra mal; se pierden etiquetas o identidades al reiniciar; aparece cualquier comportamiento visible distinto del ya acordado; `tags.json` resulta modificado por KAFU en algún momento; se detecta una entidad creada sin pasar por `FabricaDeEntidades` durante el uso real.

**Mejora futura** (se anota, no bloquea el cierre): cualquier cosa ya excluida desde el contrato inicial (Expediente, Versión/Archivo independiente, Eventos históricos, relaciones complejas, IA, SQLite, códigos visibles en pantalla); el hueco de numeración cuando se cancela un diálogo de familia (ya detectado en la revisión de Fase 3); cualquier ajuste de fricción del propio diálogo de familia; qué hacer finalmente con `tags.json` a largo plazo.

Si los nueve escenarios se superan sin ningún fallo bloqueante: **H-022 queda cerrado**, y cualquier evolución posterior (Expediente, Versión/Archivo, Eventos, relaciones por heurística, IA) se aborda en un hito nuevo, no ampliando este.

## Resultado de la validación — H-022 cerrado

Primer intento: 9/9 escenarios superados, pero el Escenario 6 se dio por bueno sustituyendo la prueba en vivo (el botón "Aplicar sugerencias" resultó inaccesible con varias sugerencias: sin scroll, y la ventana no puede crecer más allá del alto físico de la pantalla) por la regresión automatizada ya existente. Corrección de criterio, a petición de Francisco: el protocolo pregunta si el usuario puede completar la operación prevista, no si el fallo lo introdujo H-022. Un control necesario e inalcanzable es un fallo funcional, no una mejora estética — el Escenario 6 no estaba realmente superado.

Corrección aplicada: el panel de información pasa a ser desplazable (`Canvas` + `Scrollbar` en `_crear_panel_informacion`, `ui.py`). Dos intentos de habilitar también la rueda del ratón (primero `<Enter>`/`<Leave>` sobre el Canvas, después `bind_all`) no funcionaron en el entorno real de Francisco pese a ser técnicas estándar; un tercer intento (vínculo directo y recursivo a cada widget del panel) tampoco resolvió la rueda. Se acepta dejarlo así, según lo acordado: la rueda del ratón queda como mejora de usabilidad pendiente, no bloqueante.

Lo que sí resuelve el bloqueo real: la barra de scroll, aunque estrecha, es alcanzable y funcional — arrastrándola, el botón "Aplicar sugerencias" queda visible y pulsable. Confirmado en el entorno real: aplicar una sugerencia con "Recordar esta decisión" funciona correctamente. Escenario 6: superado de verdad esta vez.

**Resultado final: 9/9 escenarios superados, sin ningún fallo bloqueante.**

Regresión completa reejecutada tras cada corrección (20 pruebas en total entre Fase 3 y la estructura del scroll), todo en verde. Ningún KF se modificó en ningún momento de H-022.

**Incidencias no bloqueantes registradas para el futuro** (ninguna pertenece a H-022): la rueda del ratón no mueve el panel de información fuera de la barra; el panel de sugerencias puede mostrar demasiadas señales a la vez (Francisco propone un máximo de 4); mover "Ubicación" junto al título "KAFU" para liberar espacio vertical; no existe lanzador gráfico para KAFU (solo por terminal); doble clic en un archivo ejecutable saca a KAFU de primer plano sin manera evidente de volver.

**H-022: cerrado.**
