// Chargement et décodage de la séquence d'images, adaptés à la connexion et au téléphone.
// Les fichiers téléchargés restent compressés ; seules les images proches de l'écran sont décodées.
const VERSION = 5               // à augmenter quand les images changent : elles restent 30 jours en cache
const LEGER = 0, NET = 1
const DOSSIERS = ['leger', 'net']
const PAS_GROSSIER = 4          // trame de base, chargée pour tout le monde
const PAS_REPERE = 32           // images toujours décodées : un saut dans la page montre aussitôt quelque chose
const AVANCE = 40, RECUL = 8    // images téléchargées autour de la position
const DECODE_AVANCE = 8, DECODE_RECUL = 3
const DEBIT_MIN = 60            // Ko/s ; en dessous on s'en tient à la trame de base
const DELAI = 30000, ESSAIS = 3

const moyenne = (avant, x) => (avant === undefined ? x : avant * 0.8 + x * 0.2)

/** Décode hors du fil principal quand le navigateur le permet. */
async function decoder(blob) {
  if (window.createImageBitmap) return createImageBitmap(blob)
  const img = new Image()
  img.src = URL.createObjectURL(blob)
  try { await img.decode() } finally { URL.revokeObjectURL(img.src) }
  return img
}

export class Sequence {
  constructor({ dossier, n, debitNet }, surImage) {
    Object.assign(this, { dossier, n, debitNet, surImage })
    this.prets = 0
    this.position = 0
    this.pose = null
    this.sens = 1
    this.blobs = [Array(n), Array(n)]
    this.images = [new Map(), new Map()]
    this.demandes = [new Map(), new Map()]    // nombre d'essais ; Infinity : ne plus demander
    this.enDecodage = new Set()
    this.actifs = 0
    this.octets = this.temps = 0
    this.base = []
    for (let pas = PAS_REPERE; pas >= PAS_GROSSIER; pas /= 2) {
      for (let i = 0; i < n; i += pas) if (!this.base.includes(i)) this.base.push(i)
    }
    if (!this.base.includes(n - 1)) this.base.splice(1, 0, n - 1)
    this.prioritaires = this.base.filter(i => i % 8 === 0 || i === n - 1)
  }

  demarrer() {
    this.lance = true
    this.telecharger()
  }

  /** 0 : trame de base ; 1 : toutes les images légères ; 2 : images nettes. */
  niveau() {
    const c = navigator.connection
    if (c?.saveData || /2g/.test(c?.effectiveType)) return 0
    const debit = this.debit()
    if (debit === undefined || debit < DEBIT_MIN || this.decodageLeger > 150) return 0
    const faible = navigator.deviceMemory <= 1 || this.decodageLeger > 80 || this.decodageNet > 160
    return debit < this.debitNet || faible ? 1 : 2
  }

  /** Ko/s mesurés pendant les téléchargements. */
  debit() {
    return this.octets > 60000 ? this.octets / 1024 / Math.max(0.001, this.temps / 1000) : undefined
  }

  /** arret : image sur laquelle le visiteur s'est posé, toujours montrée en version nette. */
  viser(x, arret = null) {
    const i = Math.floor(x), pose = arret !== this.pose
    this.pose = arret
    if (i === this.position) {
      if (pose) { this.telecharger(); this.preparer() }
      return
    }
    this.sens = i > this.position ? 1 : -1
    this.position = i
    this.telecharger()
    this.preparer()
  }

  libre(niv, i) {
    return i >= 0 && i < this.n && !this.blobs[niv][i] && !this.demandes[niv].has(i)
  }

  suivante() {
    const economie = navigator.connection?.saveData
    if (this.pose !== null && !economie && this.libre(NET, this.pose)) return [NET, this.pose]
    const premiere = this.prioritaires.find(i => this.libre(LEGER, i))
    if (premiere !== undefined) return [LEGER, premiere]
    const niveau = this.niveau()
    // Au plus près de la position d'abord ; les vrais rendus (images paires) avant les calculées.
    const niv = niveau === 2 ? NET : LEGER
    for (const [pas, decale] of niveau ? [[4, 0], [2, 0], [1, 0]] : [[4, 0]]) {
      const depart = Math.floor(this.position / pas) * pas + decale
      for (let d = 0; d <= AVANCE; d += pas) {
        const devant = depart + d * this.sens, derriere = depart - d * this.sens
        if (this.libre(niv, devant)) return [niv, devant]
        if (d <= RECUL && this.libre(niv, derriere)) return [niv, derriere]
      }
    }
    const reste = this.base.find(i => this.libre(LEGER, i))
    if (reste !== undefined) return [LEGER, reste]
    // Connexion lente, trame de base chargée : on la double en net devant le visiteur.
    if (niveau === 0 && !economie) {
      for (let i = Math.floor(this.position / PAS_GROSSIER) * PAS_GROSSIER, d = 0; d <= AVANCE; d += PAS_GROSSIER) {
        if (this.libre(NET, i + d * this.sens)) return [NET, i + d * this.sens]
      }
    }
  }

