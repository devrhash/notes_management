import type { ReactNode } from 'react'
import styles from './AppLayout.module.css'
import { BottomNav, type NavItem } from './BottomNav'

export function AppLayout({ nav, children }: { nav: NavItem[]; children: ReactNode }) {
  return (
    <div className={styles.shell}>
      <main className={styles.main}>{children}</main>
      <BottomNav items={nav} />
    </div>
  )
}
