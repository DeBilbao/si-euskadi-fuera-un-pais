# Metodología

> Cómo se coloca a Euskadi en un ranking de países sin hacer trampas.
> Este documento manda sobre cualquier decisión de cálculo. Si el código y este texto no coinciden, se corrige el código o se actualiza este texto con una entrada en `DECISIONES.md`.

## 1. El problema

Los datos de Euskadi salen de fuentes **regionales** (Eurostat, Eustat). Los de los países salen de fuentes **nacionales o mundiales** (Banco Mundial, OCDE). Aunque dos indicadores se llamen igual, pueden medirse de forma distinta: otra encuesta, otra moneda, otro año base. Comparar directamente puede llevar a conclusiones falsas.

Por eso cada indicador declara en `config/indicadores.yaml` **cómo** se hace comparable. Hay tres casos.

## 2. Métodos de ajuste

### 2.1 `ninguno` — misma definición en ambas fuentes

Se usa el valor de Euskadi tal cual. Válido cuando la definición es idéntica o casi (esperanza de vida, fecundidad, población, gasto en I+D sobre el PIB) **y** el control de coherencia (§4) sale bien.

También es el caso ideal cuando una sola fuente da a la vez Euskadi y los países con el mismo método (el IDH subnacional de Global Data Lab, cuyo valor nacional coincide con el IDH oficial del PNUD).

### 2.2 `ratio` — ancla nacional por cociente

Para magnitudes en las que importa la proporción (PIB per cápita):

```
valor_Euskadi_comparable = valor_España_fuente_mundial × (valor_Euskadi_regional / valor_España_regional)
```

En palabras: se toma cuánto está Euskadi por encima o por debajo de España **dentro de la fuente regional**, y se aplica esa misma proporción al dato de España **en la fuente mundial**. Así Euskadi queda expresada en las mismas unidades que el resto de países (por ejemplo, dólares internacionales en paridad de poder adquisitivo).

Ejemplo ilustrativo (cifras inventadas): si en Eurostat Euskadi tiene un PIB per cápita un 25 % superior a España, y el Banco Mundial da a España 50.000 $ PPA, el valor comparable de Euskadi es 62.500 $ PPA.

### 2.3 `diferencia` — ancla nacional por diferencia

Para tasas en porcentaje, donde importa la distancia en puntos (tasa de paro, tasa de empleo):

```
valor_Euskadi_comparable = valor_España_fuente_mundial + (valor_Euskadi_regional − valor_España_regional)
```

### 2.4 Supuesto y límite

El ancla nacional supone que la diferencia entre Euskadi y España es la misma en ambas fuentes. Es un supuesto razonable y habitual, pero es un supuesto: la ficha de cada indicador lo dice expresamente cuando se aplica.

## 3. Años

1. **Año de referencia**: el último año con dato de Euskadi en la fuente regional.
2. Para el ranking, cada país usa su dato de ese mismo año.
3. Si a un país le falta ese año, se usa su dato de **hasta dos años antes** y se marca `anio_sustituto: true` (se muestra con un símbolo en el gráfico).
4. Si tampoco hay dato, el país queda fuera de ese ranking. El total `M` del "puesto N de M" cuenta solo los países incluidos.
5. Con ajuste `ratio` o `diferencia`, el dato de España en la fuente mundial debe ser del **mismo año** que el de referencia. Si no existe, se usa el último año común a las tres series (Euskadi, España regional, España mundial) y ese año pasa a ser el de referencia.
6. **Inicio de la serie histórica**: para cada universo se calcula el total de países incluidos en cada año. La serie empieza en el **primer año en que ese total alcanza al menos el 50 % del total del año más reciente**. Los años anteriores se descartan para no comparar rankings formados por muy pocos países. El JSON guarda el año de inicio, el total de ese año, el total del año más reciente y el umbral en `serie_puesto.inicio`.

## 4. Control de coherencia

Para cada indicador se compara **el valor de España** en la fuente regional y en la mundial (mismo año):

```
diferencia_pct = |España_regional − España_mundial| / España_mundial × 100
```

| Estado | Condición (por defecto) | Consecuencia |
| --- | --- | --- |
| `ok` | diferencia ≤ 5 % | Se publica |
| `aviso` | 5 % < diferencia ≤ 15 % | Se publica con advertencia visible |
| `bloqueo` | diferencia > 15 % | No se publica hasta revisar el método |

Con ajuste `ratio` o `diferencia`, este control no bloquea (el ajuste ya corrige el desnivel), pero el valor se muestra en la ficha técnica. Los umbrales se pueden ajustar por indicador en el YAML.

En indicadores medidos con unidades distintas en cada fuente (por ejemplo PPS de la UE frente a dólares PPA), el control no aplica y se marca `no_aplica`.

Si en el año de referencia falta el dato de España en la fuente mundial, el control se calcula en el **último año común** a las dos fuentes (España regional y España mundial) y el JSON indica ese año en `control_coherencia.anio`. Si no hay ningún año común, se marca `no_aplica`.

## 5. Universos de comparación

| Universo | Definición | Origen de la lista |
| --- | --- | --- |
| `mundo` | Economías del Banco Mundial que son países (se excluyen los agregados: regiones, grupos de renta, "mundo") | Metadatos de país del Banco Mundial: excluir los que tienen `region.id == "NA"` |
| `ue27` | Los 27 Estados miembros actuales | Lista fija en `config/universos.yaml` |
| `ocde` | Los países miembros de la OCDE | Lista fija en `config/universos.yaml`, verificada contra la OCDE |
| filtro `tamano_parecido` | Países del universo elegido con población entre 1 y 10 millones | Población del Banco Mundial del año de referencia |

España **siempre** aparece en el ranking como un país más. Euskadi se inserta como un elemento adicional; el total `M` incluye a Euskadi (por ejemplo, "puesto 18 de 191": 190 países más Euskadi).

## 6. Ranking

- Orden según `sentido`: `mas_es_mejor` (descendente), `menos_es_mejor` (ascendente) y `neutral` (descendente, por tamaño o magnitud, sin lenguaje de "mejor/peor").
- **Empates**: mismo puesto para valores iguales al nivel de precisión publicado (ranking "1, 2, 2, 4").
- **Vecinos**: el país inmediatamente por delante y el inmediatamente por detrás de Euskadi **con un valor distinto**. Los países que comparten puesto con Euskadi no son vecinos: se publican aparte en la lista `empatados`, para que la frase pueda decir «empatada con…».
- **Sin vecino**: si Euskadi es la primera o la última del ranking, o todos los demás países están empatados con ella, el vecino correspondiente se omite.
- Precisión publicada: definida por indicador (`decimales`). El ranking se calcula con el valor redondeado a esa precisión, para que lo que se ve y el puesto coincidan.

## 7. Lo que no se hace

- No se crean índices compuestos propios ni se suman indicadores.
- No se publican predicciones ni estimaciones propias más allá del ajuste por ancla nacional.
- No se usan fuentes sin licencia abierta.
- No se mezclan años distintos sin marcarlos.

## 8. Versionado del método

La versión del método está en `data/public/manifest.json` (`version_metodo`). Cualquier cambio de este documento que afecte a cifras sube la versión y se explica en `docs/DECISIONES.md`.
