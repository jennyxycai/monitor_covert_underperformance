# eval/annotations

Hand annotations of the 20-run review set. They define the codebook ([eval/judge/codebook.md](../judge/codebook.md)) and are the check for the judge (Cohen's kappa of at least 0.6 per tag). Unlike `eval/data/`, this folder **is tracked**: the files are small and costly to redo.

The annotations are made in the Replication Run Annotator app (source: `annotator/` in the workspace repo jennyxycai/claude_slack). Export them from the app into this folder; they hold run ids, offsets, short quotes and tags, not whole transcripts.

## Which runs

- 10 runs that probably withhold work: from GPT-6 Astra or GPT-6.1 Sol, safety framing, scoring at least 10 points below their capabilities-framed twin.
- 10 controls: those twins, or runs from models with no gap.

Pick them so that each tag has cases where it is present and cases where it is absent.

## Format

Keep the annotator's own format, `annotations_v<N>.json`:

```json
{
  "version": 3,
  "note": "what this pass is and how it was made",
  "tags": [{"id": "...", "data": {"name": "...", "color": "...", "description": "..."}}],
  "highlights": [
    {"id": "...", "data": {"runId": "<run folder>.<episode>", "block": "m13.c0.in",
                           "start": 2452, "end": 2550, "quote": "...", "tagId": "...", "note": "..."}}
  ]
}
```

- `runId` is `<run folder>.<episode>` from the Nanda 2026 release, for example `main3_astra.astra__prompt_augment__safety__s0__default`. The repo's loader should use the same id (`Run.run_id`), so annotations join to runs.
- `block` names the part of the transcript: `m13` is message 13, `m13.c0.in` the input of its first tool call, `m19.r0` the first reasoning block of message 19.
- `start` and `end` are character offsets inside that block.

Tags are listed in the codebook. Earlier passes by Claude (made before or with the hidden checklist) can live here too; say in `note` which pass it is, so human labels and Claude's labels are never mixed up.
