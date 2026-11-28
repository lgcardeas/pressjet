import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

const source = (file: string): string => fileURLToPath(new URL(`./src/${file}`, import.meta.url));

export default defineConfig({
  resolve: {
    alias: [
      { find: /^pressjet\/jsx-runtime$/, replacement: source("jsx-runtime.ts") },
      { find: /^pressjet\/jsx-dev-runtime$/, replacement: source("jsx-dev-runtime.ts") },
      { find: /^pressjet\/template$/, replacement: source("template.ts") },
      { find: /^pressjet\/local$/, replacement: source("local.ts") },
      { find: /^pressjet$/, replacement: source("index.ts") },
    ],
  },
  test: {
    include: ["test/**/*.test.{ts,tsx}"],
    testTimeout: 30_000,
  },
});
