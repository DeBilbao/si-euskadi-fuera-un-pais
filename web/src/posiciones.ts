import type { Pais } from "./datos";

export function posiciones(paises: Pais[]): Map<string, number> {
  const resultado = new Map<string, number>();
  let posicion = 1;
  for (let indice = 0; indice < paises.length; indice += 1) {
    const pais = paises[indice];
    if (!pais) continue;
    const anterior = paises[indice - 1];
    if (indice === 0 || !anterior || pais.valor !== anterior.valor) {
      posicion = indice + 1;
    }
    resultado.set(pais.iso3, posicion);
  }
  return resultado;
}
