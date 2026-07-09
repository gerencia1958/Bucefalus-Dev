import os
import tkinter as tk
from tkinter import filedialog

from explorer import cargar_explorador


class KafuApp:
    """Aplicación principal de KAFU (ventana y lógica de la interfaz)."""

    def __init__(self, master):
        self.master = master
        self.ruta_actual = None

        self._configurar_ventana()
        self._crear_widgets()

    # ------------------------------------------------------------------
    # Configuración inicial
    # ------------------------------------------------------------------
    def _configurar_ventana(self):
        self.master.title("KAFU")
        self.master.geometry("650x480")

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

        frame_navegacion = tk.Frame(self.master)
        frame_navegacion.pack(pady=(0, 10))

        # Botones preparados para funcionalidad futura (Atrás / Inicio)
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

        self.listbox = tk.Listbox(self.master, width=80, height=18)
        self.listbox.pack(padx=15, pady=10, fill=tk.BOTH, expand=True)
        # Preparado para funcionalidad futura de doble clic
        self.listbox.bind("<Double-Button-1>", self._on_doble_clic)

        frame_botones = tk.Frame(self.master)
        frame_botones.pack(pady=(0, 15))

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
        try:
            elementos = cargar_explorador(ruta)
        except Exception as error:
            print(f"Error al abrir el espacio de conocimiento: {error}")
            return

        self.ruta_actual = ruta
        nombre_espacio = self._obtener_nombre_espacio(ruta)

        self._actualizar_titulo_ventana(nombre_espacio)
        self._actualizar_subtitulo(nombre_espacio)
        self._mostrar_elementos(elementos)

    def _obtener_nombre_espacio(self, ruta):
        nombre = os.path.basename(os.path.normpath(ruta))
        return nombre if nombre else ruta

    # ------------------------------------------------------------------
    # Actualización de la interfaz
    # ------------------------------------------------------------------
    def _actualizar_titulo_ventana(self, nombre_espacio):
        self.master.title(f"KAFU - {nombre_espacio}")

    def _actualizar_subtitulo(self, nombre_espacio):
        self.subtitulo_label.config(text=f"Espacio de conocimiento: {nombre_espacio}")

    def _mostrar_elementos(self, elementos):
        self.listbox.delete(0, tk.END)

        carpetas, archivos = self._separar_carpetas_y_archivos(elementos)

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
    # Puntos de extensión futuros (doble clic, Atrás, Inicio)
    # ------------------------------------------------------------------
    def _on_doble_clic(self, event):
        # TODO: implementar navegación al hacer doble clic sobre un elemento
        pass

    def _on_atras(self):
        # TODO: implementar navegación hacia la carpeta anterior
        pass

    def _on_inicio(self):
        # TODO: implementar regreso al espacio de conocimiento raíz
        pass


def iniciar_interfaz():
    ventana_raiz = tk.Tk()
    KafuApp(ventana_raiz)
    ventana_raiz.mainloop()
