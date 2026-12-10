import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The built app goes to ../run/, which GitHub Pages serves next to the home
// page. Relative paths let it work from any folder.
export default defineConfig({
  plugins: [react()],
  base: "./",
  build: { outDir: "../run", emptyOutDir: true },
  // the dev server may read ../db/model_groups.json, which the list imports
  server: { fs: { allow: [".."] } },
});
