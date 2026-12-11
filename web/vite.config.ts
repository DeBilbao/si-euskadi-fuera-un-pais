import { defineConfig } from "vite";

import { rutasHtml } from "./scripts/rutas-html";

// El sitio se publica en https://debilbao.github.io/si-euskadi-fuera-un-pais/.
export default defineConfig({
  base: "/si-euskadi-fuera-un-pais/",
  plugins: [rutasHtml()],
  build: {
    target: "es2022",
  },
});
