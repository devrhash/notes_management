# Learning Assistant — Phase 1: voice note capture

Record or upload voice notes in a web app. The server transcribes each note with Deepgram Nova-3
(`language=multi` for Hindi–English, faster-whisper as fallback), then sends a push notification to your phone:
"Which topic is it for?". Tap the notification, check the transcript, and pick a topic.

There is no WhatsApp dependency. The phone part is the same web app, installed to the home screen (a PWA).

## How it works
1. You record or upload a voice note on any device (`frontend/`, page **Record**).
2. `POST /api/notes` stores the audio and replies at once. A background job transcribes it.
3. If the note has no topic, every subscribed device gets a Web Push notification.
4. A tap opens `/inbox/<id>`. You correct the transcript if necessary and pick a topic (one tap on a recent
   topic, or type a new path such as `physics/optics`). The page then opens the next waiting note.
5. **Topics** shows the topic tree; each topic lists its notes with playback.

## Layout
```
config.yaml              which provider fills each capability (one line to switch)
app/
  main.py                FastAPI app: /api, and the built frontend at / (when frontend/dist exists)
  container.py           builds the adapters once at startup
  api/                   HTTP layer: notes.py, topics.py, push.py, schemas.py, deps.py (token check)
  services/              logic without HTTP: notes.py (save, transcribe, file), push.py (notify devices)
  interfaces.py          Transcriber, Storage, Notifier interfaces
  adapters/              deepgram + faster-whisper, local + S3 storage, Web Push + console notifier
  registry.py            builds adapters from config.yaml
  models.py              database tables: topics, notes, push_subscriptions
  topics.py              topic tree
frontend/                React + TypeScript web app (see frontend/README.md)
scripts/generate_vapid_keys.py
tests/                   pytest, no network needed
```

## API
All routes except `/api/health` need `Authorization: Bearer <APP_TOKEN>`.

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
# also set APP_TOKEN, VAPID_SUBJECT and DEEPGRAM_API_KEY in .env
.venv/bin/pytest

cd frontend && npm install && npm run build && cd ..
.venv/bin/uvicorn app.main:create_app --factory --port 8000
```
Open `http://localhost:8000` and sign in with `APP_TOKEN`.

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
