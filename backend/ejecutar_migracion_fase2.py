"""Ejecuta la migración de tags.json (H-022, Fase 2) sobre tus datos reales.

Pensado para ejecutarse en tu máquina, no en el entorno de Cowork —
Cowork no tiene acceso a las rutas reales de tu Mac, así que solo aquí
se puede comprobar de verdad si cada documento y carpeta existe.

Uso, desde la carpeta backend/:

    python3 ejecutar_migracion_fase2.py

No modifica tags.json bajo ninguna circunstancia (se abre solo en
lectura). El resultado se guarda en user_data/migracion_prueba_fase2/,
un directorio nuevo, independiente del original.
"""

import hashlib
import os

from entidades import Estado
from migracion_tags import guardar_resultado, migrar_tags

RUTA_TAGS = os.path.join("user_data", "tags.json")
DIRECTORIO_SALIDA = os.path.join("user_data", "migracion_prueba_fase2")

# Familias ya decididas para las etiquetas que existen hoy en tags.json.
# Si has añadido etiquetas nuevas desde la última vez, añádelas aquí antes
# de ejecutar: cualquier etiqueta sin familia se registra como incidencia
# y no se migra (KF-003 §4: la familia no se puede inferir sola).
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

    entidades = informe.documentos + informe.carpetas
    activos = sum(1 for e in entidades if e.estado == Estado.ACTIVO)
    perdidos = sum(1 for e in entidades if e.estado == Estado.PERDIDO)
    print(f"  de las cuales, Activas: {activos}  /  Perdidas: {perdidos}")

    print()
    if hash_antes == hash_despues:
        print("[OK] tags.json no se ha modificado ni un byte.")
    else:
        print("[ATENCIÓN] tags.json ha cambiado. Esto no debería ocurrir nunca — avisa antes de continuar.")

    if informe.incidencias:
        print()
        print("Incidencias:")
        for incidencia in informe.incidencias:
            print(f" - {incidencia}")
    else:
        print()
        print("Sin incidencias.")

    print()
    print(f"Resultado guardado en: {DIRECTORIO_SALIDA}/")


if __name__ == "__main__":
    main()
