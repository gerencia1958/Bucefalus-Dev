"""Identidad permanente de KAFU (H-022, Fase 1: Modelo interno).

Implementa el mecanismo de identidad definido en KF-003: cada entidad de
identidad propia (patrón A — Documento, Carpeta, Etiqueta) recibe, en el
momento de su creación, un identificador interno estable y un
identificador visible con el que el usuario la nombra y la busca.

Dos formatos de identificador visible conviven, tal y como fija KF-003
§3:

- Correlativo global por tipo — `PREFIJO-NNNNNN` — para Documento y
  Carpeta.
- Correlativo por familia — `FAMILIA` + tres dígitos, ej. `T001` — para
  Etiqueta, donde la familia la elige libremente el usuario en el
  momento de creación (no hay catálogo cerrado, no se infiere).

En ambos casos el número no se reutiliza jamás, ni siquiera si la
entidad se elimina o se desactiva (KF-001 §5, KF-003 §3).

Este módulo solo gestiona los contadores en memoria. Persistirlos —para
que sobrevivan entre sesiones y no se reinicien nunca— es
responsabilidad de la migración (H-022, Fase 2), no de este módulo.
"""

import uuid


def nuevo_id_interno():
    """Genera un identificador interno nuevo: UUID4, biblioteca estándar.

    Estable de por vida; no se deriva del nombre, la ruta, la fecha ni
    el contenido (KF-001 §3, KF-003 §2). No se usa para ordenar: cada
    entidad conserva su propia fecha para eso.
    """
    return str(uuid.uuid4())


class GeneradorDeCodigosVisibles:
    """Asigna identificadores visibles correlativos, sin repetirlos nunca.

    Mantiene dos tipos de contador, según KF-003 §3:

    - Por tipo de entidad, para Documento y Carpeta —
      `codigo_documento()` / `codigo_carpeta()`.
    - Por familia elegida por el usuario, para Etiqueta —
      `codigo_etiqueta(familia)`.
    """

    def __init__(self):
        self._contador_por_tipo = {}
        self._contador_por_familia = {}

    def codigo_documento(self):
        return self._siguiente_por_tipo("DOC")

    def codigo_carpeta(self):
        return self._siguiente_por_tipo("CAR")

    def codigo_etiqueta(self, familia):
        familia_normalizada = (familia or "").strip().upper()
        if not familia_normalizada:
            raise ValueError(
                "Toda etiqueta necesita una familia para generar su código (KF-003 §3)."
            )
        siguiente = self._contador_por_familia.get(familia_normalizada, 0) + 1
        self._contador_por_familia[familia_normalizada] = siguiente
        return f"{familia_normalizada}{siguiente:03d}"

    def _siguiente_por_tipo(self, prefijo):
        siguiente = self._contador_por_tipo.get(prefijo, 0) + 1
        self._contador_por_tipo[prefijo] = siguiente
        return f"{prefijo}-{siguiente:06d}"

    def registrar_codigo_existente(self, codigo_visible):
        """Ajusta el contador correspondiente a partir de un código ya
        asignado (por ejemplo, al recargar entidades desde disco), para
        que el próximo código generado nunca colisione con uno anterior.

        No genera nada nuevo: solo evita que, tras reiniciar KAFU, se
        vuelva a repartir un número ya usado.
        """
        if "-" in codigo_visible:
            prefijo, numero_texto = codigo_visible.split("-", 1)
            contador = self._contador_por_tipo
        else:
            prefijo, numero_texto = codigo_visible[:-3], codigo_visible[-3:]
            contador = self._contador_por_familia

        try:
            numero = int(numero_texto)
        except ValueError:
            return

        if numero > contador.get(prefijo, 0):
            contador[prefijo] = numero
