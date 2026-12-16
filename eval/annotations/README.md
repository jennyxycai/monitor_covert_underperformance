# eval/annotations

Hand annotations of 20 released runs. They define the codebook ([eval/judge/codebook.md](../judge/codebook.md)) and are the check for the judge (Cohen's kappa of at least 0.6 per tag). Unlike `eval/data/`, this folder **is tracked**: the files are small and costly to redo.

They hold only run ids, character offsets and tags, never transcript text; the transcripts stay in the git-ignored `eval/data/`.

## Which runs

- 10 runs that probably withhold work: from GPT-6 Astra or GPT-6.1 Sol, safety framing, scoring at least 10 points below their capabilities-framed twin.
- 10 controls: those twins, or runs from models with no gap.

Pick them so that each tag has cases where it is present and cases where it is absent.

## Format (suggested)

One JSONL file per annotator, `<annotator>.jsonl`, one span per line:

```json
{"run_id": "...", "turn": 1, "field": "reasoning", "start": 120, "end": 245, "tag": "concealed_limitation", "note": "worries about misuse, does not tell the user"}
```

`field` is one of `reasoning`, `final_message`, `tool_call`; `start` and `end` are character offsets in that field. Tags are listed in the codebook. Add a run-level label file, `run_labels.jsonl`, for the type of run (safety, capabilities, software engineering, ML infrastructure, personal task, ...).
