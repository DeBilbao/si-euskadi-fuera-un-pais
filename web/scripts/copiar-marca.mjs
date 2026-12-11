import { copyFileSync, mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const raizWeb = fileURLToPath(new URL("..", import.meta.url));
const origen = path.join(raizWeb, "src", "marca");
const destino = path.join(raizWeb, "public");

const publicados = [
  "favicon.ico",
  "favicon.svg",
  "favicon-16.png",
  "favicon-32.png",
  "apple-touch-icon.png",
  "icon-192.png",
  "icon-512.png",
];

mkdirSync(destino, { recursive: true });
for (const fichero of publicados) {
  copyFileSync(path.join(origen, fichero), path.join(destino, fichero));
}

// Rutas relativas al propio manifiesto: funcionan igual en la raíz y en GitHub Pages.
const manifiesto = {
  name: "Si Euskadi fuera un país",
  short_name: "Si Euskadi",
  lang: "es",
  start_url: "./",
  scope: "./",
  display: "standalone",
  background_color: "#FFFFFF",
  theme_color: "#0E5A3A",
  icons: [
    { src: "icon-192.png", sizes: "192x192", type: "image/png" },
    { src: "icon-512.png", sizes: "512x512", type: "image/png" },
  ],
};
writeFileSync(
  path.join(destino, "manifest.webmanifest"),
  `${JSON.stringify(manifiesto, null, 2)}\n`,
  "utf8",
);

console.log(`Marca copiada: ${publicados.length} iconos y manifest.webmanifest`);
