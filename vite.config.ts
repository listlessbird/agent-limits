import { cinnamonPackagePlugin } from "./tools/vite/cinnamon-package.ts";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [cinnamonPackagePlugin()],
  publicDir: "packaging",
  build: {
    copyPublicDir: true,
    emptyOutDir: true,
    lib: {
      entry: "src/applet.ts",
      fileName: () => "ai-limits.js",
      formats: ["cjs"],
      name: "aiLimitsApplet",
    },
    outDir: "files/ai-limits@local",
    sourcemap: false,
    target: "es2020",
  },
});
