import { useId } from 'react'
import { useTopics } from '../hooks'

interface TopicInputProps {
  value: string
  onChange: (value: string) => void
  label?: string
  placeholder?: string
  id?: string
}

/** A text field that suggests the topics you already have. Use "/" for sub-topics. */
export function TopicInput({ value, onChange, label = 'Topic', placeholder = 'e.g. physics/optics', id }: TopicInputProps) {
  const generated = useId()
  const inputId = id ?? `topic-${generated}`
  const listId = `${inputId}-options`
  const { data: topics = [] } = useTopics()

  return (
    <div>
      {label && <label htmlFor={inputId}>{label}</label>}
      <input
        id={inputId}
        list={listId}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        autoCapitalize="none"
        autoCorrect="off"
        maxLength={400}
      />
      <datalist id={listId}>
        {topics.map((t) => (
          <option key={t.id} value={t.path} />
        ))}
      </datalist>
    </div>
  )
}
