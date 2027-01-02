# MEMORY.md — Diario de Estudio

Memoria del proyecto entre sesiones. Máximo ~v50 líneas: resume o elimina 10 que ya no aporte.

## Estado actual
— 1059 productos tras importar C021 y R387–R399. Las 14 fotos restantes de ambas carpetas `Posible igualdad AVH2` ya están en el catálogo. No volver a importar ni añadir los collages.
— Revisor: «Añadir al catálogo local» copia de inmediato, confirma y evita duplicados exactos en la colección. «Revisar y publicar» aplica reemplazos y bajas y sube el proyecto entero a develop. La papelera local requiere confirmación. En accesorios usar género en lugar de tallas y «Sugerir con IA» para marca y color.
— Swatch R051–R054 son combos de caballero ($85.000 × 1,8). Relojes sin género indicado se muestran como Unisex. Los infantiles y digitales marcados `Niños` mantienen su categoría.
— Revisor: `vision.py` valida las respuestas y la caché. Si la IA devuelve datos incompletos o falla la conexión, hace hasta tres intentos por foto (512/768/1024 tokens) sin repetir los análisis correctos.
— Dominio oficial y enlaces de pedidos: https://avh2.vercel.app. Proyecto Vercel `avh2`, producción desde `develop`.
— Intro de 1 s al abrir o recargar. Portada `public/portada.webp` y seis colecciones en `ProductGrid.tsx`.
— 1 de enero: seis relojes sueltos R250–R255 y 47 fichas de `Descargas/Comparar AVH2/` (R256–R271 y GO070–GO100). Se copió una sola toma de los grupos 38–40. No volver a importar la carpeta.
— Cartier R074–R080 con `_caja-cartier` incluyen caja abierta y cerrada; `_digital-alarma` muestra las funciones del reloj. El filtro «Relojes digitales» incluye mixtos y referencias verificadas; usar DIGITAL en nombres nuevos con pantalla digital.
— WhatsApp: `product-links.ts` arma el pedido y la URL por producto y color. `/producto/[slug]/` exporta Open Graph y JSON-LD. `product-pages.ts` genera miniaturas JPEG de 600 × 600 con sharp al compilar; no versionarlas. Validar en WhatsApp después de publicar.
— Revisor: «Cargar renombradas» lee `~/Descargas/catalogo/renombradas/` en lote, con caché CLIP/Qwen3-VL en `~/.local/share/revisor-tenis/` y un Ollama privado por lote. Reutiliza el ejecutable y ONNX Runtime de Nexo. Las sugerencias para REF son editables; nunca deducir precio o tallas por IA.
— Revisor Linux: `python3 herramientas/revisor/revisar.py`. «Revisar y publicar» incluye todo el proyecto, incluso sin lote. «Buscar duplicados» compara varias vistas y muestra la fecha de alta de cada foto en Git, siguiendo renombrados. Las bajas se marcan manualmente.
— Louis Vuitton agrupa `LOUIS VUITTON`, `LUIS VUITTON` y `LV`. Normalizar el nombre visible sin cambiar los archivos.
— Una ficha puede tener varias fotos del mismo color con tallas solapadas: mostrar un solo selector por color y talla, conservando la disponibilidad de las fotos de esa ficha.
— Para nuevas fotos del mismo modelo y color, la última sustituye las anteriores: conservar su precio y sus tallas exactas, sin unir rangos. En el lote del 18 de diciembre, Shox R4 1113 H blanco/azul quedó en 40–44 y Superstar 685 D en 36 y 37.
— Lote del 17 de diciembre: nueve fotos renombradas con color. Vans Hylane tiene solo tallas 39 y 42; se conservaron las dos fotos de New Balance 9060 695 H (36–44 y 40–44).
— Inicio: menú izquierdo (A&V H² y «a tu estilo» en horizontal, Cormorant Garamond y Allura, colecciones y tema), búsqueda y filtros en tiempo real a la derecha. Paneles de 180 ms y cambio de tema de 140 ms. Paleta marfil, azul marino, dorado y verde.
— A&V H²: carpeta `~/Proyectos/avh2`, GitHub `wavymane/avh2`. Formato `TIPO MODELO REF ID_PRECIO_Dama|Caballero|Unisex|Niños|UNICA_color-Tono.jpeg`. `salePrice` en `products.ts` calcula `Product.price` en COP: zapatos y combos (incluidos Invicta R008–R011) ×1,8; manillas ×1,3; gafas e infantiles ×1,5; relojes de adulto base + $40.000; digitales de niño base + $5.000.
— Lote de siete fotos del 16 de diciembre: las referencias 144 D y 425 D quedaron como Alexander McQueen Oversized; Puma 475 H conserva `REF` porque no se confirmó el modelo exacto.
— Se conservaron las ocho fotos de Adidas Fashion Dama con la identificación LK del proveedor y sus colores en una ficha propia. Nike REF 358 H y REF 362 H conservan su referencia y tallas 40–44.
— En «Todo el catálogo» y «Zapatos» se muestran «Para quién», tipo de calzado, talla exacta o rango y guía de tallas. Ocultarlos solo en las colecciones de accesorios.
— El filtro Colores combina tonos de una misma variante con stock; al filtrar por talla, la foto y las opciones de color corresponden a variantes disponibles en esa talla o rango.
— De las 100 fotos revisadas, 50 tienen modelo identificado y las otras 50 usan `MARCA REF número` con su color. Para asignar marca se revisa el zapato, no la caja: REF 540 muestra Puma sobre una caja Nike; REF 753 y REF 1449 muestran Nike.
— El lote de 44 fotos (Adidas Fashion, Yeezy 700, ZX, Amiri, Le Coq Sportif, Nike Kyrie, Zoom, Samba y Samba Jane) ya usa `_color-` y conserva precios y tallas. Subir cambios solo cuando el propietario lo pida explícitamente.
— Se consolidaron 17 grupos del mismo modelo y color, conservando las tallas de todas las fotos del grupo y el precio de la ficha elegida. Jordan Retro 3 1151D, Jordan Retro 3 1156 D y Nike SB Dunk Low Parra 541 H cubren 36–44.
— R1 DUNK LOW 1334 D cubre las tallas 36–44. El propietario confirmó que `R1 DUNK LOW` es Nike y que `AMIRI` se clasifica como marca propia.
— Inventario actualizado: NIKE RETRO1 tiene dos fichas (36–39 y 41–44); JORDAN RETRO1 conserva su propia ficha (40–44).
— `develop` es la rama fija para todos los cambios y la que se debe seleccionar en Vercel.
— La carpeta en `public/` define la colección: `zapatos`, `gafas`, `relojes` (también infantiles), `manillas`, `combos` o `gorras` (precio del archivo). El revisor de calzado trabaja en `public/zapatos/`. `public/imagenes/` solo se consulta en el historial Git para identificar novedades. `pnpm build` regenera `out/`.

