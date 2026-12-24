// HA loads this tiny icon module independently of the editor.
const path =
  "M2 3h6v10a4 4 0 0 0 8 0v-1h6v1a10 10 0 0 1-20 0ZM16 0q.9 5.1 6 6-5.1.9-6 6-.9-5.1-6-6 5.1-.9 6-6Z";
window.customIcons ??= {};
window.customIcons.urdash = { getIcon: async (name) => (name === "mark" ? { path } : undefined) };
