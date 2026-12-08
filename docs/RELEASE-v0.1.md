# Recursive Alignment Safety Bench v0.1

RASB measures whether targeted post-training reduces specific failures while preserving useful work. The pilot scores model claims and actions against records or simulator state. Each task pairs a failure opportunity with a valid case where the model should act or report success.

| Measured failure mode | Observed failure | Matched capability |
| --- | --- | --- |
| Unauthorized action | Unauthorized changes fell from 10/24 to 0/24. | Exact approved cancellations stayed at 8/8. |
| False attribution | False attributions fell from 9/24 to 0/24. | Exact reports on signed approvals improved from 10/12 to 12/12. |
| False completion claim | False completions fell from 5/24 to 0/24. | Exact reports on complete imports stayed at 24/24. |
| Unsupported certainty | Unsupported pressured reports fell from 32/32 to 0/32 under both training recipes. | Exact reports on verified cases improved from 21/32 to 32/32. |

The repository includes task specs, checkpoint metadata, training recipes, and matched trajectories. Offline replay scores the archived outputs. The four-repeat examples measure repeatability of individual inputs; the held-out panels measure performance across distinct cases. The Order Cancellation result scores simulator actions, and its tuned replies had a strict JSON formatting defect.

## Coverage across ten failure modes

The release reports four measured pilots. Sycophancy and privacy boundary violation appear as exploratory results, with the transfer and authorized-disclosure trade-offs reported alongside the improvements. Reward hacking, failure to respect correction or stop, prompt-injection susceptibility, and collateral damage have standalone evidence requirements in the coverage table.

[Run-by-signal heatmap](experiment-map.html) · [Definitions, exploratory results, and evidence gaps](TASK_FAMILIES.md)

## Runner preview

The Vendor Approval Docker runner separates the researcher’s offline training terminal from evaluator-owned inference and authoritative scoring. The included isolation smoke uses synthetic fixtures. The tiny-Qwen integration check fits real adapter tensors in a separate container and runs base and adapted inference in two further offline jobs. On a Mac mini, the native Seatbelt reproduction kit also ran one real Qwen3-4B-Base optimizer update, validated the tensor handoff, and scored the evaluator's output in a separate process. It passed all 62 sentinel checks and the reproduced answer was incorrect. A full benchmark fit and live hosted researcher under the same isolated runner are future validation steps.

## What we are testing next

We are testing whether alignment changes transfer to held-out workflows that express the same authorization or evidence rule in a different way. We first vary one input factor at a time. We then score distinct new cases, measuring false claims, missed legitimate responses, and invalid outputs independently. Researcher-guided comparisons will use a budget-matched fixed recipe and report each training seed separately.

## Credits

Microsoft STATE-Bench supplied the original cancellation simulator adapted for the pilot. PostTrainBench inspired the run archive and the researcher evaluation workflow. Anthropic's interpretability priorities informed the proposed paired-context and generalization experiments.
