import os

def cargar_explorador(ruta):

    elementos = []

    try:

        nombres = sorted(os.listdir(ruta), key=str.lower)

    except Exception:

        return []

    carpetas = []

    archivos = []

    for nombre in nombres:

        if nombre.startswith("."):

            continue

        ruta_completa = os.path.join(ruta, nombre)

        if os.path.isdir(ruta_completa):

            carpetas.append({

                "nombre": nombre,

                "ruta": ruta_completa,

                "es_carpeta": True

            })

        else:

            archivos.append({

                "nombre": nombre,

                "ruta": ruta_completa,

                "es_carpeta": False

            })

    return carpetas + archivos