import resolve from "@rollup/plugin-node-resolve";
import terser from "@rollup/plugin-terser";
import typescript from "@rollup/plugin-typescript";

// One self-contained ES module: both cards, their editors and Lit. Home
// Assistant serves it from the integration, so nothing is fetched elsewhere.
export default {
  input: "src/index.ts",
  output: {
    file: "../custom_components/poolwise/frontend/poolwise-card.js",
    format: "es",
    sourcemap: false,
    inlineDynamicImports: true,
  },
  plugins: [
    resolve(),
    typescript(),
    terser({ format: { comments: false }, ecma: 2021, module: true }),
  ],
};