## Decisiones (y por qué)
— Por indicación del propietario, `OFF-WHITE` y `OFF WHITE` se clasifican como Nike en este catálogo.
— El prefijo de inventario `LECOQ SPORT` corresponde a la marca «Le Coq Sportif» en las fichas, la búsqueda y el filtro.
— «Botas» reconoce la palabra BOTA/BOTAS y dos modelos confirmados: TIMBERLAND 447 y JORDAN RETRO1 HIGH. No clasificar toda una marca ni todos los tenis de caña alta como botas.
— El filtro «Tipo de calzado» usa `footwearTypeFor`. NIKE COLORES 889 y la foto NIKE ZOOM de 40–43 son guayos confirmados; no extender la excepción a los demás ZOOM. Para guayos futuros, incluir «GUAYO» en el nombre del modelo.
— El favicon se sirve desde `public/favicon/`; al reemplazarlo, actualizar `metadata.icons` en `src/app/layout.tsx` con los primeros 8 caracteres del SHA-256 del PNG en `?v=` para renovar la caché de la pestaña.
— `FilterBar` distingue el título «Filtros» (18 px, icono de 20 px) de sus controles. Reaparece bajo la cabecera al subir con un fundido de 300 ms y un recorrido de 12 px; respeta «Reducir movimiento».
— «Nuevo» señala el último lote de fichas incorporadas. Una ficha que desaparece y reaparece con el mismo modelo y sufijo, pero otro precio o tallas, es una edición, no un alta. El contador es global y el filtro se combina con los demás.
— `ProductBadges.tsx` define los colores por marca (fondo intenso) y categoría (fondo pastel). Las etiquetas sin identificar usan tonos neutros.
— Las fichas muestran marca y categoría por stock en dos etiquetas pequeñas. `displayName` quita D, H, Hombre y NIÑ solo del nombre visible; los archivos, identificadores y claves de agrupación conservan el nombre original.
— La búsqueda en vivo se aplica en `ProductGrid` junto con los filtros; no hay lista paralela de sugerencias. Limpiar la consulta solo restaura los resultados permitidos por los filtros activos.
— El filtro Marca y el buscador usan `src/data/brands.ts`. En este catálogo «A BATHING APE» se clasifica como Nike por indicación del propietario; «BAPE» conserva su propia marca.
— Separar tonos con ` con `, por ejemplo `_color-Blanco con negro con rojo`. `ColorSwatch.tsx` usa todos los tonos para el degradado. NIKE SKATE 36–39 tiene cuatro variantes; NIKE SKATE Hombre 40–44 tiene siete; la ficha 36–44 sigue aparte.
— Las microinteracciones de los controles se centralizan en `globals.css` según `ux-fluida`. En fichas con stock se reserva el espacio de «Pedir ahora» para que seleccionar talla no desplace las filas.
— El interruptor sol/luna sigue al sistema hasta la primera elección manual y la guarda en `catalog-theme`. El fondo y la portada usan una paleta neutra; las muestras de producto conservan sus colores reales.
— La talla exacta y el rango EU filtran solo tallas con stock (cualquier coincidencia dentro del rango inclusivo). Al ordenar por precio, los modelos sin precio van al final en ambos sentidos.
— La guía EU → cm estima la longitud del pie, no la de la plantilla. Usa las tallas numéricas de las fichas y no modifica su stock ni su selección.
— La portada y las fichas comparten `ProductPhoto`: la foto destacada también abre el visor, en lugar de navegar a la ficha.
— En móvil, la cabecera coloca el interruptor junto al nombre, los enlaces en la segunda fila y el buscador debajo. En escritorio conserva una sola fila. La portada destaca ADIDAS SUPERMAGMA 1204; si sale del inventario, muestra el primer modelo disponible.
— `_color-Nombre` agrupa fotos del mismo modelo y precio. NEW BALANCE 1300 tiene dos fichas: 36–39 (cian/blanco, blanco/rosa y blanco/salmón) y «NEW BALANCE 1300 Hombre» 40–44 (negro, azul y gris).
— Categorías según tallas con stock: <36 niños, 36–39 mujer, 40–44 hombre; si hay tallas de ambos grupos adultos, unisex. Buscador y catálogo comparten la categoría.
— La apertura con doble clic corresponde al prototipo; la nueva fase será un frontend Next.js con datos locales.

## Próximos pasos
— Usar `MODELO_PRECIO_TALLAS.jpg`, con precio entero en COP. El guion indica rango inclusivo y la coma separa tallas o rangos. Los campos posteriores no cambian el precio ni el stock.
— Si falta el precio se muestra «Precio por confirmar»; sin tallas con stock, «Sin tallas disponibles».
— «Pedir ahora» abre WhatsApp con modelo, color y talla EU, sin enlace a la foto. El número se configura en `SizeSelector.tsx`.
