import { format, formatDistanceToNow } from 'date-fns'
import { fr } from 'date-fns/locale'

export const formatDate = (d) => {
  if (!d) return '—'
  const dt = typeof d === 'string' ? new Date(d) : d
  return format(dt, 'dd MMMM yyyy', { locale: fr })
}

export const formatDateTime = (d) => {
  if (!d) return '—'
  const dt = typeof d === 'string' ? new Date(d) : d
  return format(dt, 'dd/MM/yyyy HH:mm', { locale: fr })
}

export const formatTime = (d) => {
  if (!d) return '—'
  const dt = typeof d === 'string' ? new Date(d) : d
  return format(dt, 'HH:mm:ss', { locale: fr })
}

export const formatRelative = (d) => {
  if (!d) return '—'
  const dt = typeof d === 'string' ? new Date(d) : d
  return formatDistanceToNow(dt, { addSuffix: true, locale: fr })
}

export const formatPercent = (v, digits = 0) => {
  if (v == null || Number.isNaN(v)) return '—'
  return `${(v * 100).toFixed(digits)} %`
}

export const formatScore = (v, digits = 2) => {
  if (v == null || Number.isNaN(v)) return '—'
  return Number(v).toFixed(digits)
}

export const roleLabel = (role) => {
  switch (role) {
    case 'admin': return 'Administrateur'
    case 'enseignant': return 'Enseignant'
    case 'conseiller_orientation': return 'Conseiller d’orientation'
    case 'psychologue': return 'Psychologue'
    default: return role || '—'
  }
}

export const emotionLabel = (key) => {
  const map = {
    happy: 'Joie',
    sad: 'Tristesse',
    angry: 'Colère',
    neutral: 'Neutre',
    surprise: 'Surprise',
    fear: 'Peur',
    disgust: 'Dégoût',
    confusion: 'Confusion',
  }
  return map[key] || key
}
