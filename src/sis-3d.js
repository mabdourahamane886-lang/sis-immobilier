import './sis-3d.css'
import { enhanceProjects } from './sis-projets.js'

const root = document.getElementById('app')
const campaign = [
  ['Votre projet immobilier', 'Affiche SIS : maquette d’un immeuble moderne et présentation des services.'],
  ['Votre partenaire immobilier', 'Affiche SIS : construction, logement et accompagnement immobilier.'],
  ['Immobilier et construction', 'Affiche SIS : accompagnement de projet et illustration d’une maison.'],
  ['Choisir son lieu de vie', 'Affiche SIS : maquette d’une maison de plain-pied avec jardin.'],
  ['Les métiers du chantier', 'Affiche SIS : portrait d’une professionnelle en tenue de chantier.'],
]
const image = n => n === 2 ? '/assets/sis/visuel-02.jpg' : '/assets/sis/campagne-' + n + '.webp'
const headings = {
  '/': ['01', 'SIS IMMOBILIER · NIAMEY', 'Maquette résidentielle'],
  '/a-propos': ['02', 'LA SOCIÉTÉ SIS', 'L’accompagnement SIS'],
  '/services': ['03', 'IMMOBILIER & CONSTRUCTION', 'Les métiers du chantier'],
  '/biens': ['04', 'PARCELLES & LOGEMENTS', 'Un exemple d’habitat'],
  '/contact': ['05', 'QUARTIER TERMINUS · NIAMEY', 'Un projet à construire'],
}

function box(x,y,z,w,h,d,type) {
  return '<span class="sis-box '+type+'" style="--x:'+x+'px;--y:'+y+'px;--z:'+z+'px;--w:'+w+'px;--h:'+h+'px;--d:'+d+'px">'+
    ['front','back','right','left','roof','base'].map(s=>'<i class="'+s+'"></i>').join('')+'</span>'
}
function model() {
  let out = box(0,67,0,360,20,263,'stone')+box(0,53,0,350,9,253,'lawn')
  out += box(0,47,83,82,4,83,'paving')+box(-94,47,87,96,4,72,'paving')
  out += box(0,13,-16,189,67,122,'plaster')+box(19,-48,-38,173,56,112,'plaster')
  out += box(0,-23,-13,206,7,129,'trim')+box(18,-79,-38,193,11,129,'trim')
  out += box(-63,-37,-20,57,100,76,'walnut')+box(-63,-89,-20,65,7,81,'trim')
  out += box(37,-48,19,103,42,3,'glass')+box(37,-48,-95,103,42,3,'glass')
  out += box(106,-48,-38,3,39,79,'glass')+box(-24,13,47,38,44,4,'glass')
  out += box(51,13,47,60,42,4,'glass')+box(-63,14,20,29,64,4,'glass')
  out += box(24,-29,49,133,3,40,'trim')+box(24,-42,70,132,20,2,'rail')
  ;[[-139,70],[139,62],[-131,-78],[136,-72]].forEach(([x,z],i)=>{
    const h=i%2?30:40
    out+=box(x,48-h/2,z,6,h,6,'trunk')
    out+=box(x,43-h,z,32,26,29,'leaves')+box(x-6,29-h,z,20,12,19,'leaves')
  })
  for(let i=0;i<7;i++) out+=box(73+i*13,45,107,10,9,12,'leaves')
  return out
}
function buildViewer(home, page) {
  const figure=document.createElement('figure')
  figure.className=home?'sis-scene sis-scene-live':'sis-scene sis-scene-print'
  if(!home) {
    const i=['/a-propos','/services','/biens','/contact'].indexOf(location.pathname.replace(/\/$/,''))
    const selected=[2,5,4,3][i]??1
    figure.innerHTML='<div class="sis-cover"><img src="'+image(selected)+'" alt="'+campaign[selected-1][1]+'"></div><figcaption><span>'+page[0]+' / SIS</span>'+page[2]+'</figcaption>'
    const show3d = document.createElement('button')
    show3d.className = 'sis-view-toggle'
    show3d.type = 'button'
    show3d.textContent = 'Voir en 3D'
    figure.querySelector('figcaption').append(show3d)
    show3d.addEventListener('click', () => {
      const viewer = buildViewer(true, page)
      const showPoster = document.createElement('button')
      showPoster.type = 'button'
      showPoster.className = 'sis-view-toggle'
      showPoster.textContent = 'Revoir l’affiche'
      viewer.append(showPoster)
      showPoster.addEventListener('click', () => {
        viewer.replaceWith(figure)
        show3d.focus()
      })
      figure.replaceWith(viewer)
      showPoster.focus()
    })
    return figure
  }
  figure.innerHTML='<div class="sis-stage" aria-hidden="true"><div class="sis-world"><div class="sis-shadow"></div>'+model()+'</div></div>'+
    '<figcaption><div><span>01 / MAQUETTE 3D</span><strong>Villa sahélienne</strong><small>Illustration · bien non commercialisé</small></div>'+
    '<div class="sis-controls" role="group" aria-label="Commandes de rotation"><button type="button" data-turn="-1" aria-label="Tourner à gauche">↶</button><button type="button" data-turn="0" aria-label="Réinitialiser l’orientation">⌂</button><button type="button" data-turn="1" aria-label="Tourner à droite">↷</button></div></figcaption>'
  let angle=-38
  const world=figure.querySelector('.sis-world')
  figure.addEventListener('click',e=>{
    const button=e.target.closest('[data-turn]')
    if(!button)return
    const n=Number(button.dataset.turn)
    angle=n?angle+45*n:-38
    world.style.setProperty('--turn',angle+'deg')
  })
  return figure
}

