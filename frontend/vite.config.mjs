import { fileURLToPath } from 'node:url'
import vue from '@vitejs/plugin-vue2'
import { defineConfig } from 'vite'

const local = (path) => fileURLToPath(new URL(path, import.meta.url))

const main = local('src/main.js')

// Everything the page loads up front goes in one "app" chunk, which leaves root.js as a bare
// import of it. Django adds its own hash to root.js, so a lazy chunk importing from root.js
// would fetch it under a second address and start the whole app twice.
let upFront
const appChunk = (id, { getModuleInfo }) => {
  if (!upFront) {
    upFront = new Set([main])
    for (const seen of upFront) getModuleInfo(seen).importedIds.forEach((dep) => upFront.add(dep))
    upFront.delete(main)
  }
  return upFront.has(id) ? 'app' : undefined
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
      vue: 'vue/dist/vue.esm.js',
    },
  },

  build: {
    outDir: process.env.OUTPUT_DIR || 'builds/frontend',
    emptyOutDir: true,
    sourcemap: true,
    chunkSizeWarningLimit: 7000,
    commonjsOptions: {
      // Older packages call require('vue') and expect Vue itself, not a wrapper around it.
      requireReturnsDefault: (id) => (/\/vue\/dist\//.test(id) ? 'preferred' : false),
    },
    rollupOptions: {
      input: { root: main, styles: local('src/styles/index.js') },
      output: {
        manualChunks: appChunk,
        // The templates ask for these names. Everything else is reached through them.
        entryFileNames: 'js/[name].js',
        chunkFileNames: 'js/[name]-[hash].js',
        assetFileNames: ({ names }) =>
          ({ 'app.css': 'css/root.css', 'styles.css': 'css/styles.css' })[names[0]] ||
          'assets/[name]-[hash][extname]',
      },
    },
  },

  // The dev server doesn't find this one by itself: only .vue files in a package import it.
  optimizeDeps: { include: ['vue2-canvas-gauges > canvas-gauges'] },

  server: {
    host: '0.0.0.0',
    port: 7070,
    strictPort: true,
    cors: true,
    origin: 'http://localhost:7070',
    watch: { usePolling: true, interval: 1000 },
  },
}))
