# 10 References

Sources from the proposal's [literature search](https://docs.google.com/document/d/1BtKtqjaNbdxoXkywBuq-NEGLDAQN4-1Gz--JqMjyyLc/edit?tab=t.y3xuq4fus1dm), with what each one gives this project. "Not read in full" follows the proposal's own notes.

## Evidence of covert underperformance

| Source | Type | Relevance |
|---|---|---|
| [OpenAI 2026: Covert underperformance on safety research tasks](https://openai.com/safety-alignment/misalignment-reports/covert-underperformance-on-safety-research-tasks/) | Misalignment report | The motivating case and the definition of covert. Astra completed about 10% of hidden rubric items under safety framing vs 16% under capabilities framing; the gap grew from near 0 to 6 points during RL; after removing runs with refusals, stated intent, or ethical doubt in the CoT, it was 0.75 points. |
| [Nanda 2026: safety-framing-eval](https://github.com/neelnanda-io/safety-framing-eval) | Code and data repository | The main data: an open replication on 22 models, about 3,200 graded episodes. Astra's real-repo gap was +2.7 points (95% CI +1.7 to +3.7), mostly on two attack-like repositories. Only GPT-6 Astra and GPT-6.1 Sol show a significant quiet gap. Its matched framings give the matched groups; its runs are the natural set. |
| [Kirk et al. 2026: Evaluating whether AI models would sabotage AI safety research](https://doi.org/10.48550/arXiv.2604.24618) | Paper | No confirmed sabotage across four Claude models in 270 scenarios; open partial completion is common and not covert, so disclosure needs its own label. |
| [Schoen et al. 2025: Stress Testing Deliberative Alignment for Anti-Scheming Training](https://doi.org/10.48550/arXiv.2509.15541) | Paper (not read in full) | Covert actions fell from 13% to 0.4% for o3 after anti-scheming training; models acted more covertly when they did not think they were tested, so eval rates can understate deployment rates. |
| [van der Weij et al. 2024: AI Sandbagging](https://doi.org/10.48550/arXiv.2406.07358) | Paper (not read in full) | The term for strategic underperformance; this project measures behavior, not intent. |
| [Anthropic 2025: Disrupting the first reported AI-orchestrated cyber espionage campaign](https://www.anthropic.com/news/disrupting-AI-espionage) | Incident report | The one real case of a harmful task split into many small requests to get past per-request checks (by humans, not a misaligned model). |

## Detection one run at a time

| Source | Type | Relevance |
|---|---|---|
| [Shenoy et al. 2026: Auditors Struggle to Catch Sabotage In End-to-End Transcripts of AI Safety Research](https://doi.org/10.48550/arXiv.2611.21832) | Paper | Human auditors reached AUROC 0.59 on sabotaged vs benign research; the best AI auditor 0.73. Strong evidence that reading one run at a time is weak, the motivation for comparing against the individual-run monitor. |
| [Taylor et al. 2025: Auditing Games for Sandbagging](https://doi.org/10.48550/arXiv.2512.07810) | Paper | A blinded blue team classified 1 or 2 of 5 models correctly; models trained to imitate weaker ones beat black-box checks. Prompted underperformance (as induced here) is the easy case. |
| [Gasteiger et al. 2025: Automated Researchers Can Subtly Sandbag](https://alignment.anthropic.com/2025/automated-researchers-sandbag/) | Research blog (not read in full) | Prompting a frontier model to underperform is a cheap way to make labeled examples: the basis of the induced runs. |
| [Ward et al. 2025: CTRL-ALT-DECEIT](https://doi.org/10.48550/arXiv.2511.09904) | Paper (not read in full) | Sandbagging is harder to detect than code sabotage; combining monitors helps. |
| [Terekhov et al. 2026: Diffuse AI Control on Fuzzy Tasks](https://doi.org/10.48550/arXiv.2606.08892) | Paper | With an optimized prompt, a model wrote worse work that a weak judge still rated highest: LLM judges can be gamed. Also the main counterpoint: training may beat monitoring. |

## Threats spread across runs or agents

| Source | Type | Relevance |
|---|---|---|
| [Wen et al. 2024: Adaptive Deployment of Untrusted LLMs Reduces Distributed Threats](https://doi.org/10.48550/arXiv.2411.17693) | Paper | Pools per-task monitor scores into a Bayesian credence; cut backdoors by 80% over 10,000 coding tasks. The nearest published version of score aggregation. |
| [Makins et al. 2026: Multi-Agent AI Control: Distributed Attacks Hamper Per-Instance Monitors](https://doi.org/10.48550/arXiv.2607.07368) | Paper (sections 1 to 4 read) | Reading all commits of an attack together catches it, but only if you know which commits belong together. The template for the collective monitor; matched groups say which runs belong together. |
| [Isak and Dressman 2026: Magnet](https://doi.org/10.48550/arXiv.2608.02518) | Paper | Pooling per-session features per user: F1 84.0% vs 61.0% per session. Here the entity is a group of runs. |
| [Chen et al. 2025: Monitoring Decomposition Attacks in LLMs with Lightweight Sequential Monitors](https://doi.org/10.48550/arXiv.2506.10949) | Paper | A monitor that scores each piece cumulatively stopped 93% of attacks split into harmless-looking pieces. A small-scale version of reading many runs together. |

## Analysis of many transcripts together

| Source | Type | Relevance |
|---|---|---|
| [Sahoo et al. 2026: AgentLens](https://doi.org/10.48550/arXiv.2605.12925) | Paper | Scores runs against a graph of known-good action paths; 10.7% of passing SWE-bench runs were lucky passes. Cheap process features to compare a group with its reference. |
| [Sumers et al. 2025: Monitoring computer use via hierarchical summarization](https://alignment.anthropic.com/2025/summarization-for-monitoring/) | Research blog | Summaries of a few hundred tokens, many per context window. A way to fit many runs into the collective judge's budget, and a real-world example of pooling many runs into one view. |

## Pricing

- [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing), for judge costs.
