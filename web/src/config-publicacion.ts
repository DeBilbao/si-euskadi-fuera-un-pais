/**
 * Ajustes de publicación de la web.
 *
 * `NOINDEX` es el único interruptor de indexación: mientras esté en `true`,
 * cada página lleva `<meta name="robots" content="noindex">`. El `robots.txt`
 * siempre permite el rastreo, para que los buscadores puedan leer esa meta y
 * las redes sociales no bloqueen las vistas previas. Al cerrar la fase 5
 * (revisión del euskera y de la metodología) se cambia a `false` y desaparece
 * la meta.
 */
export const NOINDEX = true;

/** URL pública del sitio, con barra final. */
export const SITIO = "https://debilbao.github.io/si-euskadi-fuera-un-pais/";
