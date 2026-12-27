// Pièces configurables : chaque choix change l'image et complète la demande de devis WhatsApp.
import { lienWhatsApp } from './main.js'

const choisis = new Map()
const vertical = matchMedia('(max-aspect-ratio:4/5)')

function monterPiece(piece, surChoix) {
  const couches = piece.querySelector('.couches')
  const etat = {}
  const boutons = [...piece.querySelectorAll('[data-groupe]')]
  const url = e => '/rendus/' + piece.dataset.modele.replace(/\{(\w+)\}/g, (_, g) => e[g].valeur) + (vertical.matches ? '-m' : '') + '.webp'
  const lire = b => ({ valeur: b.dataset.valeur, nom: b.dataset.nom })
  boutons.filter(b => b.getAttribute('aria-pressed') === 'true').forEach(b => { etat[b.dataset.groupe] = lire(b) })

  let demande = 0
  async function afficher() {
    const n = ++demande
    const img = new Image()
    img.src = url(etat)
    img.alt = couches.querySelector('img').alt
    piece.classList.add('charge')
    try { await img.decode() } catch { if (n === demande) piece.classList.remove('charge'); return }
    if (n !== demande) return
    piece.classList.remove('charge')
    const anciennes = [...couches.children]
    img.className = 'entre'
    couches.append(img)
    const fini = () => anciennes.forEach(a => a.remove())
    img.addEventListener('animationend', fini, { once: true })
    setTimeout(fini, 900)
  }
  function lien() {
    const detail = Object.values(etat).map(e => e.nom).join(', ')
    piece.querySelector('[data-devis]').href = lienWhatsApp(`Bonjour SIS, je souhaite un devis pour ${piece.dataset.objet} : ${detail}.`)
    return `${piece.dataset.objet} (${detail})`
  }

  function choisir(liste) {
    for (const b of liste) {
      const g = b.dataset.groupe
      boutons.filter(x => x.dataset.groupe === g).forEach(x => x.setAttribute('aria-pressed', String(x === b)))
      etat[g] = lire(b)
    }
    afficher()
  }
  function ouvrirOnglet(nom) {
    piece.querySelectorAll('[data-onglet]').forEach(o => o.setAttribute('aria-pressed', String(o.dataset.onglet === nom)))
    piece.querySelectorAll('[data-panneau]').forEach(p => { p.hidden = p.dataset.panneau !== nom })
  }

  // Défilé automatique des variantes, jusqu'à ce que le visiteur touche aux réglages.
  const groupes = Object.keys(etat).map(g => boutons.filter(b => b.dataset.groupe === g))
  const variantes = groupes.reduce((acc, g) => g.flatMap(b => acc.map(v => [...v, b])), [[]])
  let rang = 0, minuterie = 0, main = matchMedia('(prefers-reduced-motion: reduce)').matches || navigator.connection?.saveData
  const suivante = () => {
    if (document.hidden || document.querySelector('dialog[open]')) return
    rang = (rang + 1) % variantes.length
    const change = variantes[rang].filter(b => b.getAttribute('aria-pressed') !== 'true')
    choisir(change)
    lien()
    const panneau = change.at(-1)?.closest('[data-panneau]')
    if (panneau) ouvrirOnglet(panneau.dataset.panneau)
  }
  const prendreLaMain = () => { main = true; clearInterval(minuterie) }
  const reglages = piece.querySelector('.reglages')
  for (const ev of ['pointerenter', 'pointerdown', 'focusin']) reglages.addEventListener(ev, prendreLaMain)
  new IntersectionObserver(([e]) => {
    clearInterval(minuterie)
    if (e.isIntersecting && !main) minuterie = setInterval(suivante, 3000)
  }, { threshold: 0.6 }).observe(piece)

  piece.addEventListener('click', e => {
    const onglet = e.target.closest('[data-onglet]')
    if (onglet) return ouvrirOnglet(onglet.dataset.onglet)
    const b = e.target.closest('[data-groupe]')
    if (!b || b.getAttribute('aria-pressed') === 'true') return
    choisir([b])
    choisis.set(piece.id, lien())
    surChoix()
  })

  vertical.addEventListener('change', afficher)

  const devis = piece.querySelector('[data-devis]')
  devis.target = '_blank'
  devis.rel = 'noopener noreferrer'
  lien()

  // Précharge les variantes à l'approche de la pièce, sauf en économie de données.
  if (!navigator.connection?.saveData) {
    new IntersectionObserver(([e], o) => {
      if (!e.isIntersecting) return
      o.disconnect()
      for (const b of boutons) new Image().src = url({ ...etat, [b.dataset.groupe]: lire(b) })
    }, { rootMargin: '30% 0px' }).observe(piece)
  }
}

export function monterPieces(pieces, liensProjet) {
  pieces.forEach(p => monterPiece(p, () => {
    const href = lienWhatsApp(`Bonjour SIS, je souhaite démarrer mon projet avec : ${[...choisis.values()].join(' ; ')}.`)
    liensProjet.forEach(a => { a.href = href })
  }))
}
