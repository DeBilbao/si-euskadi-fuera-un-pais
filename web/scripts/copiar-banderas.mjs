import { cpSync, existsSync, mkdirSync, readdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const raizWeb = fileURLToPath(new URL("..", import.meta.url));
const origen = path.join(raizWeb, "node_modules", "flag-icons", "flags", "4x3");
const destino = path.join(raizWeb, "public", "banderas");

if (!existsSync(origen)) {
  throw new Error(
    "Falta node_modules/flag-icons. Ejecuta `npm install` antes de construir la web.",
  );
}

mkdirSync(destino, { recursive: true });
let copiadas = 0;
for (const fichero of readdirSync(origen)) {
  if (!fichero.endsWith(".svg")) continue;
  cpSync(path.join(origen, fichero), path.join(destino, fichero));
  copiadas += 1;
}

const licencia = path.join(raizWeb, "node_modules", "flag-icons", "LICENSE");
if (existsSync(licencia)) {
  cpSync(licencia, path.join(destino, "LICENCIA-flags.txt"));
}

console.log(`Banderas copiadas: ${copiadas}`);
