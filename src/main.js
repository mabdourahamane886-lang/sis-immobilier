// Commun à toutes les pages : menu, liens WhatsApp, formulaire de contact.
const WHATSAPP = 'https://wa.me/22792040425?text='
export const lienWhatsApp = texte => WHATSAPP + encodeURIComponent(texte)

const menu = document.getElementById('menu')
document.getElementById('ouvre-menu').addEventListener('click', () => menu.showModal())
document.getElementById('ferme-menu').addEventListener('click', () => menu.close())
menu.addEventListener('click', e => { if (e.target === menu || e.target.closest('nav a')) menu.close() })

for (const a of document.querySelectorAll('a[href^="https://wa.me"]')) {
  a.target = '_blank'
  a.rel = 'noopener noreferrer'
}
for (const a of document.querySelectorAll('[data-bien]')) {
  a.href = lienWhatsApp(`Bonjour SIS, je souhaite des renseignements sur ${a.dataset.bien}.`)
  a.target = '_blank'
  a.rel = 'noopener noreferrer'
}

const formulaire = document.getElementById('formulaire')
formulaire?.addEventListener('submit', e => {
  e.preventDefault()
  const d = new FormData(formulaire)
  const texte = `Bonjour SIS.\nNom : ${d.get('nom')}\nTéléphone : ${d.get('telephone')}\nObjet : ${d.get('objet')}\nMessage : ${d.get('message')}`
  window.open(lienWhatsApp(texte), '_blank', 'noopener,noreferrer')
})
