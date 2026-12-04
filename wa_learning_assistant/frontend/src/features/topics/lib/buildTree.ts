import type { Topic, TopicNode } from '../types'

/** Turn the flat topic list from the API into a tree, sorted by title at each level. */
export function buildTree(topics: Topic[]): TopicNode[] {
  const nodes = new Map<number, TopicNode>(topics.map((t) => [t.id, { topic: t, children: [] }]))
  const roots: TopicNode[] = []
  for (const node of nodes.values()) {
    const parent = node.topic.parent_id === null ? undefined : nodes.get(node.topic.parent_id)
    if (parent) parent.children.push(node)
    else roots.push(node)
  }
  const sort = (list: TopicNode[]) => {
    list.sort((a, b) => a.topic.title.localeCompare(b.topic.title))
    list.forEach((n) => sort(n.children))
    return list
  }
  return sort(roots)
}
