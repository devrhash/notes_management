import { NavLink } from 'react-router'
import styles from './AppLayout.module.css'

export interface NavItem {
  to: string
  label: string
  icon: string
  /** A red number on the item, for example notes in the inbox. */
  count?: number
}

export function BottomNav({ items }: { items: NavItem[] }) {
  return (
    <nav className={styles.nav} aria-label="Main">
      {items.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.to === '/'}
          className={({ isActive }) => [styles.navLink, isActive && styles.active].filter(Boolean).join(' ')}
        >
          <span className={styles.navIcon} aria-hidden="true">
            {item.icon}
          </span>
          {item.label}
          {item.count ? (
            <span className={styles.count} aria-label={`${item.count} waiting`}>
              {item.count > 99 ? '99+' : item.count}
            </span>
          ) : null}
        </NavLink>
      ))}
    </nav>
  )
}
