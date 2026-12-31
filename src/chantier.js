import { Sequence } from './sequence.js'

// Le défilement pilote la séquence d'images du chantier (rendus Blender, voir /rendu).
const FIN_PLAN = 0.085          // part du défilement consacrée au plan
const FONDU = 0.03
// Chaque image existe en deux WebP : « leger » (960 px de grand côté) et « net ». Voir rendu/convertir.py.
const SEQUENCES = {
  paysage: { dossier: '/rendus/paysage', n: 385, l: 1280, h: 720, debitNet: 480 },
  portrait: { dossier: '/rendus/portrait', n: 289, l: 648, h: 1152, debitNet: 230 },
}
const RENDU = 2                 // une image sur 2 est un vrai rendu, net ; l'autre est calculée (rendu/fluidifier.py)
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

export function monterChantier(section) {
  const scene = section.querySelector('.scene')
  const canvas = section.querySelector('canvas')
  const ctx = canvas.getContext('2d', { alpha: false })
  const plans = section.querySelectorAll('.plan')
  const legendes = [...section.querySelectorAll('.legende')]
  const tour = section.querySelector('.tour span')
  const arc = section.querySelector('.arc')
  let seq, format, courant = 0, cible = 0, boucle = 0, dernier = 0, peint = '', avanceVue, tourVu, couvert, haut = 0, course = 1

  const lireCible = () => {
    cible = borne((scrollY - haut) / course)
  }

  function dimensionner() {
    const l = scene.offsetWidth, h = scene.offsetHeight
    const nouveau = l / h <= 0.8 ? 'portrait' : 'paysage'
    // Inutile de peindre plus de points que l'image n'en contient : c'est ce qui coûte sur un petit téléphone.
    const { l: li, h: hi } = SEQUENCES[nouveau]
    const dpr = Math.min(devicePixelRatio || 1, 2, Math.max(1, Math.min(li / l, hi / h)))
    canvas.width = Math.round(l * dpr)
    canvas.height = Math.round(h * dpr)
    peint = ''
    // Mesuré ici seulement : le lire à chaque trame forcerait une remise en page.
    haut = section.getBoundingClientRect().top + scrollY
    course = section.offsetHeight - h
    if (nouveau !== format) {
      seq?.arreter()
      format = nouveau
      seq = new Sequence(SEQUENCES[format], () => { if (!boucle) dessiner() })
      const lancer = seq.demarrer.bind(seq)
      if (document.readyState === 'complete') lancer()
      else addEventListener('load', lancer, { once: true })
    }
    lireCible()
    dessiner()
  }

  function poser(img, alpha) {
    const e = Math.max(canvas.width / img.width, canvas.height / img.height)
    const l = img.width * e, h = img.height * e
    ctx.globalAlpha = alpha
    ctx.drawImage(img, (canvas.width - l) / 2, (canvas.height - h) * 0.55, l, h)
  }

  function dessiner() {
    const p = rampe(courant, FIN_PLAN, 1)
    const x = p * (seq.n - 1)
    // En mouvement on fond deux images voisines ; à l'arrêt on affiche un vrai rendu, net.
    const bouge = Math.abs(cible - courant) > 0.0004
    seq.viser(x, bouge ? null : Math.min(seq.n - 1, Math.round(x / RENDU) * RENDU))
    const { a, b, alpha } = bouge ? seq.autour(x) : { a: seq.arretSur() }
    const cle = a ? `${a.cle}|${b?.cle}|${b ? alpha.toFixed(3) : ''}` : ''
    if (a && cle !== peint) {
      peint = cle
      poser(a.image, 1)
      if (b) poser(b.image, alpha)
    }
    const visible = a ? rampe(courant, FIN_PLAN - FONDU, FIN_PLAN) : 0
    if (canvas.style.opacity !== String(visible)) canvas.style.opacity = visible
    const avance = rampe(courant, 0, FIN_PLAN)
    if (avance !== avanceVue) {
      avanceVue = avance
      plans[1].style.opacity = rampe(avance, 0.15, 0.6)
      plans.forEach(e => { e.style.transform = `scale(${1 + avance * 0.14})` })
    }
    // Recouvert par la séquence, le plan n'a plus à être composé.
    if (couvert !== (visible === 1)) {
      couvert = visible === 1
      plans.forEach(e => { e.style.visibility = couvert ? 'hidden' : 'visible' })
    }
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
      if (el.vue === o) return
      el.vue = o
      el.style.opacity = o
      el.style.transform = `translateY(${(1 - o) * 14}px)`
      el.style.visibility = o ? 'visible' : 'hidden'
      el.toggleAttribute('aria-hidden', false)
      if (o < 0.5) el.setAttribute('aria-hidden', 'true')
    })
    const d = degres(p)
    const texte = courant < FIN_PLAN ? 'Le plan' : d ? `${d}° autour du chantier` : 'Implantation'
    if (texte === tourVu) return
    tourVu = texte
    tour.textContent = texte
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

  addEventListener('scroll', reveiller, { passive: true })
  new ResizeObserver(dimensionner).observe(scene)
  dimensionner()
  courant = cible
  dessiner()

  return {
    /** Assez d'images pour une lecture fluide. */
    pret: () => seq.prets,
    /** Défilement (en pixels) entre le plan et la villa terminée. */
    bornes: () => [haut, haut + course],
  }
}
