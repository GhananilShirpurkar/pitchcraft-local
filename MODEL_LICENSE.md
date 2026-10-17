# Model licensing is separate from source licensing

PitchCraft Local source code is MIT licensed. It does **not** include or license
model weights. The default remains the already installed `qwen2.5:3b`.

Verified against these primary sources on 2026-10-17:

- [Ollama qwen2.5:3b model card](https://ollama.com/library/qwen2.5:3b)
- [Qwen2.5-3B-Instruct LICENSE](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE)

The selected 3B model is under the **Qwen Research License Agreement**, not the
Apache 2.0 license used by several other Qwen2.5 sizes. The upstream agreement
limits its grant to non-commercial research/evaluation and says commercial use
requires requesting a license from the licensor (sections 1.i and 2).

Treat this project as a demonstration/evaluation with the default model. Before
using the model for paid freelance work, resolve the model's commercial licensing
with the licensor. The MIT code license does not remove those model conditions.
Review the agreement directly for your use case, including redistribution.
No model download or model-license acceptance is performed by this application.

For the exact installed weights, inspect `ollama show qwen2.5:3b --license` and
verify the local model manifest. Custom aliases may have different provenance;
PitchCraft cannot infer the licensing of an arbitrary locally renamed model.
