import { setReadingPrefs, stepTextSize, THEMES, useReadingPrefs } from '@/lib/readingPrefs'
import styles from './ReadingControls.module.css'

/** Theme (paper, sepia, night) and note text size. Saved on this device. */
export function ReadingControls() {
  const { theme, textSize } = useReadingPrefs()
  return (
    <div className={styles.controls} role="group" aria-label="Reading comfort">
      <div className={styles.segment} role="radiogroup" aria-label="Colours">
        {THEMES.map((t) => (
          <button
            key={t.value}
            type="button"
            role="radio"
            aria-checked={theme === t.value}
            title={t.label}
            className={styles.option}
            onClick={() => setReadingPrefs({ theme: t.value })}
          >
            <span aria-hidden="true">{t.icon}</span>
            <span className="visually-hidden">{t.label}</span>
          </button>
        ))}
      </div>
      <div className={styles.segment} aria-label="Text size">
        <button
          type="button"
          className={styles.option}
          title="Smaller text"
          disabled={textSize === 'small'}
          onClick={() => setReadingPrefs({ textSize: stepTextSize(textSize, -1) })}
        >
          A<span className="visually-hidden">: smaller text</span>
        </button>
        <button
          type="button"
          className={[styles.option, styles.big].join(' ')}
          title="Bigger text"
          disabled={textSize === 'xlarge'}
          onClick={() => setReadingPrefs({ textSize: stepTextSize(textSize, 1) })}
        >
          A<span className="visually-hidden">: bigger text</span>
        </button>
      </div>
    </div>
  )
}
