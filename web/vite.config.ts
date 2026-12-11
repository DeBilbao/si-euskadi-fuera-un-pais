import { defineConfig } from "vite";

import { rutasHtml } from "./scripts/rutas-html";

// `base` se ajusta en la fase 4, cuando se decida la ruta de publicación en GitHub Pages.
export default defineConfig({
  plugins: [rutasHtml()],
  build: {
    target: "es2022",
  },
});
