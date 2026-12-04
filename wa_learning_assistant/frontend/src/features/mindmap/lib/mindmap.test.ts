import { parseMindMap } from './parse'
import { escapeLabel, toMermaid } from './toMermaid'

describe('parseMindMap', () => {
  it('reads arrows, commas, chains, cycles and single nodes', () => {
    const result = parseMindMap('A -> B\nB → C\n\n C -> A,  D \nE -> F -> G\nH\nA -> B')
    expect(result).toEqual({
      ok: true,
      map: {
        nodes: ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'],
        edges: [
          ['A', 'B'],
          ['B', 'C'],
          ['C', 'A'],
          ['C', 'D'],
          ['E', 'F'],
          ['F', 'G'],
        ],
      },
    })
  })

  it.each(['A ->', '-> B', 'A -> ,', 'A -> -> B'])('reports the line of %j', (bad) => {
    expect(parseMindMap(`X -> Y\n${bad}`)).toEqual({ ok: false, error: expect.stringContaining('Line 2') })
  })

  it('accepts empty text', () => {
    expect(parseMindMap('  \n')).toEqual({ ok: true, map: { nodes: [], edges: [] } })
  })
})

describe('toMermaid', () => {
  it('makes a flowchart with safe ids', () => {
    expect(toMermaid({ nodes: ['A', 'B', 'C'], edges: [['A', 'B'], ['B', 'C'], ['C', 'A']] })).toBe(
      'flowchart LR\n  n0["A"]\n  n1["B"]\n  n2["C"]\n  n0 --> n1\n  n1 --> n2\n  n2 --> n0',
    )
  })

  it('escapes characters that could break out of a label', () => {
    expect(escapeLabel('C# "x" <b>')).toBe('C#35; #quot;x#quot; #lt;b#gt;')
    expect(toMermaid({ nodes: ['a"]; click n0 call alert(1) %%'], edges: [] })).not.toContain('"]; click')
  })
})
