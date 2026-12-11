import { defineConfig } from "vite";

// `base` se ajusta en la fase 4, cuando se decida la ruta de publicación en GitHub Pages.
export default defineConfig({
  build: {
    target: "es2022",
  },
});
