import {
  formatearValor,
  nombrePais,
  type Paises,
  type Texto,
  type UniversoId,
  type Vecino,
} from "../datos";
import { formatear, textos, type Locale } from "../i18n";

export interface DatosFrase {
  valor: number;
  anio: number;
  puesto: number;
  total: number;
  anterior: Vecino | null;
  siguiente: Vecino | null;
  empatados: Vecino[];
}

export function fraseResumen(
  locale: Locale,
  indicador: { unidad: Texto; decimales: number },
  datos: DatosFrase,
  universo: UniversoId,
  paises: Paises | undefined,
): string {
  const t = textos(locale);
  const base = formatear(t.frase.con, {
    valor: formatearValor(datos.valor, indicador.decimales, locale),
    unidad: indicador.unidad[locale],
    anio: datos.anio,
    puesto: datos.puesto,
    total: datos.total,
    universo: t.inicio.universos[universo],
  });

  const empatados = datos.empatados.map((vecino) => nombrePais(vecino.iso3, locale, paises));
  if (empatados.length > 0) {
    return base + formatear(t.frase.empatada, { paises: empatados.join(", ") });
  }

  const anterior = datos.anterior ? nombrePais(datos.anterior.iso3, locale, paises) : null;
  const siguiente = datos.siguiente ? nombrePais(datos.siguiente.iso3, locale, paises) : null;
  if (anterior && siguiente) {
    return base + formatear(t.frase.entre, { anterior, siguiente });
  }
  if (anterior) {
    return base + formatear(t.frase.porDetras, { pais: anterior });
  }
  if (siguiente) {
    return base + formatear(t.frase.porDelante, { pais: siguiente });
  }
  return base + t.frase.punto;
}
