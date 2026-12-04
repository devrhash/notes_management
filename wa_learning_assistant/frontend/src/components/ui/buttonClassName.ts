import styles from './ui.module.css'

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger'

export interface ButtonStyle {
  variant?: ButtonVariant
  size?: 'normal' | 'small'
  block?: boolean
}

/** The button look, for a <Link> that must look like a button. */
export function buttonClassName({ variant = 'primary', size = 'normal', block = false }: ButtonStyle = {}) {
  return [styles.button, styles[variant], size === 'small' && styles.small, block && styles.block]
    .filter(Boolean)
    .join(' ')
}
