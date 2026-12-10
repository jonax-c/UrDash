import js from "@eslint/js";
import globals from "globals";
export default [
  js.configs.recommended,
  {
    files: ["custom_components/**/*.js"],
    languageOptions: { globals: globals.browser },
  },
  {
    files: ["tests/*.js"],
    languageOptions: { globals: { ...globals.node, ...globals.browser } },
  },
];
