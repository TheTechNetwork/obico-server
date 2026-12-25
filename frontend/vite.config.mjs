import { fileURLToPath } from 'node:url'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

const local = (path) => fileURLToPath(new URL(path, import.meta.url))

const main = local('src/main.js')

// Everything the page loads up front goes in one "app" chunk, which leaves root.js as a bare
// import of it. Django adds its own hash to root.js, so a lazy chunk importing from root.js
// would fetch it under a second address and start the whole app twice.
let upFront
const appChunk = (id, rolldown) => {
  if (!upFront) {
    upFront = new Set([main])
    for (const seen of upFront) rolldown.getModuleInfo(seen).importedIds.forEach((dep) => upFront.add(dep))
    upFront.delete(main)
  }
  return upFront.has(id) ? 'app' : null
}

export default defineConfig(({ command }) => ({
  // Django serves the build from STATIC_URL + "frontend/", and in development the
  // templates load the sources straight from this server.
  base: command === 'build' ? process.env.PUBLIC_PATH || '/static/frontend/' : '/',
  publicDir: false,
  plugins: [vue()],

  resolve: {
    extensions: ['.mjs', '.js', '.json', '.vue'],
    alias: {
      '@src': local('src'),
      '@config': local('src/config'),
      '@static': local('static'),
      // Templates written in the Django pages are compiled in the browser.
      vue: 'vue/dist/vue.esm-bundler.js',
    },
  },

  define: {
    __VUE_OPTIONS_API__: true,
    __VUE_PROD_DEVTOOLS__: false,
    __VUE_PROD_HYDRATION_MISMATCH_DETAILS__: false,
  },

  build: {
    outDir: process.env.OUTPUT_DIR || 'builds/frontend',
    emptyOutDir: true,
    sourcemap: true,
    chunkSizeWarningLimit: 7000,
    rolldownOptions: {
      input: { root: main, styles: local('src/styles/index.js') },
      output: {
        codeSplitting: { groups: [{ name: appChunk }] },
        // The templates ask for these names. Everything else is reached through them.
        entryFileNames: 'js/[name].js',
        chunkFileNames: 'js/[name]-[hash].js',
        assetFileNames: ({ names }) =>
          ({ 'app.css': 'css/root.css', 'styles.css': 'css/styles.css' })[names[0]] ||
          'assets/[name]-[hash][extname]',
      },
    },
  },

  server: {
    host: '0.0.0.0',
    port: 7070,
    strictPort: true,
    cors: true,
    origin: 'http://localhost:7070',
    watch: { usePolling: true, interval: 1000 },
  },
}))
