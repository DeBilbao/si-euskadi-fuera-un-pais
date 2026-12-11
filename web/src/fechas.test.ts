import { describe, expect, it } from "vitest";

import { formatearFecha, formatearFechaEuskera, sufijoAnioEuskera } from "./fechas";

describe("sufijoAnioEuskera", () => {
  it.each([
    [2020, "ko"],
    [2021, "eko"],
    [2024, "ko"],
    [2025, "eko"],
    [2026, "ko"],
    [2010, "eko"],
    [2030, "eko"],
    [2000, "ko"],
  ])("devuelve el sufijo correcto para %i", (anio, sufijo) => {
    expect(sufijoAnioEuskera(anio)).toBe(sufijo);
  });
});

describe("formatearFechaEuskera", () => {
  it.each([
    ["2026-12-11", "2026ko abenduaren 11"],
    ["2021-01-05", "2021eko urtarrilaren 5"],
    ["2030-03-10", "2030eko martxoaren 10"],
    ["2024-05-01", "2024ko maiatzaren 1"],
    ["2025-06-30", "2025eko ekainaren 30"],
    ["2010-10-10", "2010eko urriaren 10"],
  ])("formatea %s como %s", (iso, esperado) => {
    expect(formatearFechaEuskera(iso)).toBe(esperado);
  });
});

describe("formatearFecha", () => {
  it("mantiene la fecha larga en castellano", () => {
    expect(formatearFecha("2026-12-11", "es")).toBe("11 de diciembre de 2026");
  });

  it("usa la regla propia en euskera", () => {
    expect(formatearFecha("2026-12-11", "eu")).toBe("2026ko abenduaren 11");
  });
});
