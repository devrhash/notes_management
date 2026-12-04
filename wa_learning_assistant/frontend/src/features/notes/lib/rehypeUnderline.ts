import type { Element, ElementContent, Root, RootContent } from 'hast'

type Parent = Root | Element
const OPEN = /^<u>$/i
const CLOSE = /^<\/u>$/i

/**
 * Markdown has no underline, so the editor writes <u>…</u>. This plugin turns only those two tags into a real
 * <u> element. Every other piece of raw HTML is removed, so a shared note cannot add markup or scripts.
 * (A full HTML parser such as rehype-raw would also work, but it is large and allows more than we need.)
 */
export function rehypeUnderline() {
  return (tree: Root) => walk(tree)
}

function walk(parent: Parent): void {
  const out: (RootContent | ElementContent)[] = []
  const stack: Element[] = []
  const target = () => (stack.length ? stack[stack.length - 1]!.children : out) as (RootContent | ElementContent)[]

  for (const child of parent.children) {
    if (child.type === 'raw') {
      const tag = child.value.trim()
      if (OPEN.test(tag)) {
        const u: Element = { type: 'element', tagName: 'u', properties: {}, children: [] }
        target().push(u)
        stack.push(u)
      } else if (CLOSE.test(tag) && stack.length) {
        stack.pop()
      }
      continue // any other raw HTML is dropped
    }
    if (child.type === 'element') walk(child)
    target().push(child)
  }
  parent.children = out as typeof parent.children
}
