import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const raizWeb = fileURLToPath(new URL("..", import.meta.url));
const origen = path.resolve(raizWeb, "..", "data", "public");
const destino = path.resolve(raizWeb, "public", "data");

if (!fs.existsSync(origen)) {
  console.error(`No existe ${origen}. Genera antes data/public con el pipeline.`);
  process.exit(1);
}

fs.rmSync(destino, { recursive: true, force: true });
fs.mkdirSync(path.dirname(destino), { recursive: true });
fs.cpSync(origen, destino, { recursive: true });
console.log(`Datos copiados a ${destino}`);
