# Learning Assistant — web app

React 19 + TypeScript + Vite. Data with TanStack Query, routes with React Router.
An installable PWA: `public/sw.js` shows the push notifications and opens the answer page on a tap.

## Commands
```bash
npm install
npm run dev        # http://localhost:5173, /api goes to http://localhost:8000 (set API_TARGET to change)
npm run build      # type-check, then build into dist/ (FastAPI serves dist/ at /)
npm run lint
npm test
```

## Structure
```
public/
  sw.js                    service worker: push → notification, tap → open /inbox/<id>
  manifest.webmanifest     makes the app installable
  icons/
src/
  main.tsx                 entry: registers the service worker, renders <App />
  app/                     App, providers, router, signed-in layout, 404 page
  components/
    ui/                    Button, Card, Alert, Badge, EmptyState, PageHeader, Spinner
    layout/                AppLayout, BottomNav, ReadingControls (theme and note text size)
  features/                one folder per feature; other code imports only from its index.ts
    auth/                  token sign-in, RequireAuth, useAuth
    capture/               record (useRecorder + MediaRecorder), upload files, type a note
    inbox/                 notes that wait for a topic, and the answer page
    notes/                 API, query hooks, NoteCard, NoteAudio, AudioList, types
    topics/                API, hooks, TopicPicker, TopicInput
    library/               /topics: the topic tree and its notes on the left, the open topic or note on the
                           right, with the audio list and reading controls in the upper toolbar
    note-detail/           NoteDetail (one note with mind map, questions, shares, comments) and its page
    notifications/         push subscription, service worker messages, settings UI
    settings/              settings page
  lib/                     HTTP client, token store, query client, formatting, audio and base64 helpers,
                           reading preferences, note titles and reading time, motivational texts
  hooks/useBreakReminder   the 20-20-20 eye break reminder in the library
  config/env.ts            VITE_API_BASE_URL (empty = same origin)
  styles/global.css        design tokens (themes: paper, sepia, night) and base styles
  styles/prose.css         note text: book font, about 68 characters a line, line height 1.75
  test/setup.ts
```

Rules:
- A feature has `api.ts` (HTTP calls), `hooks.ts` (React Query), `types.ts`, `components/`, `pages/` and `index.ts`.
- Shared UI goes in `components/`; code without React goes in `lib/`.
- Styles are CSS Modules next to their component; colors and sizes come from the tokens in `global.css`.
- Import with the `@/` alias (`@/features/notes`), not with long relative paths.
