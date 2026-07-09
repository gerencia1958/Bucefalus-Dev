import os
import platform
import subprocess
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, simpledialog, ttk

from explorer import cargar_explorador
from tags import GestorEtiquetas
from reglas_aprendidas import GestorReglasAprendidas
from sugerencias import (
    AnalizadorDeContenido,
    FuenteEtiquetasExistentes,
    FuenteReglasAprendidas,
    FuenteReglasLocales,
    FuenteTipoElemento,
    MotorSugerenciasClasificacion,
)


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
        self.elemento_seleccionado = None
        # Una entrada por sugerencia actualmente mostrada: guarda la
        # Sugerencia original y las variables Tk de sus controles
        # (aceptar, valor editable y "recordar"). Ver `_actualizar_seccion_sugerencias`.
        self.filas_sugerencias = []
        self.gestor_etiquetas = GestorEtiquetas()
        # Reglas que el propio usuario ha pedido recordar ("Recordar esta
        # decisión para documentos similares"). Sistema de persistencia
        # independiente del sistema de etiquetas y de cualquier motor de
        # IA: solo repite decisiones explícitas del usuario. Ver
        # reglas_aprendidas.py.
        self.gestor_reglas_aprendidas = GestorReglasAprendidas()

        # Motor de Sugerencias de Clasificación (H-020): combina varias
        # fuentes independientes. Ninguna fuente activa en esta fase
        # accede al contenido de los documentos (solo a tipo, nombre,
        # extensión, ubicación, etiquetas ya existentes y reglas que el
        # propio usuario enseñó a KAFU), por lo que pueden ejecutarse
        # automáticamente sin pedir autorización. El Analizador de
        # Contenido está preparado en la arquitectura pero deshabilitado
        # (DISPONIBLE = False): cuando exista, requerirá autorización
        # explícita del usuario antes de leer ningún documento (KF-000).
        # Ver sugerencias.py.
        self.motor_sugerencias = MotorSugerenciasClasificacion(
            fuentes=[
                FuenteReglasAprendidas(self.gestor_reglas_aprendidas),
                FuenteTipoElemento(),
                FuenteEtiquetasExistentes(self.gestor_etiquetas),
                FuenteReglasLocales(),
                AnalizadorDeContenido(),
            ]
        )

        self._configurar_ventana()
        self._crear_widgets()

    # ------------------------------------------------------------------
    # Configuración inicial
    # ------------------------------------------------------------------
    def _configurar_ventana(self):
        self.master.title("KAFU")
        self.master.geometry("980x560")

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
            contenedor, width=320, relief=tk.GROOVE, borderwidth=1
        )
        self.frame_info.pack(side=tk.RIGHT, fill=tk.Y, padx=(15, 0))
        self.frame_info.pack_propagate(False)

        self.info_titulo_label = tk.Label(
            self.frame_info, text="Información destacada", font=("Helvetica", 12, "bold")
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
        self.info_contenido_label.pack(anchor="nw", padx=10, pady=(0, 10), fill=tk.X)

        self._crear_seccion_etiquetas(self.frame_info)
        self._crear_seccion_sugerencias(self.frame_info)

    def _crear_seccion_etiquetas(self, contenedor):
        self.etiquetas_titulo_label = tk.Label(
            contenedor, text="Etiquetas", font=("Helvetica", 12, "bold")
        )
        self.etiquetas_titulo_label.pack(anchor="w", padx=10, pady=(5, 5))

        self.etiquetas_listbox = tk.Listbox(contenedor, height=6)
        self.etiquetas_listbox.pack(anchor="nw", padx=10, pady=(0, 5), fill=tk.X)

        self.boton_anadir_etiqueta = tk.Button(
            contenedor,
            text="Añadir etiqueta",
            command=self._on_anadir_etiqueta,
            state=tk.DISABLED,
        )
        self.boton_anadir_etiqueta.pack(anchor="w", padx=10, pady=(0, 10))

    def _crear_seccion_sugerencias(self, contenedor):
        self.sugerencias_titulo_label = tk.Label(
            contenedor, text="Sugerencias de clasificación", font=("Helvetica", 12, "bold")
        )
        self.sugerencias_titulo_label.pack(anchor="w", padx=10, pady=(5, 0))

        # KAFU nunca presenta estas propuestas como una clasificación
        # definitiva, sino como la opción que considera más probable según
        # la información disponible en el propio equipo. Todas las
        # sugerencias de esta fase están basadas en hechos observables
        # localmente; el día que exista análisis de contenido por IA, se
        # marcará aparte como "Interpretación de IA" en cada sugerencia.
        tk.Label(
            contenedor,
            text=(
                "Propuestas basadas en hechos observables, no clasificaciones "
                "definitivas. Acepta, sustituye o crea una etiqueta nueva."
            ),
            font=("Helvetica", 8),
            fg="gray",
            justify=tk.LEFT,
            anchor="w",
            wraplength=290,
        ).pack(anchor="w", padx=10, pady=(0, 5))

        # Contenedor donde se dibujan dinámicamente los controles de cada
        # sugerencia (varían según el elemento seleccionado).
        self.frame_sugerencias = tk.Frame(contenedor)
        self.frame_sugerencias.pack(
            anchor="nw", padx=10, pady=(0, 5), fill=tk.BOTH, expand=True
        )

        self.boton_aplicar_sugerencias = tk.Button(
            contenedor,
            text="Aplicar sugerencias",
            command=self._on_aplicar_sugerencias,
            state=tk.DISABLED,
        )
        self.boton_aplicar_sugerencias.pack(anchor="w", padx=10, pady=(0, 10))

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
        self.elemento_seleccionado = None
        self._limpiar_seccion_etiquetas()
        self._limpiar_seccion_sugerencias()

    def _mostrar_informacion_elemento(self, elemento):
        nombre = elemento.get("nombre", "")
        ruta = elemento.get("ruta", "")
        es_carpeta = elemento.get("es_carpeta")

        self.elemento_seleccionado = elemento
        self._actualizar_seccion_etiquetas(ruta)
        # Las sugerencias se generan automáticamente al seleccionar: todas
        # las fuentes activas trabajan solo con metadatos locales (tipo,
        # nombre, extensión, ubicación, etiquetas existentes), nunca con
        # el contenido del documento, así que no requieren autorización.
        self._actualizar_seccion_sugerencias(elemento)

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

    # ------------------------------------------------------------------
    # Etiquetas
    # ------------------------------------------------------------------
    def _actualizar_seccion_etiquetas(self, ruta_elemento):
        self.etiquetas_listbox.delete(0, tk.END)

        etiquetas = self.gestor_etiquetas.obtener_etiquetas(ruta_elemento)
        if etiquetas:
            for etiqueta in etiquetas:
                self.etiquetas_listbox.insert(tk.END, etiqueta)
        else:
            self.etiquetas_listbox.insert(tk.END, "(Sin etiquetas)")

        self.boton_anadir_etiqueta.config(state=tk.NORMAL)

    def _limpiar_seccion_etiquetas(self):
        self.etiquetas_listbox.delete(0, tk.END)
        self.boton_anadir_etiqueta.config(state=tk.DISABLED)

    def _on_anadir_etiqueta(self):
        if self.elemento_seleccionado is None:
            return

        ruta = self.elemento_seleccionado.get("ruta")
        if not ruta:
            return

        nombre_etiqueta = simpledialog.askstring(
            "Añadir etiqueta",
            "Nombre de la etiqueta:",
            parent=self.master,
        )
        if not nombre_etiqueta or not nombre_etiqueta.strip():
            return

        self.gestor_etiquetas.anadir_etiqueta(ruta, nombre_etiqueta)
        self._actualizar_seccion_etiquetas(ruta)

    # ------------------------------------------------------------------
    # Sugerencias de clasificación (H-020)
    # ------------------------------------------------------------------
    def _actualizar_seccion_sugerencias(self, elemento):
        """Genera y muestra las sugerencias de clasificación para `elemento`.

        Se ejecuta automáticamente al seleccionar, sin pedir autorización:
        todas las fuentes activas trabajan con metadatos locales (tipo,
        nombre, extensión, ubicación, etiquetas existentes y reglas que el
        propio usuario enseñó a KAFU), nunca con el contenido del
        documento (ver sugerencias.py). Ninguna sugerencia se asigna aquí:
        cada una se muestra como una fila editable para que el usuario
        decida —aceptarla, sustituirla por otra etiqueta o crear una
        nueva— y, opcionalmente, pedir a KAFU que recuerde su decisión.
        """
        self._limpiar_widgets_sugerencias()
        self.filas_sugerencias = []

        ruta = elemento.get("ruta", "")
        ya_asignadas = set(self.gestor_etiquetas.obtener_etiquetas(ruta))

        sugerencias = self.motor_sugerencias.sugerir_clasificacion(elemento)
        sugerencias_nuevas = [s for s in sugerencias if s.etiqueta not in ya_asignadas]

        if not sugerencias_nuevas:
            tk.Label(
                self.frame_sugerencias,
                text="Sin sugerencias nuevas para este elemento.",
                font=("Helvetica", 9),
                fg="gray",
                justify=tk.LEFT,
                anchor="w",
                wraplength=290,
            ).pack(anchor="w")
            self.boton_aplicar_sugerencias.config(state=tk.DISABLED)
            return

        etiquetas_existentes = self.gestor_etiquetas.obtener_todas_las_etiquetas()

        for sugerencia in sugerencias_nuevas:
            self._crear_fila_sugerencia(sugerencia, etiquetas_existentes)

        self.boton_aplicar_sugerencias.config(state=tk.NORMAL)

    def _crear_fila_sugerencia(self, sugerencia, etiquetas_existentes):
        """Dibuja una sugerencia como fila editable e independiente.

        Cada fila deja que el usuario: acepte la sugerencia tal cual
        (casilla "Aplicar"), la sustituya por otra etiqueta ya existente o
        escriba una completamente nueva (el desplegable admite texto
        libre), y opcionalmente marque "Recordar esta decisión para
        documentos similares" para que KAFU aprenda una regla reutilizable.
        Rechazar una sugerencia es tan simple como dejar su casilla sin
        marcar: no se aplica nada que el usuario no haya confirmado.
        """
        fila = tk.Frame(self.frame_sugerencias)
        fila.pack(anchor="w", fill=tk.X, pady=(0, 8))

        # Cada fila deja claro el tipo de evidencia (hecho objetivo hoy;
        # interpretación de IA cuando exista) junto con la confianza y el
        # motivo, para que el usuario siempre sepa de dónde viene la
        # propuesta y nunca la confunda con una clasificación ya hecha.
        texto_explicacion = (
            f"{sugerencia.tipo_evidencia.etiqueta_legible} · "
            f"confianza {sugerencia.confianza.value}\n{sugerencia.motivo}"
        )
        tk.Label(
            fila,
            text=texto_explicacion,
            font=("Helvetica", 8),
            fg="gray",
            justify=tk.LEFT,
            anchor="w",
            wraplength=280,
        ).pack(anchor="w")

        controles = tk.Frame(fila)
        controles.pack(anchor="w", fill=tk.X, pady=(2, 0))

        aceptar_var = tk.BooleanVar(value=False)
        tk.Checkbutton(controles, text="Aplicar", variable=aceptar_var).pack(side=tk.LEFT)

        valor_var = tk.StringVar(value=sugerencia.etiqueta)
        combo = ttk.Combobox(
            controles,
            textvariable=valor_var,
            values=etiquetas_existentes,
            width=16,
        )
        combo.pack(side=tk.LEFT, padx=(4, 0))

        recordar_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            fila,
            text="Recordar esta decisión para documentos similares",
            variable=recordar_var,
            justify=tk.LEFT,
            anchor="w",
            wraplength=280,
        ).pack(anchor="w", pady=(2, 0))

        self.filas_sugerencias.append(
            {
                "sugerencia": sugerencia,
                "aceptar": aceptar_var,
                "valor": valor_var,
                "recordar": recordar_var,
            }
        )

    def _limpiar_widgets_sugerencias(self):
        for widget in self.frame_sugerencias.winfo_children():
            widget.destroy()

    def _limpiar_seccion_sugerencias(self):
        self._limpiar_widgets_sugerencias()
        self.filas_sugerencias = []
        self.boton_aplicar_sugerencias.config(state=tk.DISABLED)

    def _on_aplicar_sugerencias(self):
        """Asigna únicamente las filas marcadas como "Aplicar", con el
        valor que tenga en ese momento su etiqueta (que puede haber sido
        sustituida por otra existente o por una nueva creada al vuelo).

        El usuario conserva siempre el control absoluto: nada se asigna
        que no haya sido marcado explícitamente, y KAFU solo aprende una
        regla nueva cuando el usuario activa "Recordar" en esa fila.
        """
        if self.elemento_seleccionado is None:
            return

        ruta = self.elemento_seleccionado.get("ruta")
        if not ruta:
            return

        se_aplico_alguna = False
        for fila in self.filas_sugerencias:
            if not fila["aceptar"].get():
                continue

            etiqueta_final = fila["valor"].get().strip()
            if not etiqueta_final:
                continue

            self.gestor_etiquetas.anadir_etiqueta(ruta, etiqueta_final)
            se_aplico_alguna = True

            if fila["recordar"].get():
                self._aprender_regla_desde_sugerencia(
                    fila["sugerencia"], self.elemento_seleccionado, etiqueta_final
                )

        if not se_aplico_alguna:
            return

        self._actualizar_seccion_etiquetas(ruta)
        self._actualizar_seccion_sugerencias(self.elemento_seleccionado)

    def _aprender_regla_desde_sugerencia(self, sugerencia, elemento, etiqueta_final):
        """Convierte una decisión del usuario en una regla reutilizable.

        Usa el criterio objetivo en el que se basó la sugerencia original
        (por ejemplo, la extensión o la carpeta contenedora) para que la
        regla se pueda reconocer en documentos equivalentes en el futuro.
        Si la sugerencia no tenía un criterio propio (por ejemplo, venía
        del tipo de elemento o de las etiquetas ya existentes), se recurre
        a una señal local igualmente objetiva del propio elemento
        (extensión o, en su defecto, carpeta contenedora).
        """
        criterio = sugerencia.criterio or self._inferir_criterio_por_defecto(elemento)
        if criterio is None:
            return

        tipo_criterio, valor_criterio = criterio
        self.gestor_reglas_aprendidas.aprender_regla(
            tipo_criterio, valor_criterio, etiqueta_final
        )

    def _inferir_criterio_por_defecto(self, elemento):
        nombre = elemento.get("nombre", "")
        ruta = elemento.get("ruta", "")

        if not elemento.get("es_carpeta"):
            _, extension = os.path.splitext(nombre)
            if extension:
                return ("extension", extension.lower())

        carpeta_contenedora = os.path.basename(os.path.dirname(ruta))
        if carpeta_contenedora:
            return ("carpeta", carpeta_contenedora)

        return None


def iniciar_interfaz():
    ventana_raiz = tk.Tk()
    KafuApp(ventana_raiz)
    ventana_raiz.mainloop()
