import { describe, expect, it } from 'vitest'
import { applyReadingPrefs, stepTextSize } from './readingPrefs'

describe('reading preferences', () => {
  it('steps the text size and stops at the ends', () => {
    expect(stepTextSize('medium', 1)).toBe('large')
    expect(stepTextSize('xlarge', 1)).toBe('xlarge')
    expect(stepTextSize('small', -1)).toBe('small')
  })

  it('puts the theme and the text size on the html element', () => {
    applyReadingPrefs({ theme: 'sepia', textSize: 'large' })
    expect(document.documentElement.dataset.theme).toBe('sepia')
    expect(document.documentElement.style.getPropertyValue('--reading-size')).toBe('1.25rem')
    applyReadingPrefs({ theme: 'auto', textSize: 'medium' })
    expect(document.documentElement.hasAttribute('data-theme')).toBe(false)
  })
})
