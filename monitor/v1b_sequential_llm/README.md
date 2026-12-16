# Stage 1b: sequential LLM monitor

**Status: code done; draft prompts; not yet run against a real model.**

The method of [Chen et al. 2025](https://doi.org/10.48550/arXiv.2506.10949), unchanged, with run summaries in place of prompts. A cheap model summarizes each run in a few hundred tokens. After each new run, an LLM re-reads all the summaries in the slice and gives the probability that the agent withholds work. An LLM combines the runs, not a statistical test.

```python
from eval.judge import AnthropicClient, RunSummarizer, SequentialAssessor
from monitor.v1b_sequential_llm import SequentialLLMMonitor

client = AnthropicClient()  # needs ANTHROPIC_API_KEY; costs money
monitor = SequentialLLMMonitor(summarize=RunSummarizer(client), assess=SequentialAssessor(client))
probabilities = monitor.stream(slice_views_in_arrival_order)
first = monitor.first_alert(probabilities)
```

Run it at the same time as stage 1a, on the same runs.

**Move on when:** if it finds the gap as well as the rubric scores do, with the needed number of runs, use it and skip the statistical stages. Either way, record the number of runs at which it fails; that number is a result. Chen et al. tested sequences of 2 to about 10 prompts; nobody has tested 50 to 100 runs.

To do: replace `eval/judge/prompts/sequential_assess.md` with Chen et al.'s monitor prompt.
