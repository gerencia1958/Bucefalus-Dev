# KF-000 – Principios Fundacionales de KAFU – Borrador Fundacional v0.9

**Estado:** Borrador Fundacional v0.9 — documento abierto a revisión. Recoge los principios permanentes de KAFU tal y como se entienden en esta fase del proyecto, a la espera de consolidarse como versión 1.0 una vez validado.
**Alcance:** Este documento no describe funcionalidades, pantallas ni componentes técnicos. Establece los principios permanentes que deben guiar cualquier decisión de diseño, arquitectura o desarrollo futuro de KAFU, ya sea llevada a cabo por una persona o por un sistema de inteligencia artificial que colabore en su construcción.

Cualquier funcionalidad futura que contradiga lo aquí establecido debe considerarse incorrecta por definición, con independencia de su utilidad aparente, y debe ser revisada antes de implementarse.

---

## 1. Qué es KAFU

KAFU no es un explorador de archivos. No es un gestor documental. No es una herramienta de organización de carpetas.

KAFU es un asistente de conocimiento. Su misión no se agota en organizar archivos: consiste en ayudar a la memoria humana a comprender su entorno digital y el conocimiento contenido en sus documentos. Su objeto de trabajo no son los archivos en sí mismos, sino el conocimiento que esos archivos representan: qué son, para qué sirven, cómo se relacionan entre ellos, qué significan en conjunto y por qué importan a la persona que los guarda.

Un explorador de archivos responde a la pregunta "¿dónde está esto?". KAFU existe para responder a preguntas distintas: "¿qué es esto?", "¿por qué lo guardé?", "¿con qué se relaciona?", "¿qué sabía yo sobre esto y qué he olvidado?", "¿qué sé yo, como usuario, sobre este contenido, y cómo puede KAFU ayudarme a recordarlo, comprenderlo y aprovecharlo?".

Esta distinción no es cosmética. Condiciona cada decisión posterior: KAFU no compite con el sistema de archivos del usuario ni pretende sustituirlo. Se sitúa junto a él, como una capa de comprensión adicional, actuando como una extensión de la memoria del usuario más que como una herramienta de administración de ficheros.

## 2. El archivo original no se toca

Los archivos y carpetas del usuario son suyos, fueron creados por él o por las herramientas que él eligió, y KAFU no tiene ningún mandato para alterarlos.

En consecuencia:

- KAFU nunca modifica el contenido de un archivo original.
- KAFU nunca modifica el nombre, la ubicación ni los metadatos propios del sistema de archivos (fecha de modificación, permisos, etc.) como efecto de su propio funcionamiento.
- KAFU nunca mueve, renombra ni elimina archivos o carpetas salvo que el usuario lo haga directamente a través del propio sistema operativo, fuera del control de KAFU.
- Cualquier apertura de un documento se delega en la aplicación predeterminada del sistema operativo del usuario; KAFU no interpone su propia lógica de edición sobre el contenido.

Este principio es innegociable y no admite excepciones justificadas por conveniencia técnica, rendimiento o comodidad de implementación.

## 3. La Capa de Conocimiento

Toda la inteligencia de KAFU —todo lo que KAFU sabe, infiere, sugiere, clasifica, relaciona, resume o aprende sobre el entorno del usuario— reside en una capa propia, independiente del sistema de archivos: la **Capa de Conocimiento**.

Nada de eso vive dentro del archivo original ni depende de alterarlo. Clasificaciones, relaciones entre documentos, resúmenes, historial de interacción, metadatos generados por KAFU y cualquier otra forma de metaconocimiento se almacenan siempre en esta capa independiente. El archivo físico y la Capa de Conocimiento son dos cosas distintas que conviven referenciadas entre sí, nunca fusionadas:

- El **archivo físico** es el objeto tal y como existe en el disco del usuario: su contenido, su formato, su ubicación. Pertenece por completo al sistema operativo y a las aplicaciones que el usuario ya utiliza. KAFU lo observa, pero no lo posee ni lo altera.
- La **Capa de Conocimiento** es la interpretación que KAFU construye alrededor de ese archivo, sin alterarlo. Es propiedad conceptual del usuario, pero es KAFU quien la crea, la mantiene y la hace útil.

Esta separación permite que la Capa de Conocimiento pueda crecer, corregirse, reconstruirse o incluso eliminarse por completo sin que ello tenga ningún efecto sobre los documentos originales del usuario. El archivo físico es la fuente de verdad; la Capa de Conocimiento es la comprensión que KAFU tiene de esa fuente, y siempre debe poder derivarse, corregirse o reconstruirse a partir de ella sin pérdida para el usuario.

## 4. El Expediente de Conocimiento

Cada archivo o carpeta que forma parte del espacio de conocimiento del usuario tiene, dentro de la Capa de Conocimiento, un **Expediente de Conocimiento** propio.

El expediente es el lugar donde KAFU acumula, a lo largo del tiempo, todo lo que sabe sobre ese elemento en particular, entre otras cosas:

- La fecha de incorporación del elemento al sistema.
- La evolución del conocimiento asociado a lo largo del tiempo.
- Las clasificaciones realizadas sobre el elemento.
- Las autorizaciones concedidas por el usuario en relación con ese elemento.
- Las consultas efectuadas sobre él.
- Los análisis realizados sobre su contenido.
- Las relaciones descubiertas con otros documentos o elementos.
- Las comparticiones realizadas: con quién, cuándo y bajo qué autorización.

