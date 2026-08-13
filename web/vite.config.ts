import { readdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

const FONT_DIR = resolve(dirname(fileURLToPath(import.meta.url)), 'public/fonts')

/** Filename stem -> CSS family name, for the ones that need a space. */
const FAMILIES: Record<string, string> = {
  LaObrige: 'La Obrige',
  BrixDisplay: 'Brix Display',
}

/**
 * Emits an @font-face block for every .woff2 actually sitting in
 * public/fonts, and nothing for the ones that aren't there yet.
 *
 * Declaring a face whose file is missing is what produced the confusing
 * "OTS parsing error: invalid sfntVersion" in dev — the SPA fallback answers
 * /fonts/X.woff2 with index.html, and the browser tries to parse HTML as a
 * font. Generating the declarations from the directory listing means a font
 * is either present and used, or absent and silently on its fallback stack.
 */
function fontFaces(): Plugin {
  const VIRTUAL = 'virtual:fonts.css'
  const RESOLVED = '\0' + VIRTUAL

  return {
    name: 'foundrian-fonts',

    resolveId(id) {
      return id === VIRTUAL ? RESOLVED : null
    },

    load(id) {
      if (id !== RESOLVED) return null

      let files: string[] = []
      try {
        files = readdirSync(FONT_DIR).filter((f) => f.toLowerCase().endsWith('.woff2'))
      } catch {
        // No fonts directory yet — every stack falls back, which is fine.
      }

      return files
        .map((file) => {
          const stem = file.replace(/\.woff2$/i, '')
          const family = FAMILIES[stem] ?? stem
          return [
            '@font-face {',
            `  font-family: "${family}";`,
            `  src: local("${family}"), url("/fonts/${file}") format("woff2");`,
            '  font-weight: 100 900;',
            '  font-display: swap;',
            '}',
          ].join('\n')
        })
        .join('\n\n')
    },

    configureServer(server) {
      // Restart on add/remove so dropping a font file in takes effect without
      // manually bouncing the dev server.
      const onChange = (path: string) => {
        if (path.startsWith(FONT_DIR) && path.toLowerCase().endsWith('.woff2')) {
          server.restart()
        }
      }
      server.watcher.add(FONT_DIR)
      server.watcher.on('add', onChange)
      server.watcher.on('unlink', onChange)
    },
  }
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [fontFaces(), react(), tailwindcss()],
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