  telecharger() {
    if (!this.lance || this.arret) return
    const paralleles = this.octets && this.niveau() === 0 ? 4 : 6
    while (this.actifs < paralleles) {
      const choix = this.suivante()
      if (!choix) return
      this.charger(...choix)
    }
  }

  async charger(niv, i) {
    this.demandes[niv].set(i, Infinity)
    if (!this.actifs++) this.debut = performance.now()
    const abandon = new AbortController()
    const minuterie = setTimeout(() => abandon.abort(), DELAI)
    try {
      const url = `${this.dossier}/${DOSSIERS[niv]}/${String(i).padStart(3, '0')}.webp?v=${VERSION}`
      const r = await fetch(url, { signal: abandon.signal })
      if (!r.ok) throw new Error(r.status)
      const blob = await r.blob()
      this.blobs[niv][i] = blob
      this.octets += blob.size
      if (niv === LEGER) this.prets++
    } catch {
      this.reessayer(niv, i)
    } finally {
      clearTimeout(minuterie)
      const t = performance.now()
      this.temps += t - this.debut
      this.debut = t
      this.actifs--
      // Mesure glissante : la connexion peut changer en cours de route.
      if (this.octets > 600000) { this.octets /= 2; this.temps /= 2 }
    }
    this.telecharger()
    this.preparer()
  }

  reessayer(niv, i) {
    this.echecs ||= new Map()
    const cle = niv + ':' + i, fois = (this.echecs.get(cle) || 0) + 1
    this.echecs.set(cle, fois)
    if (fois < ESSAIS) setTimeout(() => { this.demandes[niv].delete(i); this.telecharger() }, 2000 * fois)
  }

  /** Images à garder décodées, de la plus urgente à la moins urgente. */
  voulues() {
    const l = []
    for (let d = 0; d <= DECODE_AVANCE; d++) {
      l.push(this.position + d * this.sens)
      if (d && d <= DECODE_RECUL) l.push(this.position - d * this.sens)
    }
    return l.filter(i => i >= 0 && i < this.n)
  }

  preparer() {
    if (this.arret) return
    const voulues = this.voulues()
    const garder = new Set(voulues)
    if (this.pose !== null) garder.add(this.pose)
    for (const niv of [LEGER, NET]) {
      for (const [i, image] of this.images[niv]) {
        if (garder.has(i) || (niv === LEGER && this.repere(i))) continue
        image.close?.()
        this.images[niv].delete(i)
      }
    }
    const net = this.niveau() !== 1
    const manque = (niv, i) => this.blobs[niv][i] && !this.images[niv].has(i) && !this.enDecodage.has(niv + ':' + i)
    const file = []
    if (this.pose !== null && manque(NET, this.pose)) file.push([NET, this.pose])
    for (const i of voulues) {
      if (net && manque(NET, i)) file.push([NET, i])
      else if (!(net && this.blobs[NET][i]) && manque(LEGER, i)) file.push([LEGER, i])
    }
    for (const i of this.base) if (this.repere(i) && manque(LEGER, i)) file.push([LEGER, i])
    for (const [niv, i] of file) {
      if (this.enDecodage.size >= 2) return
      this.decoder(niv, i)
    }
  }

  repere(i) { return i % PAS_REPERE === 0 || i === this.n - 1 }

  async decoder(niv, i) {
    const cle = niv + ':' + i
    this.enDecodage.add(cle)
    const t = performance.now()
    try {
      const image = await decoder(this.blobs[niv][i])
      const nom = niv ? 'decodageNet' : 'decodageLeger'
      this[nom] = moyenne(this[nom], performance.now() - t)
      if (this.arret) return image.close?.()
      this.images[niv].set(i, image)
      this.surImage()
    } catch {
      this.blobs[niv][i] = undefined      // fichier abîmé : on le redemande
      this.reessayer(niv, i)
    } finally {
      this.enDecodage.delete(cle)
    }
    this.preparer()
  }

  arreter() {
    this.arret = true
    for (const m of this.images) { for (const im of m.values()) im.close?.(); m.clear() }
  }

  lire(i) {
    const niv = this.images[NET].has(i) ? NET : LEGER
    const image = this.images[niv].get(i)
    return image && { image, cle: niv + ':' + i }
  }

  proche(i) {
    for (let d = 0; d < this.n; d++) {
      const v = this.lire(i - d) || this.lire(i + d)
      if (v) return v
    }
  }

  /** À l'arrêt : l'image nette demandée, sinon la plus proche en attendant. */
  arretSur() { return this.lire(this.pose) || this.proche(this.pose) }

  /** Les deux images qui encadrent x et le fondu de l'une à l'autre. */
  autour(x) {
    const i = Math.floor(x)
    let a, b, da = 0, db = 1
    while (da < PAS_GROSSIER && !(a = this.lire(i - da))) da++
    while (db <= PAS_GROSSIER && !(b = this.lire(i + db))) db++
    if (!a) return { a: this.proche(i) }
    const alpha = (x - i + da) / (da + db)
    return b && alpha > 0.02 ? { a, b, alpha } : { a }
  }
}
