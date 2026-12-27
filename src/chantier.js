// Le défilement pilote la séquence d'images du chantier (rendus Blender, voir /rendu).
const FIN_PLAN = 0.085          // part du défilement consacrée au plan
const FONDU = 0.03
const SEQUENCES = {
  paysage: { dossier: '/rendus/paysage', n: 97 },
  portrait: { dossier: '/rendus/portrait', n: 73 },
}
// Bornes des étapes 2 à 11 sur la séquence ; elles suivent Villa.etat() dans rendu/villa.py.
const BORNES = [0, 0.1, 0.185, 0.32, 0.415, 0.505, 0.585, 0.705, 0.815, 0.935, 1.05]

const borne = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x))
const rampe = (x, a, b) => borne((x - a) / (b - a))
const reduit = matchMedia('(prefers-reduced-motion: reduce)')

/** Degrés parcourus autour de la maison : même loi que cam_angle() côté Blender. */
function degres(p) {
  const t = rampe(p, 0.07, 0.955)
  return Math.round(360 * (0.88 * t + 0.12 * t * t * (3 - 2 * t)))
}

class Sequence {
  constructor({ dossier, n }, surImage) {
    this.n = n
    this.images = Array(n)
    this.source = i => `${dossier}/${String(i).padStart(3, '0')}.webp`
    this.surImage = surImage
    // Du plus grossier au plus fin : le site est utilisable avant la fin du chargement.
    const vus = new Set()
    this.file = []
    const pasMin = navigator.connection?.saveData ? 4 : 1
    for (let pas = 16; pas >= pasMin; pas /= 2) {
      for (let i = 0; i < n; i += pas) if (!vus.has(i)) { vus.add(i); this.file.push(i) }
      if (!vus.has(n - 1)) { vus.add(n - 1); this.file.push(n - 1) }
    }
  }

  charger(paralleles = 6) {
    const suivante = () => {
      if (this.arret || !this.file.length) return
      const i = this.file.shift()
      const img = new Image()
      img.onload = () => { this.images[i] = img; this.surImage(i); suivante() }
      img.onerror = suivante
      img.src = this.source(i)
    }
    for (let k = 0; k < paralleles; k++) suivante()
  }

  proche(i) {
    for (let d = 0; d < this.n; d++) {
      if (this.images[i - d]) return this.images[i - d]
      if (this.images[i + d]) return this.images[i + d]
    }
  }
}

