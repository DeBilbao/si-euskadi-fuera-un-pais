# Marca de «Si Euskadi fuera un país»

Logo elegido: propuesta A, «Barra y punto». Diseño propio del proyecto, sin licencias de terceros.

## Ficheros

| Fichero | Uso |
| --- | --- |
| `logo-marca.svg` | Marca en tamaño grande (132 × 44). Para la página de metodología, el README o imágenes para redes. |
| `logo-marca-cabecera.svg` | Marca simplificada para la cabecera (54 × 18), junto al nombre en texto. |
| `favicon.svg` | Favicon principal (navegadores modernos). |
| `favicon-pequeno.svg` | Versión simplificada, solo como origen del PNG de 16 px. |
| `favicon.ico` | 16 y 32 px, para navegadores antiguos. |
| `favicon-16.png`, `favicon-32.png` | Favicons en PNG. |
| `apple-touch-icon.png` | 180 × 180, icono al añadir la web a la pantalla de inicio en iPhone/iPad. |
| `icon-192.png`, `icon-512.png` | Iconos para el manifiesto web (Android). |
| `skyline-capitales.svg` | Guggenheim, Peine del Viento y torre de Santa María para las imágenes Open Graph. No se modifica el dibujo. |
| `vista-previa-marca.png` | Solo referencia visual; no se publica. |

## Colores

| Uso | Color |
| --- | --- |
| Verde principal (relleno, punto, fondo del favicon) | `#0E5A3A` |
| Pista vacía de la barra | `#DCE7E1` |
| Blanco | `#FFFFFF` |

## Cabecera

La marca de cabecera va a la izquierda, seguida del nombre en texto HTML (no dentro del SVG), con la misma tipografía de la web:

`Si Euskadi fuera un país`, con «Euskadi» en el verde principal, peso 700.

## Etiquetas HTML de los favicons

```html
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/manifest.webmanifest">
```

Las rutas deben llevar delante la base de GitHub Pages cuando se publique (fase 4).