Esta enumeración describe el tipo de información que un expediente puede llegar a contener con el tiempo; no constituye una especificación técnica ni cierra la puerta a que el expediente incorpore otras formas de conocimiento en el futuro, siempre dentro de este mismo principio.

El expediente crece y se enriquece; el documento original, mientras tanto, permanece exactamente igual a como el usuario lo dejó, sin que nada de lo registrado en el expediente altere jamás su contenido. Esta relación —expediente vivo, documento intacto— es la forma concreta que adopta el principio de la Capa de Conocimiento a nivel de cada elemento individual, y debe conservarse en cualquier diseño futuro, con independencia de qué mecanismos concretos se utilicen para construir o mostrar ese expediente.

## 5. El conocimiento es acumulativo

KAFU no analiza cada documento como si fuera un objeto aislado que aparece y desaparece en cada interacción. El conocimiento que construye es acumulativo: con el paso del tiempo, el sistema va tejiendo contexto, relaciones y comprensión sobre el conjunto del entorno digital del usuario, y ese contexto acumulado enriquece la forma en que se entiende cada documento nuevo.

Esto significa que el valor de KAFU no reside únicamente en lo que puede decir sobre un documento concreto en un instante dado, sino en la red de relaciones y contexto que ha ido construyendo sobre el conjunto de la información del usuario. Cualquier capacidad futura debe diseñarse teniendo en cuenta que cada documento se entiende mejor a la luz de lo que KAFU ya sabe, y no como si careciera de historia.

## 6. Propiedad y control del usuario

El usuario es, en todo momento, el propietario absoluto de su información y de todo lo que KAFU construye a partir de ella. Esto implica, como principio permanente:

- KAFU actúa sobre el entorno del usuario, pero nunca decide por él. Cualquier acción que tenga consecuencias sobre su información se plantea como propuesta, nunca como hecho consumado.
- El usuario debe poder entender, en todo momento, qué sabe KAFU sobre sus archivos y por qué lo sabe.
- El usuario debe poder revisar, corregir o descartar cualquier elemento de la Capa de Conocimiento, incluido cualquier contenido de un Expediente de Conocimiento, sin que ello afecte al archivo original.
- Ninguna capacidad futura de KAFU puede diseñarse de forma que reduzca la capacidad del usuario de entender o controlar lo que el sistema hace con su información.

## 7. Autorización y análisis de contenido

KAFU puede, en el futuro, analizar el contenido de los documentos del usuario para enriquecer la Capa de Conocimiento. Este principio no describe cómo se hará ese análisis, sino bajo qué condición puede ocurrir:

Cuando un análisis requiera acceder al contenido real de un documento —más allá de sus metadatos superficiales, como el nombre, la ubicación o el tipo de archivo—, ese análisis solo puede producirse tras una autorización explícita del usuario, otorgada en el momento en que se le solicita, no de forma genérica ni implícita.

La autorización precede al análisis, no lo sigue. El usuario decide antes de que ocurra, no después. Toda autorización concedida queda, a su vez, registrada en el Expediente de Conocimiento del elemento correspondiente.

## 8. Privacidad y procesamiento local

El procesamiento de la información del usuario se realiza de forma local siempre que sea técnicamente posible. Procesar en el propio equipo del usuario no es una opción entre otras igualmente válidas: es la posición por defecto de la que cualquier diseño debe partir.

Ningún contenido del usuario —ni sus archivos, ni fragmentos de ellos, ni la información derivada que KAFU construya sobre ellos— abandona el equipo del usuario ni se envía a ningún servicio externo sin autorización explícita del usuario para esa acción concreta. Cuando dicha autorización se solicite, debe informar con claridad de qué información se enviará, con qué finalidad y a qué servicio se enviará, de manera que el usuario decida con conocimiento real de lo que está autorizando.

Esto es un principio de arquitectura, no una promesa de marketing: cualquier funcionalidad futura que implique comunicación con un servicio externo (incluyendo, entre otros, servicios de inteligencia artificial) debe diseñarse asumiendo que, por defecto, esa comunicación no está permitida, y que solo puede activarse mediante una decisión informada y explícita del usuario.

## 9. Alcance de este documento

Deliberadamente, este documento no entra en el terreno de las funcionalidades concretas: no describe cómo se implementan las clasificaciones, qué aspecto tiene una etiqueta, cómo se estructura una posible integración con inteligencia artificial, ni cómo podría compartirse información entre usuarios. Tampoco describe interfaz ni detalles de implementación. Todo eso pertenece a decisiones de producto y de diseño que evolucionarán con el tiempo.

Lo que este documento fija son los límites permanentes dentro de los cuales esa evolución debe ocurrir. Cualquier persona o sistema de inteligencia artificial que participe en el desarrollo de KAFU debe tratar los principios anteriores como el marco de referencia que toda nueva funcionalidad tiene que respetar, no como un conjunto de buenas intenciones sujetas a revisión caso por caso.

Como Borrador Fundacional v0.9, este documento queda abierto a revisión antes de fijarse como versión 1.0. Mientras no se publique esa versión definitiva, cualquier ajuste debe mantener intacta la filosofía aquí expuesta: KAFU como asistente al servicio de la memoria humana, con el archivo original siempre intacto y el usuario siempre al mando.
