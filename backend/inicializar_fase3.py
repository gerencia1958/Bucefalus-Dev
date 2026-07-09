"""Inicializa el modelo de identidad de la Fase 3 a partir de tags.json.

Ejecutar una sola vez, en tu máquina, antes de arrancar KAFU con el
nuevo gestor de etiquetas (H-022, Fase 3). Reutiliza exactamente el
mismo algoritmo de H-022 Fase 2 (`migracion_tags.migrar_tags`), ya
validado sobre tus datos reales, pero esta vez escribe el resultado en
la ubicación que `GestorEtiquetasConIdentidad` lee en cada arranque
(`user_data/`), no en el directorio de prueba de la Fase 2.

No modifica tags.json. Es seguro ejecutarlo más de una vez, pero cada
ejecución vuelve a generar documentos.json, carpetas.json,
etiquetas.json, relaciones.json e identidades_por_ruta.json desde cero a
partir de tags.json — no los combina con lo que hubiera antes. Solo
está pensado para el arranque inicial de la Fase 3: si ya has añadido
etiquetas nuevas a través de la interfaz con el nuevo gestor, volver a
ejecutarlo perdería esos cambios.

Uso, desde la carpeta backend/:

    python3 inicializar_fase3.py
"""

import hashlib
import os

from migracion_tags import guardar_resultado, migrar_tags

RUTA_TAGS = os.path.join("user_data", "tags.json")
DIRECTORIO_SALIDA = "user_data"

# Mismas familias ya decididas en la Fase 2. Si tags.json tiene etiquetas
# nuevas desde entonces, añádelas aquí antes de ejecutar.
FAMILIAS_POR_ETIQUETA = {
    "Archivos .md": "D",
    "Excel": "H",
}


def main():
    with open(RUTA_TAGS, "rb") as archivo:
        hash_antes = hashlib.sha256(archivo.read()).hexdigest()

    informe = migrar_tags(RUTA_TAGS, FAMILIAS_POR_ETIQUETA)
    guardar_resultado(informe, DIRECTORIO_SALIDA)

    with open(RUTA_TAGS, "rb") as archivo:
        hash_despues = hashlib.sha256(archivo.read()).hexdigest()

    print(informe.resumen())
    if informe.incidencias:
        print()
        print("Incidencias:")
        for incidencia in informe.incidencias:
            print(f" - {incidencia}")
    print()
    if hash_antes == hash_despues:
        print("[OK] tags.json no se ha modificado ni un byte.")
    else:
        print("[ATENCIÓN] tags.json ha cambiado. Esto no debería ocurrir nunca — avisa antes de continuar.")
    print()
    print(f"Modelo de identidad inicializado en: {DIRECTORIO_SALIDA}/")
    print("KAFU ya puede arrancar con el nuevo gestor de etiquetas.")


if __name__ == "__main__":
    main()
