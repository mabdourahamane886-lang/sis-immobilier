import './sis-projets.css'

const plans = [
  '<rect x="42" y="20" width="236" height="111" rx="17" fill="#c7dabc"/><rect x="50" y="98" width="220" height="21" rx="9" fill="#f3e6c7"/><rect x="62" y="32" width="88" height="55" rx="8" fill="#8bad89"/><rect x="162" y="32" width="94" height="55" rx="8" fill="#2b604a"/><circle cx="209" cy="54" r="12" fill="#f0c878"/><path d="M203 53l4 4 8-8" fill="none" stroke="#193b2e" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/><circle cx="98" cy="59" r="10" fill="#bad3a9"/><circle cx="119" cy="67" r="7" fill="#bad3a9"/>',
  '<rect x="65" y="28" width="190" height="103" rx="17" fill="#d3deca"/><path d="M84 68 160 21l76 47v53H84z" fill="#f6e8c9"/><path d="M74 69 160 15l86 54-10 13-76-47-76 47z" fill="#2a654e"/><rect x="145" y="79" width="28" height="42" rx="4" fill="#b98945"/><rect x="101" y="78" width="28" height="24" rx="5" fill="#6eaa91"/><rect x="191" y="78" width="28" height="24" rx="5" fill="#6eaa91"/><rect x="136" y="121" width="46" height="9" rx="4" fill="#d9c397"/>',
  '<rect x="89" y="25" width="104" height="104" rx="13" fill="#8fb69e" transform="rotate(-10 140 77)"/><rect x="108" y="20" width="99" height="112" rx="13" fill="#fbf4e2"/><rect x="124" y="39" width="56" height="11" rx="5" fill="#49795f"/><rect x="124" y="61" width="43" height="8" rx="4" fill="#aabfa6"/><rect x="124" y="78" width="45" height="8" rx="4" fill="#aabfa6"/><rect x="124" y="95" width="29" height="8" rx="4" fill="#aabfa6"/><circle cx="204" cy="99" r="30" fill="#efcc81"/><path d="m192 99 8 8 17-17" fill="none" stroke="#264d39" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>',
  '<rect x="45" y="22" width="230" height="108" rx="19" fill="#c8dbbc"/><path d="M139 22h47v108h-47z" fill="#f6e7c5"/><path d="M45 57h230v35H45z" fill="#f6e7c5"/><rect x="63" y="30" width="57" height="18" rx="8" fill="#557e63"/><rect x="202" y="101" width="58" height="18" rx="8" fill="#557e63"/><circle cx="155" cy="70" r="9" fill="#29564a"/><circle cx="170" cy="79" r="7" fill="#b78e48"/><path d="M84 104c0-7 8-17 8-17s8 10 8 17a8 8 0 1 1-16 0z" fill="#649b8b"/>',
]
const phases = [
  ['Terrain', 'La parcelle est préparée et l’emprise du futur bâtiment est repérée.'],
  ['Fondations', 'Les fondations et la dalle dessinent la base du bâtiment.'],
  ['Gros œuvre', 'Les murs et les volumes montent, avec les ouvertures réservées.'],
  ['Finitions', 'Les vitrages, les revêtements et les abords donnent au projet son aspect final.'],
]
const assetTitles = ['Maquette 3D d’une parcelle', 'Maquette 3D d’une villa', 'Maquette 3D de logements familiaux']

function scenery(box, level) {
  return box(0,67,0,360,20,263,'stone')+box(0,53,0,350,9,253,level===3?'lawn':'soil')
}

