# Notes Management

```
notes/<topic>/<note>.md   one Markdown file per note, one folder per topic
templates/note.md         copy this to start a new note
scripts/build_index.py    builds INDEX.md and searches notes
INDEX.md                  generated list of notes by topic and by keyword
```

## Workflow
1. Copy the template: `cp templates/note.md notes/<topic>/<name>.md`
2. Fill in `title`, `topic`, `keywords`, `date` at the top.
3. Rebuild the index: `python3 scripts/build_index.py`
4. Find notes by keyword or topic: `python3 scripts/build_index.py <keyword>`
5. Full-text search: `grep -ril "<word>" notes/`
