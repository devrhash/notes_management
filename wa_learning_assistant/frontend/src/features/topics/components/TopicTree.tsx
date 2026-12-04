import { Link } from 'react-router'
import { plural } from '@/lib/format'
import type { TopicNode } from '../types'
import styles from './TopicTree.module.css'

export function TopicTree({ nodes }: { nodes: TopicNode[] }) {
  return (
    <ul className={styles.list}>
      {nodes.map(({ topic, children }) => (
        <li key={topic.id}>
          <Link className={styles.row} to={`/topics/${topic.id}`}>
            <span className={styles.title}>{topic.title}</span>
            <span className={styles.count}>{plural(topic.note_count, 'note')}</span>
          </Link>
          {children.length > 0 && <TopicTree nodes={children} />}
        </li>
      ))}
    </ul>
  )
}
