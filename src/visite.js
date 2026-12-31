// Visite guidée : fait défiler la page toute seule, du plan jusqu'à la dernière pièce.
const DUREE_CHANTIER = 80000    // du plan à la villa terminée
const PAUSE_FACADE = 3500       // on admire la villa avant d'entrer
const GLISSE = 2600             // passage d'une pièce à l'autre
const REPRISE = 3500            // attente après un geste du visiteur

const doux = t => (t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2)

export function monterVisite(chantier, pieces, bouton) {
  let etiquette, trame = 0, reprise = 0, dernierGeste = -Infinity
  let pauseVoulue = matchMedia('(prefers-reduced-motion: reduce)').matches

  const etiqueter = () => {
    const enCours = Boolean(trame)
    if (enCours === etiquette) return     // appelé à chaque défilement : ne rien réécrire pour rien
    etiquette = enCours
    bouton.textContent = enCours ? '❚❚ Pause' : '▶ Voir la visite'
    bouton.setAttribute('aria-label', enCours ? 'Mettre la visite en pause' : 'Lancer la visite de la villa')
  }
  const haut = p => p.element.offsetTop
  /** Pièce dont le haut est le plus proche, si elle occupe l'essentiel de l'écran. */
  const pieceVue = () => pieces.findIndex(p => Math.abs(scrollY - haut(p)) < innerHeight * 0.5)

  function arreter() {
    cancelAnimationFrame(trame)
    trame = 0
    etiqueter()
  }
  /** Rend la main au visiteur, puis reprend s'il n'a plus bougé. */
  function ceder() {
    dernierGeste = performance.now()
    arreter()
    clearTimeout(reprise)
    reprise = setTimeout(() => partir(false), REPRISE)
  }

  /** Une étape reçoit le temps écoulé et renvoie la position voulue, ou null quand elle est finie. */
  function* etapes() {
    const [debut, fin] = chantier.bornes()
    let i = pieceVue()
    if (i < 0) {
      if (scrollY < fin - 4) {
        const depart = scrollY
        const duree = DUREE_CHANTIER * (fin - depart) / (fin - debut)
        yield t => (t >= duree ? null : depart + (chantier.bornes()[1] - depart) * t / duree)
      }
      yield t => (t >= PAUSE_FACADE ? null : chantier.bornes()[1])
      i = 0
    }
    for (; i < pieces.length; i++) {
      const p = pieces[i]
      const depart = scrollY
      const duree = Math.abs(depart - haut(p)) < 4 ? 0 : GLISSE
      if (duree) yield t => (t >= duree ? null : depart + (haut(p) - depart) * doux(t / duree))
      const sejour = p.sejour()
      yield t => (t >= sejour ? null : haut(p))
    }
  }

  function lire() {
    clearTimeout(reprise)
    if (trame) return
    const suite = etapes()
    let etape = suite.next().value, ecoule = 0, avant = performance.now(), pose = null
    const pas = t => {
      // La page a bougé sans nous (barre de défilement, lien) : on rend la main.
      if (pose !== null && Math.abs(scrollY - pose) > 60) return ceder()
      ecoule += Math.min(50, t - avant)
      avant = t
      let y = etape(ecoule)
      if (y === null) {
        etape = suite.next().value
        ecoule = 0
        if (!etape) return arreter()
        y = etape(0)
      }
      if (Math.abs(scrollY - y) > 0.3) scrollTo({ top: y, behavior: 'instant' })
      pose = scrollY
      trame = requestAnimationFrame(pas)
    }
    trame = requestAnimationFrame(pas)
    etiqueter()
  }

  /** Départ sans clic : seulement si la visite est à l'écran et pas déjà terminée. */
  function partir(premier) {
    if (pauseVoulue || trame || document.querySelector('dialog[open]')) return
    const [debut, fin] = chantier.bornes()
    const i = pieceVue()
    const dansChantier = scrollY >= debut - 4 && scrollY <= fin + innerHeight * 0.5
    if (dansChantier || (!premier && i >= 0 && i < pieces.length - 1)) lire()
  }

  bouton.addEventListener('click', () => {
    pauseVoulue = Boolean(trame)
    if (trame) return arreter()
    // Visite finie : on repart du plan.
    if (pieceVue() === pieces.length - 1) scrollTo({ top: chantier.bornes()[0], behavior: 'instant' })
    lire()
  })
  for (const ev of ['wheel', 'touchstart', 'touchmove', 'scroll']) {
    addEventListener(ev, e => {
      if (e.target === bouton || (ev === 'scroll' && trame)) return
      ceder()
    }, { passive: true })
  }
  // Un lien interne (mini-plan) doit pouvoir faire défiler la page sans être contrarié.
  addEventListener('click', e => { if (e.target.closest('a[href*="#"]')) ceder() }, true)
  // Au clavier ou dès qu'on règle une pièce, la visite s'arrête pour de bon : plus rien ne doit bouger.
  const stopper = () => {
    pauseVoulue = true
    clearTimeout(reprise)
    if (trame) arreter()
  }
  addEventListener('keydown', e => { if (e.target !== bouton) stopper() })
  pieces.forEach(p => p.surReglage(stopper))
  document.getElementById('ouvre-menu').addEventListener('click', arreter)
  document.getElementById('menu').addEventListener('close', ceder)

  // Le bouton accompagne la visite et disparaît après la dernière pièce.
  const derniere = pieces.at(-1).element
  const placer = () => {
    const [, fin] = chantier.bornes()
    const enPiece = scrollY > fin + innerHeight * 0.5
    bouton.classList.toggle('en-piece', enPiece)
    bouton.classList.toggle('cache', enPiece && scrollY > derniere.offsetTop + innerHeight * 0.5)
  }
  addEventListener('scroll', placer, { passive: true })
  placer()
  etiqueter()

  // Premier départ dès que la séquence est assez chargée pour être fluide.
  const debut = performance.now()
  const guet = setInterval(() => {
    if (performance.now() - dernierGeste < 600) return
    const n = chantier.pret()
    if (n < 25 && !(n >= 7 && performance.now() - debut > 8000)) return
    clearInterval(guet)
    // Arrivée par un lien vers une autre section : on laisse la page y aller.
    if (!location.hash || location.hash === '#chantier') partir(true)
  }, 200)
}
