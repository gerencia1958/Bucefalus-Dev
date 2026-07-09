# H-022 — Guía de Validación (Fase 4)

Para ejecutar en tu máquina, siguiendo exactamente los 9 escenarios del protocolo confirmado en "H-022 - Contrato del Hito.md". Los pasos marcados 🔒 solo pueden superarse aquí, no en el entorno de Cowork — hasta que los ejecutes quedan "pendientes de validación en entorno real", no aprobados.

Ve marcando cada uno según lo compruebes. Al final, dime el resultado de todos — no hace falta que copies código, con un "escenario X: OK" o "escenario X: pasó esto" por cada uno es suficiente.

---

### Paso 0 — Comprobación de partida

```
cd ~/Desarrollo/Bucefalus-Dev/backend
shasum -a 256 user_data/tags.json
```

Anota (o simplemente recuerda) el resultado — lo comparamos al final.

### Escenario 1 🔒 — Activar el modelo y arrancar

```
python3 inicializar_fase3.py
```

Comprueba que termina con `[OK] tags.json no se ha modificado ni un byte.` y sin incidencias inesperadas. Después, arranca KAFU como siempre. Debe abrir sin errores.

### Escenario 2 🔒 — Lo ya migrado aparece solo

Abre tu espacio de conocimiento y navega hasta uno de los dos elementos que ya tenían etiqueta antes de H-022 (el `.rtf` de `docs/` o el `.xlsx` de `Desktop/Backup/`). Selecciónalo. Su etiqueta debe aparecer en el panel "Etiquetas" sin que hayas hecho nada más.

### Escenario 3 🔒 — Reutilizar una etiqueta existente

Selecciona un elemento distinto, sin etiquetas. Pulsa "Añadir etiqueta" y escribe el nombre de una etiqueta que ya exista (por ejemplo, la misma que viste en el escenario 2). Debe asignarse directamente, sin ningún diálogo adicional.

### Escenario 4 🔒 — Crear una etiqueta completamente nueva

Sobre otro elemento, añade una etiqueta con un nombre que nunca hayas usado en KAFU. Esta vez debe aparecer un segundo diálogo pidiendo una familia corta (ej. "P" de Proyectos). Complétalo. La etiqueta debe quedar asignada y disponible para reutilizar después (compruébalo repitiendo el escenario 3 con este nombre nuevo).

### Escenario 5 🔒 — Cancelar el diálogo de familia

Repite el escenario 4 con otro nombre nuevo, pero esta vez cancela (o deja vacío) el diálogo de familia. KAFU no debe romperse ni mostrar ningún error. La etiqueta no debe quedar asignada ni aparecer luego en ningún desplegable.

### Escenario 6 — Sugerencia con "Recordar esta decisión"

Selecciona un elemento con sugerencias de clasificación visibles. Marca "Aplicar" en una, activa "Recordar esta decisión para documentos similares" y pulsa "Aplicar sugerencias". La etiqueta debe asignarse igual que antes de H-022.

### Escenario 7 — Buscador de conocimiento

Escribe en "Buscar conocimiento…" el nombre o la etiqueta de algo que ya hayas etiquetado. Debe aparecer en resultados; al pulsarlo, el panel de información debe mostrar sus datos.

### Escenario 8 🔒 — Persistencia entre reinicios

Cierra KAFU por completo y vuelve a abrirlo. Repite los escenarios 2 y 3: todo lo etiquetado antes debe seguir exactamente igual, sin duplicados ni etiquetas repetidas en los desplegables.

### Escenario 9 🔒 — `tags.json` intacto al final

```
shasum -a 256 user_data/tags.json
```

Compara con el resultado del Paso 0. Deben ser idénticos.

---

Cuando tengas los nueve resultados, los revisamos juntos contra el criterio de bloqueante/mejora futura del contrato, y si no hay ningún bloqueante, cierro H-022 formalmente.