function parcel(box) {
  return scenery(box,0)+box(-43,47,-5,186,3,137,'plot')+box(94,47,-5,68,3,137,'lawn')+
    box(0,47,93,345,3,36,'paving')+
    [[-136,65],[50,65],[-136,-73],[50,-73]].map(([x,z])=>box(x,37,z,7,25,7,'survey')).join('')
}
function residences(box) {
  let result=scenery(box,3)+box(0,47,85,335,3,46,'paving')
  for (const x of [-105,0,105]) {
    result+=box(x,20,-21,86,56,106,'plaster')+box(x,-11,-21,94,7,114,'trim')
    result+=box(x-20,21,33,24,29,3,'glass')+box(x+20,28,33,25,42,3,'walnut')
    result+=box(x,46,56,50,4,47,'paving')
  }
  return result
}
function buildPhase(box, model, phase) {
  if(phase===3)return model()
  let result=scenery(box,phase)
  if(phase===0){
    result+=box(0,47,-16,194,3,122,'plot')
    for(const x of [-97,97])for(const z of [-77,45])result+=box(x,36,z,7,25,7,'survey')
  }
  if(phase>=1) {
    result+=box(0,44,-16,202,7,130,'concrete')
    result+=box(0,37,-16,182,7,109,'plaster')
  }
  if(phase===2) {
    result+=box(0,5,-74,189,58,14,'concrete')+box(-88,5,-16,14,58,112,'concrete')+
      box(87,5,-16,14,58,112,'concrete')+box(-62,5,44,45,58,13,'concrete')+
      box(36,5,44,19,58,13,'concrete')+box(0,-25,-16,203,8,126,'trim')+
      box(18,-49,-88,170,44,13,'concrete')+box(97,-49,-38,15,44,102,'concrete')+
      box(-48,-49,-38,15,44,102,'concrete')
  }
  return result
}

function stage4D(box,model) {
  const s=document.createElement('section')
  s.className='sis-journey'
  s.setAttribute('aria-labelledby','sis-journey-title')
  s.innerHTML='<div class="sis-journey-copy"><span class="sis-kicker">DÉMONSTRATION 4D</span><h2 id="sis-journey-title">Du terrain à la maison</h2><p>Observe la même villa évoluer au fil du chantier. Choisis une étape pour voir ce qui change.</p><div class="sis-phase-list" role="group" aria-label="Étapes du chantier">'+phases.map(([label],i)=>'<button type="button" data-phase="'+i+'" aria-pressed="false"><span>0'+(i+1)+'</span>'+label+'</button>').join('')+'</div><div class="sis-phase-copy" aria-live="polite"><strong></strong><p></p></div><a class="btn" href="/contact">Demander un devis</a></div><div class="sis-journey-visual"><div class="sis-stage"><div class="sis-world" aria-hidden="true"></div></div><small>Maquette illustrative · pas un chantier en cours</small></div>'
  const world=s.querySelector('.sis-world'), scene=s.querySelector('.sis-stage')
  const buttons=Array.from(s.querySelectorAll('[data-phase]'))
  function choose(n,animate) {
    if(!phases[n])return
    world.innerHTML='<div class="sis-shadow"></div>'+buildPhase(box,model,n)
    buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===n)))
    s.querySelector('.sis-phase-copy strong').textContent=phases[n][0]
    s.querySelector('.sis-phase-copy p').textContent=phases[n][1]
    if(animate&&!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      scene.getAnimations().forEach(a=>a.cancel())
      scene.animate([{opacity:.55},{opacity:1}],{duration:260,easing:'ease-out'})
    }
  }
  buttons.forEach((b,i)=>b.addEventListener('click',()=>choose(i,true)))
  choose(0,false)
  return s
}

export function enhanceProjects(root,path,box,model) {
  if(path==='/services') {
    const grid=root.querySelector('.section.container .grid')
    if(!grid||grid.classList.contains('sis-service-plans'))return
    grid.classList.add('sis-service-plans')
    Array.from(grid.querySelectorAll('.card')).forEach((card,i)=>{
      if(!plans[i])return
      const art=document.createElement('div')
      art.className='sis-plan-art'
      art.innerHTML='<svg viewBox="0 0 320 151" aria-hidden="true" focusable="false">'+plans[i]+'</svg>'
      card.prepend(art)
    })
    grid.after(stage4D(box,model))
  }
  if(path==='/biens') {
    const samples=[()=>parcel(box),model,()=>residences(box)]
    root.querySelectorAll('.card.property').forEach((card,i)=>{
      const photo=card.querySelector('img')
      if(!photo||!samples[i])return
      const scene=document.createElement('div')
      scene.className='sis-stage sis-property-model'
      scene.setAttribute('role','img')
      scene.setAttribute('aria-label',assetTitles[i]+' (illustration)')
      scene.innerHTML='<div class="sis-world" aria-hidden="true"><div class="sis-shadow"></div>'+samples[i]()+'</div>'
      photo.replaceWith(scene)
    })
  }
}
