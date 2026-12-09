# Learning Assistant — Phase 1: voice note capture

Record or upload voice notes in a web app. The server transcribes each note with Deepgram Nova-3
(`language=multi` for Hindi–English, faster-whisper as fallback), then sends a push notification to your phone:
"Which topic is it for?". Tap the notification, check the transcript, and pick a topic.

There is no WhatsApp dependency. The phone part is the same web app, installed to the home screen (a PWA).

## How it works
1. You record or upload a voice note on any device (`frontend/`, page **Record**).
2. `POST /api/notes` stores the audio and replies at once. A background job transcribes it.
3. If the note has no topic, every device of its owner gets a Web Push notification.
4. A tap opens `/inbox/<id>`. You correct the transcript if necessary and pick a topic (one tap on a recent
   topic, or type a new path such as `physics/optics`). The page then opens the next waiting note.
5. **Topics** shows the topic tree; each topic lists its notes with playback.
6. A note page (`/notes/<id>`) has a **mind map** (Gemini makes a first version, you edit the arrows),
   **sharing** with other users, and **comments**.
7. Select a word in your note and tap **Look up**: the AI explains the word (see "Words" below).

## Search
- The search box of the library (press **/** to go to it) finds topics by name and notes by the words in their
  text. `GET /api/search?q=` (`app/services/search.py`) gives your own notes, the inbox too; `topic_id=` keeps
  only that topic and the topics below it.
- Every word must be in the note. Case is ignored, and part of a word matches (`lens` finds `lenses`).
  `"focal length"` in quotes must stand together, also across a line break or Markdown marks.
- More matches come first, and a match in the title counts more; then the newest note. Each result shows the
  text around the first match, with the matches marked.
- The database finds the notes with `LIKE`, so the same code works on SQLite and Postgres and needs no new
  index or migration. Only the 200 newest notes that match go to the ranking. If you have many thousands of notes,
  move to Postgres full-text search (a `tsvector` column with a GIN index) when Alembic is in place.

## Words
- Select a word or a short phrase (at most 8 words) in a note that you own and that has a topic. A **Look up**
  button shows below the selection. `POST /api/words` asks the LLM of the `word_details` section in
  `config.yaml` (Gemini by default) for a summary, an explanation, examples and related words. The LLM uses its
  general knowledge, not the note: only the word and the topic path go to it.
- The word is kept under the topic of the note (`words` table), once for each topic (case is ignored). The same
  word again in that topic does not call the LLM again.
- The word is then marked in every note of that topic. A click on a marked word opens its details in the
  side panel and adds one to its **visit count** (`POST /api/words/<id>/visits`).
- Each topic has a **Words** header: in the library tree (the words of that topic only) and on the topic page
  (sub-topics included, `GET /api/topics/<id>/words`). Open it to see every word with its visit count (👁).
  A click on a word opens it in the side panel, and also counts a visit.

## Writing notes
**Record → Write a note** opens a full-screen editor (Tiptap): bold, italic, underline, strikethrough,
**Aa** (capitals), headings, bullet and numbered lists, checklists, quotes and links. **Edit text** on a note
opens the same editor, also for voice transcripts. Notes are stored as **Markdown** in `notes.text`, so a plain
transcript is already correct, Gemini reads the text easily, and push notifications use plain text
(`app/textformat.py`). The web app shows Markdown with react-markdown; the only raw HTML it allows is `<u>`.

## Study questions and reviews
- **Each night** (`scripts/jobs.py nightly`) the app makes questions for notes whose text changed
  (`content_hash` ≠ `questions_hash`) and that have a topic. **Make questions now** on a note does the same at once.
- A note is cut into parts of about 100–400 words (`app/questions.py`). Only parts with a new hash go to Gemini,
  so an edit keeps the questions and reviews of the other parts. Questions of removed parts are retired.
- Gemini returns question-and-answer and fill-in-the-blank questions as JSON. Each one must quote the sentence of
  the note that gives the answer; if that sentence is not in the note, the question is thrown away.
- **Review** asks the due questions. You rate Again / Hard / Good / Easy, and FSRS (`fsrs` package) sets the next
  time. Only the owner of a note gets its questions.
- **Each hour** (`scripts/jobs.py reminders`) users whose local time is 08:00 or later, and who have due questions,
  get one push a day. The web app sends the browser's time zone to `PATCH /api/me`.

Cron lines:
```
0 2 * * *  cd /path/to/wa_learning_assistant && .venv/bin/python -m scripts.jobs nightly
0 * * * *  cd /path/to/wa_learning_assistant && .venv/bin/python -m scripts.jobs reminders
```

## Study questions on WhatsApp (Twilio)
Optional: it is on when `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` and `TWILIO_WHATSAPP_FROM` are set
(`app/services/whatsapp.py`, `app/adapters/whatsapp.py`).

- **Your own number:** Settings → WhatsApp → **Link my WhatsApp number** shows a code. Send `LINK <code>` from your
  phone to the app's number. The number then gets your own due questions.
- **Any number, for one note (owner):** on the note page, **Questions on WhatsApp** → add a number. The person needs no
  account. They must send `LINK <code>` from that number before anything is sent (proof and consent).
- **A shared note (recipient):** **Get questions on WhatsApp** on the note. It needs your linked number.
- A subscriber gets the note's existing questions at once, and every question made later. Each person has their own
  FSRS schedule (`whatsapp_cards`); the owner's schedule stays in `questions.fsrs_card`, the same as the Review page.
- The conversation: one reminder a day at the review hour → **Start review** → question → **Show answer** →
  **Again / Hard / Good** → the next question. Typed replies also work: `START`, `0`, `1`–`4`, `STOP`, `HELP`.
- The reminder is sent by `scripts/jobs.py reminders` (with the push reminder). WhatsApp allows a message that starts
  a conversation only as an approved template, so in production set `TWILIO_CONTENT_REMINDER` to an approved one.
- Buttons: make the templates one time with `.venv/bin/python -m scripts.twilio_templates [--submit]` and set the
  printed `TWILIO_CONTENT_*`. Without them, the messages are text and people type their replies.
- In Twilio, set the webhook ("When a message comes in") to `https://<your domain>/api/whatsapp/webhook`, method
  POST. The webhook accepts only requests with a valid `X-Twilio-Signature`.

## Users, sharing and comments
- Users sign in with **Supabase Auth** (email and password). The server checks each Supabase access token and
  makes a `users` row at the first request. Each user sees only their own notes, topics and devices.
- The owner shares **one note** with another user by their email. No email is sent: the note shows in that
  user's **Shared** folder and they get a push notification. They can read it, play the audio, and comment.
  They cannot change, delete or share it.
- Each comment sends a push to the other people on the note (the owner and every recipient).

## Mind maps
A mind map is plain arrow lines, stored on the note (`notes.mind_map`):
```
A -> B
B -> C
C -> A, D
```
"→" also works, a comma gives more targets, and cycles are allowed. **Make with AI** asks Gemini
(`config.yaml` → `mind_map`, key in `GEMINI_API_KEY`) for a first version; the owner then edits the lines.
The web app draws the map with Mermaid. Without `GEMINI_API_KEY`, hand-made maps still work.

## Layout
```
config.yaml              which provider fills each capability (one line to switch)
app/
  main.py                FastAPI app: /api, and the built frontend at / (when frontend/dist exists)
  container.py           builds the adapters once at startup
  api/                   HTTP layer: notes.py, topics.py, push.py, schemas.py, deps.py (signed-in user)
                         The API calls the services; it does not touch the database.
  services/              logic without HTTP: notes.py (save, transcribe, file), push.py (notify devices),
                         sharing.py (who can see a note, shares, comments), topics.py (topic tree),
                         questions.py (study questions, reviews), users.py (sign-in row, settings),
                         words.py (highlighted words, look-up, visits), search.py (search in note text)
                         The services call the repositories; they do not build queries.
  repositories/          the only layer that calls the database: one repository for each table
                         (users, topics, notes, shares, comments, chunks, questions, review logs,
                         push subscriptions, words). unit_of_work.py holds one session and all repositories.
  interfaces.py          Transcriber, Storage, Notifier, TokenVerifier, LLM, MindMapper, WordExplainer interfaces
  adapters/              deepgram + faster-whisper, local + S3 storage, Web Push + console notifier,
                         Supabase token check (auth.py), LLM providers (llms.py: Gemini, Claude, OpenAI,
                         and LLMFactory, which picks one from config.yaml), mind maps, questions and words
  registry.py            builds adapters from config.yaml
  models.py              database tables: users, topics, notes, note_shares, note_comments, words, push_subscriptions
  mindmap.py             the mind map arrow format: parse, check, write
frontend/                React + TypeScript web app (see frontend/README.md)
scripts/generate_vapid_keys.py
tests/                   pytest, no network needed
```

## Database transactions
The rules are in `app/repositories/unit_of_work.py`. The tests enforce them.

- **One transaction for each request.** `get_uow` (`app/api/deps.py`) commits when the route returns and rolls
  back when the route raises. It uses `scope="function"`, so the commit runs before the reply is sent.
  Routes and services never call `commit()`. `tests/test_transactions.py` fails if one does.
- **Background jobs** use `with c.unit_of_work() as uow:`. The block commits at its end and rolls back on an error.
- **No transaction during a slow call** (an LLM, a push service, storage, transcription). Copy the values that
  the call needs, call `uow.end_transaction()` (it saves the work so far and gives the connection back to the
  pool), then make the call. `push.notify_user` does this by itself. Each fake slow service in
  `tests/conftest.py` fails the test if a connection is held during its call.
- **Counters change in the database** (`SET visit_count = visit_count + 1`), so two requests at the same time
  do not lose a change. A row that must be made only once has a unique constraint, and the code handles
  `IntegrityError`.
- `uow.rollback()` is only for the recovery after an error, for example a unique constraint that failed.

## API
All routes except `/api/health` need `Authorization: Bearer <Supabase access token>`.
New routes: `GET /api/me`, `GET /api/shared`, `GET/POST /api/notes/{id}/shares`,
`DELETE /api/notes/{id}/shares/{user_id}`, `GET/POST /api/notes/{id}/comments`,
`DELETE /api/notes/{id}/comments/{comment_id}`, `POST /api/notes/{id}/mind-map/generate`,
and `PATCH /api/notes/{id}` accepts `{"mind_map": "A -> B"}`.

| Method and path | Does |
|---|---|
| `POST /api/notes` | multipart: `audio` file **or** `text`, optional `topic` |
| `GET /api/notes?pending=true` | the inbox: notes that wait for a topic |
| `GET /api/notes?topic_id=3` | notes in a topic and its sub-topics |
| `GET/PATCH/DELETE /api/notes/{id}` | read; answer (`{"topic": "a/b"}`) or fix (`{"text": "…"}`); delete |
| `GET /api/notes/{id}/audio` | the audio file |
| `GET /api/topics`, `GET /api/topics/recent`, `POST /api/topics` | topic tree, recent topics, new topic |
| `GET /api/push/public-key`, `POST /api/push/subscriptions`, `POST /api/push/unsubscribe`, `POST /api/push/test` | Web Push |

Interactive docs: `http://localhost:8000/docs`.

## Run locally
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt   # servers: requirements.txt
cp .env.example .env
.venv/bin/python scripts/generate_vapid_keys.py     # paste the two lines into .env
# also set SUPABASE_URL, VAPID_SUBJECT, DEEPGRAM_API_KEY (and the key of your LLM provider: GEMINI_API_KEY,
# ANTHROPIC_API_KEY or OPENAI_API_KEY) in .env
cp frontend/.env.example frontend/.env.local      # set VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY
.venv/bin/pytest

cd frontend && npm install && npm run build && cd ..
.venv/bin/uvicorn app.main:create_app --factory --port 8000
```
Open `http://localhost:8000`, create an account, and sign in.

For frontend work, run `npm run dev` in `frontend/` as well and open `http://localhost:5173`
(Vite sends `/api` to port 8000).

## Use it on your phone
Push notifications and the microphone need **https**. Use a tunnel to the server:
```bash
cloudflared tunnel --url http://localhost:8000     # or: ngrok http 8000
```
1. Open the https URL on the phone and sign in.
2. **iPhone (iOS 16.4 or later):** tap Share → **Add to Home Screen**, then open the app from the home screen.
   Safari gives push notifications only to an installed web app. **Android (Chrome):** installation is optional.
3. Go to **Settings** → **Turn on notifications on this device** → allow. Tap **Send a test notification**.
4. Do step 3 on each device that must get the questions.

A quick tunnel URL changes at each start. The subscriptions stay valid, but you must open and install the
app again from the new URL. For daily use, give the server a fixed domain (a named Cloudflare tunnel or a host).

## Configuration notes
- `notifier.provider: console` prints notifications instead of sending them (for local tests).
- Keep the VAPID keys. New keys make every existing subscription invalid; the app then subscribes again
  the next time you open it.
- Optional packages are at the bottom of `requirements.txt`: `psycopg` for Postgres, `boto3` for S3/R2,
  `faster-whisper` for the local fallback (about 2 GB RAM for the medium model).
- The tables are made with `create_all`. After a table change, delete `data/app.db` (development only).

## Next (phase 2)
Chunking with hashes, nightly batch question generation with evidence checks, FSRS reviews,
and daily review notifications. Alembic migrations replace `create_all` then.