function gallery() {
  const section=document.createElement('section')
  section.className='section sis-campaign'
  section.id='campagne-sis'
  section.innerHTML='<div class="container"><span class="eyebrow">LA SOCIÉTÉ EN IMAGES</span><h2>Les visuels de la SIS</h2><p class="lead">Cinq affiches pour découvrir nos services et notre approche. Les maquettes illustrent nos métiers, elles ne sont pas des annonces immobilières.</p><div class="sis-campaign-grid">'+campaign.map(([title,alt],i)=>'<button class="sis-poster" type="button" data-poster="'+i+'"><span class="sis-poster-art"><img src="'+image(i+1)+'" alt="'+alt+'" '+(i===1?'loading="eager"':'loading="lazy"')+' decoding="async"></span><span class="sis-poster-label"><span><small>VISUEL 0'+(i+1)+'</small><strong>'+title+'</strong></span><span aria-hidden="true">↗</span></span></button>').join('')+'</div></div>'
  const dialog=document.createElement('dialog')
  dialog.className='sis-lightbox'
  dialog.setAttribute('aria-label','Affiche SIS agrandie')
  dialog.innerHTML='<form method="dialog"><button aria-label="Fermer l’affiche">✕</button></form><img alt=""><p></p>'
  section.append(dialog)
  section.addEventListener('click',e=>{
    const button=e.target.closest('[data-poster]')
    if(!button)return
    const index=Number(button.dataset.poster)
    const img=dialog.querySelector('img')
    img.src=image(index+1);img.alt=campaign[index][1]
    dialog.querySelector('p').textContent=campaign[index][0]
    dialog.showModal()
  })
  dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()})
  return section
}

function enhance() {
  if(root.querySelector('.sis-3d-hero'))return
  const path=location.pathname.replace(/\/$/,'')||'/'
  const page=headings[path]
  const hero=root.querySelector('.hero,.page-hero')
  if(!page||!hero)return
  const home=path==='/'
  const copy=hero.querySelector('.container')
  if(!copy)return
  hero.classList.add('sis-3d-hero',home?'sis-3d-home':'sis-3d-page')
  copy.classList.add('sis-hero-copy')
  const frame=document.createElement('div')
  frame.className='container sis-hero-layout'
  hero.replaceChildren(frame)
  frame.append(copy,buildViewer(home,page))
  enhanceProjects(root,path,box,model)
  if(home||path==='/services')root.append(gallery())
}
enhance()
new MutationObserver(enhance).observe(root,{childList:true})
