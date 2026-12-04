import type { Topic } from '../types'
import { buildTree } from './buildTree'

const topic = (id: number, title: string, parent_id: number | null): Topic => ({
  id,
  title,
  path: title,
  parent_id,
  note_count: 0,
  last_used_at: null,
})

describe('buildTree', () => {
  it('nests children under parents and sorts by title', () => {
    const tree = buildTree([topic(1, 'physics', null), topic(2, 'optics', 1), topic(3, 'history', null), topic(4, 'atoms', 1)])
    expect(tree.map((n) => n.topic.title)).toEqual(['history', 'physics'])
    expect(tree[1]?.children.map((n) => n.topic.title)).toEqual(['atoms', 'optics'])
  })

  it('treats a topic with an unknown parent as a root', () => {
    expect(buildTree([topic(5, 'orphan', 99)]).map((n) => n.topic.id)).toEqual([5])
  })
})
