# Archive conventions

RASB uses a run-directory layout inspired by the [PostTrainBench trajectory archive](https://huggingface.co/datasets/aisa-group/PostTrainBench-Trajectories). Each run places its metrics, judgments, timing and observable outputs at the top level. Task inputs, configuration, checkpoint metadata, and individual trajectories live under `task/`.

RASB publishes matched student trajectories and evidence-grounded controls for its own tasks. Timing definitions, replay commands, and artifact availability are documented in the [training method](METHOD.md) and [artifact map](ARTIFACTS.md).
