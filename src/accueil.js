import { monterChantier } from './chantier.js'
import { monterPieces } from './pieces.js'
import { monterVisite } from './visite.js'

const chantier = monterChantier(document.getElementById('chantier'))
const pieces = monterPieces(document.querySelectorAll('.piece'), document.querySelectorAll('[data-projet]'))
monterVisite(chantier, pieces, document.getElementById('lecture'))

// Mini-plan : allume la pièce affichée.
const liens = [...document.querySelectorAll('.mini-plan a')]
const plan = document.querySelector('.mini-plan')
const vus = new IntersectionObserver(entrees => {
  for (const { target, isIntersecting } of entrees) {
    if (isIntersecting) liens.forEach(a => a.classList.toggle('actif', a.hash === '#' + target.id))
  }
}, { rootMargin: '-50% 0px -50% 0px' })
liens.forEach(a => vus.observe(document.querySelector(a.hash)))
new IntersectionObserver(([e]) => plan.classList.toggle('cache', e.isIntersecting || e.boundingClientRect.top < 0), { rootMargin: '0px 0px -40% 0px' })
  .observe(document.querySelector('.manifeste'))
