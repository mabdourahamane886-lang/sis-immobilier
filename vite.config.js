import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { defineConfig } from 'vite'

const pages = ['index', 'a-propos', 'services', 'biens', 'contact']
const gabarit = nom => readFileSync(resolve(import.meta.dirname, 'gabarits', nom + '.html'), 'utf8')

// Remplace <!-- @entete --> etc. par le gabarit partagé et marque le lien de la page courante.
const gabarits = {
  name: 'gabarits-sis',
  transformIndexHtml: {
    order: 'pre',
    handler: (html, { path }) => {
      const page = path.replace(/^\/|\.html$/g, '').replace(/^index$/, '')
      return html
        .replace(/<!-- @(\w+) -->/g, (_, nom) => gabarit(nom))
        .replaceAll(`data-page="/${page}"`, 'aria-current="page"')
        .replace(/ data-page="[^"]*"/g, '')
    },
  },
}

export default defineConfig({
  appType: 'mpa',
  plugins: [gabarits],
  build: { rollupOptions: { input: Object.fromEntries(pages.map(p => [p, resolve(import.meta.dirname, p + '.html')])) } },
})
