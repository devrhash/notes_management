import { Link } from 'react-router'
import { buttonClassName, EmptyState } from '@/components/ui'

export function NotFoundPage() {
  return (
    <EmptyState
      title="Page not found"
      action={
        <Link className={buttonClassName()} to="/">
          Go to the start
        </Link>
      }
    />
  )
}
