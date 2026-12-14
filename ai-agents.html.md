# For AI agents

`scribed` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `scribed`

Transcribe audio to text through one façade over many speech-to-text (ASR) engines — local (Whisper, faster-whisper, whisper.cpp, Vosk) and cloud (OpenAI, Groq, Deepgram, AssemblyAI, Google, ElevenLabs). Use when the user wants to transcribe speech/audio/a recording/a podcast/a meeting/a voice memo to text, get subtitles (SRT/VTT), diarize speakers, or choose between transcription engines. Triggers on “transcribe”, “speech to text”, “audio to text”, “get subtitles”, “who said what”, “diarize”.

```bash
gh skill install thorwhalen/scribed scribed --agent claude-code
```

Source: [`scribed/data/skills/scribed`](https://github.com/thorwhalen/scribed/tree/HEAD/scribed/data/skills/scribed) (bundled with the pip package).

### `scribed-add-backend`

Add a new speech-to-text engine to scribed by writing a backend façade (config.py + adapter.py) that normalizes the engine into scribed’s Transcript. Use when the user wants to wrap/support a transcription engine scribed doesn’t implement yet (e.g. Speechmatics, NVIDIA Parakeet, AWS Transcribe, Azure Speech, a custom/in-house ASR), asks “how do I add a backend to scribed”, or wants to scaffold/implement a new adapter.

```bash
gh skill install thorwhalen/scribed scribed-add-backend --agent claude-code
```

Source: [`scribed/data/skills/scribed-add-backend`](https://github.com/thorwhalen/scribed/tree/HEAD/scribed/data/skills/scribed-add-backend) (bundled with the pip package).

### `scribed-choose-backend`

Choose the right speech-to-text engine for a transcription job using scribed’s ledger — weigh local-vs-cloud, cost, speed, diarization, streaming, word timestamps, and language coverage. Use when the user asks “which transcription engine should I use”, “what’s the cheapest/fastest/most accurate STT”, “do I need a cloud API or can I run it locally”, “which one does speaker diarization”, or wants to compare ASR options.

```bash
gh skill install thorwhalen/scribed scribed-choose-backend --agent claude-code
```

Source: [`scribed/data/skills/scribed-choose-backend`](https://github.com/thorwhalen/scribed/tree/HEAD/scribed/data/skills/scribed-choose-backend) (bundled with the pip package).

### `scribed-install-backend`

Get a scribed speech-to-text backend actually running — resolve its pip extra, system dependencies (e.g. ffmpeg), GPU wheels, first-run model weights, and API credentials. Use when transcription fails with a missing-dependency or missing-credential error, when the user asks “how do I install/set up ”, “scribed says backend not available”, “ffmpeg not found”, or “where do I get a Deepgram/AssemblyAI/OpenAI key”.

```bash
gh skill install thorwhalen/scribed scribed-install-backend --agent claude-code
```

Source: [`scribed/data/skills/scribed-install-backend`](https://github.com/thorwhalen/scribed/tree/HEAD/scribed/data/skills/scribed-install-backend) (bundled with the pip package).

The bundled skills are also on disk after `pip install scribed`, under the package’s `data/skills/` directory; link them into an agent without network access with `skill link-skills <that directory>`.

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://thorwhalen.github.io/scribed/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`scribed.md`](https://thorwhalen.github.io/scribed/scribed.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://thorwhalen.github.io/scribed/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)
