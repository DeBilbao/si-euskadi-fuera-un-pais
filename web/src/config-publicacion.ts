/**
 * Ajustes de publicación de la web.
 *
 * `NOINDEX` es el único interruptor de indexación: mientras esté en `true`,
 * cada página lleva `<meta name="robots" content="noindex">` y el `robots.txt`
 * generado bloquea a los buscadores. Al cerrar la fase 5 (revisión del euskera
 * y de la metodología) se cambia a `false` y desaparecen ambos.
 */
export const NOINDEX = true;
