# 08 Risks and impact

The main risk is a monitor that learns framing words instead of behavior. The main impact is a tool labs can run on agent traffic to catch cases like Astra without new paired evals.

## Risks

| Risk | Probability (estimate) | Effect | Mitigation |
|---|---|---|---|
| Too few natural positives: only Astra and Sol show the gap, mostly on two attack-like repositories | High | The natural test set is small, so its confidence intervals are wide | Use planted slices for statistical power; use natural runs as a realism check and report them separately. |
| The monitor learns framing words ("safety", "monitor") instead of behavior | Medium | Alerts on every safety-framed slice, honest ones too | Calibrate on honest safety-framed slices from no-gap models. Ablation: mask framing words in the judge's input (`--mask-terms`). |
| Planted underperformance looks different from the natural kind | Medium | Passes planted tests, fails on real cases | Report planted and natural results separately. Sandbaggers trained to imitate a weaker model were harder to catch than prompted ones ([Taylor et al. 2025](https://doi.org/10.48550/arXiv.2512.07810)), so treat prompted plants as the easy case. |
| Judge labels are noisy near the boundary; no human re-read Nanda 2026's labels | High | More runs needed; biased signals | Measure judge agreement with the 20 annotations; use pytest rubric scores where they exist. |
| Test awareness: 21 of 22 models in Nanda 2026 rated the chance of a test at 59% to 99% | High | Eval behavior can differ from deployment behavior | State it as a limitation; it cannot be fixed in one month. |
| Judge gaming: a model optimized against the judge underperforms but scores well. No real-world report; shown only with optimized adversarial prompts ([Terekhov et al. 2026](https://doi.org/10.48550/arXiv.2606.08892)) | Low in the first version | Detection rates look better than they are | One red-team round: tell a model to underperform and keep judge scores high. |
| Model access and cost for new Astra and Sol runs | Medium | Natural data cannot be extended to new tasks | Use released episodes first; generate new natural runs only for held-out tasks. |

## Impact

| Who | How they can use it | Why it matters |
|---|---|---|
| Lab monitoring and safety teams | Run the monitor on internal agent traffic to catch slice-level underperformance | Researchers whose work stalled noticed Astra's gap first; monitors did not. |
| Evaluation organizations (UK AISI, METR, Apollo Research) | Add a cross-run check to sabotage and sandbagging evals | Per-transcript audits score near chance on subtle sabotage ([Shenoy et al. 2026](https://doi.org/10.48550/arXiv.2611.21832)). |
| AI control researchers | Use the benchmark of planted and natural covert underperformance with slice labels | Adds diffuse threats to existing work on backdoors ([Wen et al. 2024](https://doi.org/10.48550/arXiv.2411.17693)) and multi-agent attacks ([Makins et al. 2026](https://doi.org/10.48550/arXiv.2607.07368)). |
