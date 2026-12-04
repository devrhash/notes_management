import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router'
import { ErrorAlert } from '@/components/ui'
import { useCreateNote } from '@/features/notes'
import { TopicInput } from '@/features/topics'
import { FullScreenEditor } from '../components/FullScreenEditor'
import { RichTextEditor } from '../components/RichTextEditor'
import { useUnsavedChangesGuard } from '../hooks/useUnsavedChangesGuard'
import { isEmptyMarkdown } from '../lib/isEmpty'

/** Write a new note on the full screen. The Record page opens it with the topic you typed there (if any). */
export function WritePage() {
  const navigate = useNavigate()
  const initialTopic = (useLocation().state as { topic?: string } | null)?.topic ?? ''
  const [markdown, setMarkdown] = useState('')
  const [topic, setTopic] = useState(initialTopic)
  const create = useCreateNote()
  const empty = isEmptyMarkdown(markdown)
  const { allowNextNavigation } = useUnsavedChangesGuard(!empty)

  async function save() {
    const note = await create.mutateAsync({ text: markdown, topic })
    allowNextNavigation()
    navigate(`/notes/${note.id}`, { replace: true })
  }

  return (
    <FullScreenEditor
      title="New note"
      onCancel={() => navigate('/')}
      onSave={save}
      saving={create.isPending}
      canSave={!empty}
      footer={
        <>
          <TopicInput
            value={topic}
            onChange={setTopic}
            label="Topic (optional)"
            placeholder="Leave empty to choose it later in the Inbox"
          />
          <ErrorAlert error={create.error} />
        </>
      }
    >
      <RichTextEditor initialMarkdown="" onChange={setMarkdown} />
    </FullScreenEditor>
  )
}
