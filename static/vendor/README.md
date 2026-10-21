# Librerías de terceros (en local)

Todo lo que el navegador necesita vive dentro del proyecto: **no se carga nada desde Internet**.

| Archivo | Librería | Versión | Origen | Licencia |
|---|---|---|---|---|
| `tailwindcss/tailwind-3.4.17.js` | Tailwind CSS (build "Play CDN": genera los estilos en el navegador) | 3.4.17 | https://cdn.tailwindcss.com/3.4.17 | MIT — https://github.com/tailwindlabs/tailwindcss/blob/main/LICENSE |

## Actualizar o cambiar de versión
1. Descarga el archivo nuevo, p. ej. `https://cdn.tailwindcss.com/<versión>`, a `static/vendor/tailwindcss/tailwind-<versión>.js`.
2. Cambia el nombre del archivo en `templates/base.html` (etiqueta `<script src="{% static 'vendor/tailwindcss/…' %}">`).
3. Borra el archivo anterior y actualiza esta tabla.

## Iconos y tipografía
No hay librería de iconos (se usan emojis) ni fuentes externas (se usa la fuente del sistema).

## Producción
Este archivo está pensado para desarrollo y uso interno: compila los estilos en cada página. Para un sitio público con mucho tráfico conviene generar un `.css` estático con el CLI de Tailwind (ejecutable independiente, sin Node), apuntar `base.html` a ese `.css` y quitar el `<script>`.
