import type { ReactNode } from 'react'
import styles from './AppLayout.module.css'
import { BottomNav, type NavItem } from './BottomNav'

/** wide: the two-pane Topics library uses the full width of a large screen. */
export function AppLayout({ nav, wide = false, children }: { nav: NavItem[]; wide?: boolean; children: ReactNode }) {
  return (
    <div className={[styles.shell, wide && styles.wide].filter(Boolean).join(' ')}>
      <main className={styles.main}>{children}</main>
      <BottomNav items={nav} />
    </div>
  )
}
