import os
import platform
import subprocess
import tkinter as tk
from datetime import datetime
from tkinter import filedialog

from explorer import cargar_explorador


class KafuApp:
    """Aplicación principal de KAFU (ventana y lógica de la interfaz)."""

    MENSAJE_INFO_INICIAL = (
        "Seleccione un archivo o carpeta para ver su información.\n\n"
        "O pulse «Abrir espacio de conocimiento…» para comenzar."
    )

    def __init__(self, master):
        self.master = master
        self.ruta_actual = None
        self.ruta_inicial = None
        self.historial = []
        self.elementos_actuales = []

        self._configurar_ventana()
        self._crear_widgets()

    # ------------------------------------------------------------------
    # Configuración inicial
    # ------------------------------------------------------------------
    def _configurar_ventana(self):
        self.master.title("KAFU")
        self.master.geometry("900x500")

    def _crear_widgets(self):
        self.titulo_label = tk.Label(
            self.master, text="KAFU", font=("Helvetica", 20, "bold")
        )
        self.titulo_label.pack(pady=(15, 5))

        self.subtitulo_label = tk.Label(
            self.master,
            text="Ningún espacio de conocimiento abierto",
            font=("Helvetica", 11),
        )
        self.subtitulo_label.pack(pady=(0, 10))

        # Zona principal: explorador (izquierda) + panel de información (derecha)
        self.frame_principal = tk.Frame(self.master)
        self.frame_principal.pack(padx=15, pady=(0, 15), fill=tk.BOTH, expand=True)

        self._crear_panel_explorador(self.frame_principal)
        self._crear_panel_informacion(self.frame_principal)

    def _crear_panel_explorador(self, contenedor):
        frame_explorador = tk.Frame(contenedor)
        frame_explorador.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        frame_navegacion = tk.Frame(frame_explorador)
        frame_navegacion.pack(pady=(0, 10), anchor="w")

        # Navegación por el historial de carpetas visitadas
        self.boton_atras = tk.Button(
            frame_navegacion,
            text="Atrás",
            command=self._on_atras,
            state=tk.DISABLED,
        )
        self.boton_atras.pack(side=tk.LEFT, padx=5)

        self.boton_inicio = tk.Button(
            frame_navegacion,
            text="Inicio",
            command=self._on_inicio,
            state=tk.DISABLED,
        )
        self.boton_inicio.pack(side=tk.LEFT, padx=5)

        self.listbox = tk.Listbox(frame_explorador, width=55, height=18)
        self.listbox.pack(fill=tk.BOTH, expand=True)
        self.listbox.bind("<Double-Button-1>", self._on_doble_clic)
        self.listbox.bind("<<ListboxSelect>>", self._on_seleccion)

        frame_botones = tk.Frame(frame_explorador)
        frame_botones.pack(pady=(10, 0), anchor="w")

        self.boton_abrir = tk.Button(
            frame_botones,
            text="Abrir espacio de conocimiento...",
            command=self._on_abrir_espacio,
        )
        self.boton_abrir.pack(side=tk.LEFT, padx=5)

        self.boton_salir = tk.Button(
            frame_botones, text="Salir", command=self.master.quit
        )
        self.boton_salir.pack(side=tk.LEFT, padx=5)

    def _crear_panel_informacion(self, contenedor):
        self.frame_info = tk.Frame(
            contenedor, width=260, relief=tk.GROOVE, borderwidth=1
        )
        self.frame_info.pack(side=tk.RIGHT, fill=tk.Y, padx=(15, 0))
        self.frame_info.pack_propagate(False)

        self.info_titulo_label = tk.Label(
            self.frame_info, text="Información", font=("Helvetica", 12, "bold")
        )
        self.info_titulo_label.pack(anchor="w", padx=10, pady=(10, 5))

        self.info_contenido_label = tk.Label(
            self.frame_info,
            text=self.MENSAJE_INFO_INICIAL,
            font=("Helvetica", 10),
            justify=tk.LEFT,
            anchor="nw",
            wraplength=230,
        )
        self.info_contenido_label.pack(
            anchor="nw", padx=10, pady=(0, 10), fill=tk.BOTH, expand=True
        )

    # ------------------------------------------------------------------
    # Acciones del usuario
    # ------------------------------------------------------------------
    def _on_abrir_espacio(self):
        ruta_seleccionada = filedialog.askdirectory(
            title="Selecciona un espacio de conocimiento"
        )
        if not ruta_seleccionada:
            return
        self._abrir_espacio(ruta_seleccionada)

    # ------------------------------------------------------------------
    # Lógica de apertura de un espacio de conocimiento
    # ------------------------------------------------------------------
    def _abrir_espacio(self, ruta):
        # Apertura de un nuevo espacio de conocimiento: reinicia el
        # historial de navegación y fija la carpeta raíz (Inicio).
        self.ruta_inicial = ruta
        self.historial = []
        self._cargar_ruta(ruta)

    def _cargar_ruta(self, ruta):
        """Carga el contenido de `ruta` en el explorador.

        Devuelve True si la carga tuvo éxito y False en caso contrario,
        para que quien navega pueda deshacer cambios de historial.
        """
        try:
            elementos = cargar_explorador(ruta)
        except Exception as error:
            print(f"Error al abrir el espacio de conocimiento: {error}")
            return False

        self.ruta_actual = ruta
        nombre_espacio = self._obtener_nombre_espacio(ruta)

        self._actualizar_titulo_ventana(nombre_espacio)
        self._actualizar_subtitulo(ruta)
        self._mostrar_elementos(elementos)
        self._actualizar_estado_botones_navegacion()

        return True

    def _navegar_a_carpeta(self, ruta):
        """Entra en una subcarpeta, apilando la ruta actual en el historial."""
        ruta_previa = self.ruta_actual
        if ruta_previa is not None:
            self.historial.append(ruta_previa)

        if not self._cargar_ruta(ruta):
            # La carga falló: deshacer el cambio de historial.
            if ruta_previa is not None:
                self.historial.pop()

    def _obtener_nombre_espacio(self, ruta):
        nombre = os.path.basename(os.path.normpath(ruta))
        return nombre if nombre else ruta

    # ------------------------------------------------------------------
    # Actualización de la interfaz
    # ------------------------------------------------------------------
    def _actualizar_titulo_ventana(self, nombre_espacio):
        self.master.title(f"KAFU - {nombre_espacio}")

    def _actualizar_subtitulo(self, ruta):
        ruta_mostrada = self._abreviar_ruta(ruta)
        self.subtitulo_label.config(text=f"Ubicación: {ruta_mostrada}")

    def _abreviar_ruta(self, ruta, longitud_maxima=60):
        """Devuelve `ruta` completa, o una versión abreviada si es muy larga.

        La abreviatura conserva el primer componente (para no perder de
        vista la raíz del espacio de conocimiento) y los dos últimos
        componentes (para ver claramente dónde se está navegando ahora),
        sustituyendo el tramo intermedio por "...".
        """
        if len(ruta) <= longitud_maxima:
            return ruta

        separador = os.sep
        es_absoluta = ruta.startswith(separador)
        partes = [p for p in ruta.split(separador) if p]

        if len(partes) <= 3:
            # Pocos componentes: no hay tramo intermedio que resumir,
            # se recorta el propio texto por el centro como último recurso.
            mitad = max(longitud_maxima // 2 - 2, 1)
            return f"{ruta[:mitad]}...{ruta[-mitad:]}"

        inicio = partes[0]
        fin = partes[-2:]
        componentes = [inicio, "...", *fin]
        ruta_abreviada = separador.join(componentes)
        if es_absoluta:
            ruta_abreviada = separador + ruta_abreviada

        if len(ruta_abreviada) > longitud_maxima:
            # Incluso abreviada sigue siendo muy larga: mostrar solo la
            # ubicación actual.
            ruta_abreviada = f"...{separador}{fin[-1]}"

        return ruta_abreviada

    def _mostrar_elementos(self, elementos):
        self.listbox.delete(0, tk.END)
        # El listado cambia: la información mostrada deja de ser válida.
        self._resetear_panel_informacion()

        carpetas, archivos = self._separar_carpetas_y_archivos(elementos)

        # Se guarda en el mismo orden en que se insertan en el Listbox,
        # para poder recuperar el elemento correspondiente a cada índice
        # (por ejemplo, al hacer doble clic).
        self.elementos_actuales = carpetas + archivos

        for carpeta in carpetas:
            self.listbox.insert(tk.END, f"📁 {carpeta.get('nombre', '')}")

        for archivo in archivos:
            self.listbox.insert(tk.END, f"📄 {archivo.get('nombre', '')}")

    def _separar_carpetas_y_archivos(self, elementos):
        carpetas = [e for e in elementos if e.get("es_carpeta")]
        archivos = [e for e in elementos if not e.get("es_carpeta")]

        carpetas_ordenadas = sorted(
            carpetas, key=lambda e: e.get("nombre", "").lower()
        )
        archivos_ordenados = sorted(
            archivos, key=lambda e: e.get("nombre", "").lower()
        )

        return carpetas_ordenadas, archivos_ordenados

    # ------------------------------------------------------------------
    # Navegación (doble clic, Atrás, Inicio)
    # ------------------------------------------------------------------
    def _on_doble_clic(self, event):
        seleccion = self.listbox.curselection()
        if not seleccion:
            return

        indice = seleccion[0]
        if indice >= len(self.elementos_actuales):
            return

        elemento = self.elementos_actuales[indice]
        if not elemento.get("es_carpeta"):
            self._abrir_documento(elemento.get("ruta"))
            return

        self._navegar_a_carpeta(elemento.get("ruta"))

    def _abrir_documento(self, ruta):
        """Abre `ruta` con la aplicación predeterminada del sistema.

        No abre el archivo dentro de KAFU: delega en el sistema operativo.
        Cualquier error se registra por consola, sin ventanas emergentes.
        """
        sistema = platform.system()

        try:
            if sistema == "Darwin":
                subprocess.run(["open", ruta], check=True)
            elif sistema == "Windows":
                os.startfile(ruta)
            elif sistema == "Linux":
                subprocess.run(["xdg-open", ruta], check=True)
            else:
                print(f"No se sabe cómo abrir documentos en el sistema: {sistema}")
        except Exception as error:
            print(f"Error al abrir el documento '{ruta}': {error}")

    def _on_atras(self):
        if not self.historial:
            return

        ruta_anterior = self.historial.pop()
        self._cargar_ruta(ruta_anterior)

    def _on_inicio(self):
        if self.ruta_inicial is None:
            return

        self.historial = []
        self._cargar_ruta(self.ruta_inicial)

    def _actualizar_estado_botones_navegacion(self):
        self.boton_atras.config(
            state=tk.NORMAL if self.historial else tk.DISABLED
        )
        self.boton_inicio.config(
            state=tk.NORMAL if self.ruta_inicial is not None else tk.DISABLED
        )

    # ------------------------------------------------------------------
    # Panel de información (clic simple)
    # ------------------------------------------------------------------
    def _on_seleccion(self, event):
        seleccion = self.listbox.curselection()
        if not seleccion:
            return

        indice = seleccion[0]
        if indice >= len(self.elementos_actuales):
            return

        elemento = self.elementos_actuales[indice]
        self._mostrar_informacion_elemento(elemento)

    def _resetear_panel_informacion(self):
        self.info_contenido_label.config(text=self.MENSAJE_INFO_INICIAL)

    def _mostrar_informacion_elemento(self, elemento):
        nombre = elemento.get("nombre", "")
        ruta = elemento.get("ruta", "")
        es_carpeta = elemento.get("es_carpeta")

        lineas = [
            f"Nombre: {nombre}",
            f"Ruta: {ruta}",
            f"Tipo: {'Carpeta' if es_carpeta else 'Archivo'}",
        ]

        try:
            estadisticas = os.stat(ruta)
        except Exception as error:
            lineas.append(f"No se pudo leer la información: {error}")
            self.info_contenido_label.config(text="\n".join(lineas))
            return

        if not es_carpeta:
            lineas.append(f"Tamaño: {self._formatear_tamanio(estadisticas.st_size)}")

        fecha_modificacion = datetime.fromtimestamp(
            estadisticas.st_mtime
        ).strftime("%d/%m/%Y %H:%M")
        lineas.append(f"Modificado: {fecha_modificacion}")

        lineas.append(f"Lectura: {'Sí' if os.access(ruta, os.R_OK) else 'No'}")
        lineas.append(f"Escritura: {'Sí' if os.access(ruta, os.W_OK) else 'No'}")

        if es_carpeta:
            # Se reutiliza cargar_explorador para no duplicar la lógica de
            # listado de contenido de una carpeta.
            try:
                contenido = cargar_explorador(ruta)
                lineas.append(f"Elementos contenidos: {len(contenido)}")
            except Exception:
                lineas.append("Elementos contenidos: no disponible")

        self.info_contenido_label.config(text="\n".join(lineas))

    def _formatear_tamanio(self, tamanio_bytes):
        unidades = ["B", "KB", "MB", "GB", "TB"]
        tamanio = float(tamanio_bytes)

        for unidad in unidades:
            if unidad == "B":
                if tamanio < 1024:
                    return f"{int(tamanio)} {unidad}"
            elif tamanio < 1024 or unidad == unidades[-1]:
                return f"{tamanio:.1f} {unidad}"
            tamanio /= 1024

        return f"{tamanio_bytes} B"


def iniciar_interfaz():
    ventana_raiz = tk.Tk()
    KafuApp(ventana_raiz)
    ventana_raiz.mainloop()
