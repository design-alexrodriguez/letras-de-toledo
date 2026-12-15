# Letras de Toledo: reglas del proyecto

Proyecto personal de portfolio, no un encargo: una familia tipográfica y un espécimen a partir de las placas de calle del casco histórico de Toledo.

**Pregunta de investigación:** ¿cómo cambia la letra de las calles de Toledo entre generaciones y entre manos, y cómo se convierte eso en una tipografía que no borre a sus autores?

Leer antes de empezar, en `_herramientas/textos`: `LEEME.md` (dónde está todo) y `02-brief/brief.md` (concepto, alcance y fases).

## Cómo trabajar

- Responder y escribir siempre en español, con frases sencillas. También los cierres y las preguntas.
- Todo lo que se proponga tiene que estar relacionado con el diseño.
- Entregar los documentos en **Word**, como archivos en esta carpeta, nunca como artefacto ni en texto (ver «Documentos en Word»).
- Usar enlaces relativos: la carpeta se copia entera a otros ordenadores.
- Antes de un cambio grande (mover carpetas, rehacer un documento, cambiar el concepto), proponer un plan y esperar respuesta.
- No enviar correos ni publicar nada. Se dejan escritos en `05-correos`.

## Datos y fuentes

- **No inventar nada:** ni nombres, ni fechas, ni citas, ni direcciones. Si no hay fuente, escribir «no consta» o preguntar.
- Decir siempre de qué tipo es cada dato:
  1. documento de archivo o publicación;
  2. testimonio (familia, ceramistas);
  3. blog o web sin fuente;
  4. lectura propia de una foto;
  5. hipótesis nuestra.
- Los resúmenes de los buscadores mezclan datos. Citar solo páginas o PDF leídos de verdad, con enlace y página si la hay.
- Si dos fuentes se contradicen, contar las dos. No elegir una en silencio.
- «Autor desconocido» también es un dato. No atribuir una placa solo por parecido.
- Al corregir un dato, buscarlo en todos los documentos, en el kit y en el Excel, y cambiarlo en todos.
- De personas vivas, solo datos profesionales ya publicados.
- Si una web bloquea el acceso (403, 429 o captcha), parar y apuntar qué falta.

## Imágenes y derechos

- `04-fotos-archivo/referencia-blogs-no-publicar`: solo para estudio, no se publica.
- Fotos de archivo con licencia CC BY-NC-ND: sin retocar, con crédito y sin uso comercial.
- Las imágenes ajenas nuevas se guardan con su origen y su licencia apuntados.

## Tipos de placa

| Tipo | Qué es |
|---|---|
| A | Azulejo cuadrado, letra azul a pincel |
| B | Letra negra en relieve |
| C | Chapa metálica |
| D | Letra estrecha oscura, orla azul |
| E | Fondo crema, águila y orla azul |
| F | Otra pieza (números de casa, dedicatorias, propiedad) |

Las placas conocidas tienen código P01-P82, en la hoja «Placas que buscar» de `03-campo/inventario-placas.xlsx`. En la calle se anota el tipo; la época y el autor se deciden después.

## Documentos en Word

Cada documento tiene dos versiones: el Word, que se lee, y el texto (`.md`), con el que trabaja Claude. Los textos están en `_herramientas/textos`, con las mismas carpetas y nombres.

1. Antes de tocar un documento, ejecutar `python word.py --cambios` desde `_herramientas`. Enseña lo corregido a mano en los Word y sus comentarios.
2. Si hay cambios a mano, pasarlos primero al texto. Solo después rehacer ese Word con `python word.py nombre --pisar`.
3. Corregir siempre el texto, nunca el Word directamente, y ejecutar `python word.py`. Rehace solo lo que ha cambiado.
4. En las respuestas, enlazar el Word, no el texto.

- En los textos, los enlaces a otro documento apuntan a su `.md`; el script los convierte en enlaces al Word.
- `estado.json` guarda la huella de cada Word para saber si se ha tocado. No editarlo.

## Archivos

- `01-investigacion/fuentes-pdf` y las fotos originales no se modifican.
- `03-campo/inventario-placas.xlsx` se rellena a mano: no regenerarlo encima. Mirar antes si tiene datos.
- `03-campo/kit-de-campo.pdf` se genera con `_herramientas` (instrucciones en su `LEEME.txt`). Los cambios se hacen en el script, no en el PDF.
- `06-tipografia/analisis/laminas-analisis.pdf` se genera con `_herramientas/laminas/laminas.py` a partir de `letras.json`, solo con fotos propias. Las pruebas con fotos de blogs se quedan en `referencia-blogs-no-publicar`.
- `08-chatgpt/notas` recoge lo que trae ChatGPT. Comprobar cada fuente antes de pasarla a un documento, y apuntar en el documento que la encontró ChatGPT. Sus reglas están en `08-chatgpt/instrucciones-chatgpt.docx`: si cambian las de este archivo, cambiarlas también allí.
- Al crear o mover un documento, actualizar `_herramientas/textos/LEEME.md`. `word.py` se para si encuentra un enlace roto.
- Algunos PDF son escaneados y no tienen texto: hay que leerlos como imagen. Que una búsqueda no encuentre algo en ellos no significa que no esté.