export function monterChantier(section) {
  const scene = section.querySelector('.scene')
  const canvas = section.querySelector('canvas')
  const ctx = canvas.getContext('2d', { alpha: false })
  const plans = section.querySelectorAll('.plan')
  const legendes = [...section.querySelectorAll('.legende')]
  const tour = section.querySelector('.tour span')
  const arc = section.querySelector('.arc')
  const bouton = section.querySelector('#lecture')
  let seq, format, courant = 0, cible = 0, boucle = 0, dernier = 0

  const lireCible = () => {
    const r = section.getBoundingClientRect()
    cible = borne(-r.top / (r.height - scene.offsetHeight))
  }

  function dimensionner() {
    const l = scene.offsetWidth, h = scene.offsetHeight
    const nouveau = l / h <= 0.8 ? 'portrait' : 'paysage'
    const dpr = Math.min(devicePixelRatio || 1, 2)
    canvas.width = Math.round(l * dpr)
    canvas.height = Math.round(h * dpr)
    if (nouveau !== format) {
      if (seq) seq.arret = true
      format = nouveau
      seq = new Sequence(SEQUENCES[format], () => dessiner())
      const lancer = seq.charger.bind(seq, 6)
      if (document.readyState === 'complete') lancer()
      else addEventListener('load', lancer, { once: true })
    }
    lireCible()
    dessiner()
  }

  function poser(img, alpha) {
    const e = Math.max(canvas.width / img.naturalWidth, canvas.height / img.naturalHeight)
    const l = img.naturalWidth * e, h = img.naturalHeight * e
    ctx.globalAlpha = alpha
    ctx.drawImage(img, (canvas.width - l) / 2, (canvas.height - h) * 0.55, l, h)
  }

  function dessiner() {
    const p = rampe(courant, FIN_PLAN, 1)
    const x = p * (seq.n - 1)
    // En mouvement on fond deux images voisines ; à l'arrêt on affiche une image nette.
    const bouge = Math.abs(cible - courant) > 0.0004
    const i = bouge ? Math.floor(x) : Math.round(x)
    const a = seq.proche(i)
    if (a) {
      poser(a, 1)
      const b = seq.images[i + 1]
      if (bouge && b && a === seq.images[i] && x - i > 0.02) poser(b, x - i)
    }
    const visible = a ? rampe(courant, FIN_PLAN - FONDU, FIN_PLAN) : 0
    canvas.style.opacity = visible
    const avance = rampe(courant, 0, FIN_PLAN)
    plans[1].style.opacity = rampe(avance, 0.15, 0.6)
    plans.forEach(e => { e.style.transform = `scale(${1 + avance * 0.14})` })
    habiller(p)
  }

  function habiller(p) {
    legendes.forEach((el, i) => {
      let o
      if (i === 0) o = 1 - rampe(courant, FIN_PLAN - FONDU, FIN_PLAN - 0.008)
      else {
        const a = BORNES[i - 1], b = BORNES[i]
        o = courant < FIN_PLAN ? 0 : Math.min(i === 1 ? 1 : rampe(p, a, a + 0.018), 1 - rampe(p, b - 0.016, b))
      }
      el.style.opacity = o
      el.style.transform = `translateY(${(1 - o) * 14}px)`
      el.style.visibility = o ? 'visible' : 'hidden'
      el.toggleAttribute('aria-hidden', false)
      if (o < 0.5) el.setAttribute('aria-hidden', 'true')
    })
    const d = degres(p)
    tour.textContent = courant < FIN_PLAN ? 'Le plan' : d ? `${d}° autour du chantier` : 'Implantation'
    arc.style.strokeDashoffset = 100 - d / 3.6
  }

  function image(t) {
    const dt = Math.min(50, t - (dernier || t - 16))
    dernier = t
    lireCible()
    const ecart = cible - courant
    courant = reduit.matches || Math.abs(ecart) < 0.0004 ? cible : courant + ecart * (1 - Math.exp(-dt / 110))
    dessiner()
    if (courant !== cible) boucle = requestAnimationFrame(image)
    else boucle = dernier = 0
  }
  const reveiller = () => { boucle ||= requestAnimationFrame(image) }

  // Lecture automatique : fait défiler la page jusqu'à la villa terminée.
  let lecture = 0
  function arreter() {
    cancelAnimationFrame(lecture)
    lecture = 0
    bouton.textContent = '▶ Voir le chantier'
  }
  bouton.addEventListener('click', () => {
    if (lecture) return arreter()
    const haut = section.offsetTop
    const fin = haut + section.offsetHeight - scene.offsetHeight
    let y = scrollY >= fin - 4 ? haut : scrollY
    const vitesse = (fin - haut) / 26000
    let avant = performance.now()
    bouton.textContent = '❚❚ Pause'
    const pas = t => {
      y += vitesse * Math.min(50, t - avant)
      avant = t
      scrollTo({ top: Math.min(y, fin), behavior: 'instant' })
      if (y < fin) lecture = requestAnimationFrame(pas)
      else arreter()
    }
    lecture = requestAnimationFrame(pas)
  })
  for (const ev of ['wheel', 'touchmove', 'keydown']) {
    addEventListener(ev, e => { if (lecture && e.target !== bouton) arreter() }, { passive: true })
  }

  addEventListener('scroll', reveiller, { passive: true })
  new ResizeObserver(dimensionner).observe(scene)
  dimensionner()
  courant = cible
  dessiner()
}
