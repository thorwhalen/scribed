> built 2026-12-23 12:05 UTC from cb2df38 (main) · scribed 0.0.32. Details: build_info.json

# index.html.md

# scribed

One façade over many speech-to-text (ASR) engines — plus a **ledger** to help you choose between them.

Transcription (“turn this audio into text”) is solved a dozen ways: local engines
(Whisper, faster-whisper, whisper.cpp, Vosk), fast cheap cloud APIs (Groq, OpenAI),
and feature-rich premium services (Deepgram, AssemblyAI, Google, ElevenLabs) —
each with its own install, API, pricing, latency, language coverage, and
diarization quirks. `scribed` gives you a uniform call, a browsable catalog of
every option, and the tools to wrap any of them.

```python
import scribed

text = scribed.transcribe_text("talk.mp3")  # just the text, default backend
t = scribed.transcribe("talk.mp3")  # full result: text + timed segments
print(t)  # -> the transcript
print(t.srt)  # -> SRT subtitles
for seg in t:
    print(
        seg.start, seg.speaker, seg.text
    )  # iterate timed (optionally diarized) segments
```

The same call, the same `Transcript` back, no matter which engine ran.

## Install

`import scribed` needs no engine SDK: its one dependency is [`ocracy`](https://github.com/addaix/ocracy), itself dependency-free, for the shared facade kit. Install only the backends you use, via extras:

```bash
pip install "scribed[faster-whisper]"   # local, free — recommended default
pip install "scribed[whispercpp]"       # local, free, light (great on Apple Silicon)
pip install "scribed[vosk]"             # local, free, streaming/offline
pip install "scribed[openai]"           # cloud API (whisper-1 / gpt-4o-transcribe)
pip install "scribed[groq]"             # cloud API — fastest & cheapest hosted Whisper
pip install "scribed[deepgram]"         # cloud API — real-time + diarization
pip install "scribed[cli]"              # the `scribed` command
```

## Backends that ship today

| Backend        | `backend=` id    | Local / Remote   | Cost      | Diarize   | Stream   | Notable                                                                   |
|----------------|------------------|------------------|-----------|-----------|----------|---------------------------------------------------------------------------|
| faster-whisper | `faster-whisper` | local            | free      | –         | –        | **Recommended local default** — Whisper via CTranslate2, no system ffmpeg |
| OpenAI Whisper | `whisper`        | local            | free      | –         | –        | The reference PyTorch Whisper (needs system ffmpeg)                       |
| whisper.cpp    | `whispercpp`     | local            | free      | –         | ~        | Pure C/C++ — light, excellent on Apple Silicon / edge                     |
| Vosk           | `vosk`           | local            | free      | ~         | ✓        | Fully offline, streaming, tiny models (Raspberry Pi / mobile)             |
| OpenAI         | `openai`         | remote           | paid      | –         | ✓        | Simple & ubiquitous; whisper-1 / gpt-4o-transcribe                        |
| Groq           | `groq`           | remote           | free tier | –         | –        | Fastest & cheapest hosted Whisper (OpenAI-compatible)                     |
| Deepgram       | `deepgram`       | remote           | free tier | ✓         | ✓        | Nova-3: real-time + diarization, cheap, feature-rich                      |
| AssemblyAI     | `assemblyai`     | remote           | free tier | ✓         | ✓        | Audio intelligence (diarization, sentiment, topics, summary)              |
| Google STT     | `google-speech`  | remote           | free tier | ✓         | ✓        | Widest language coverage (125+); Chirp models                             |
| ElevenLabs     | `elevenlabs`     | remote           | free tier | ✓         | ~        | Scribe — top accuracy, diarization, audio-event tags                      |

…plus more engines catalogued in the ledger (NVIDIA Parakeet/Canary, WhisperX,
wav2vec2, Moonshine, sherpa-onnx, AWS Transcribe, Azure Speech, Speechmatics,
Gladia, Rev, Fireworks, Cloudflare …) that you can turn into a working façade
with one command (see *Add a backend* below).

### Getting a backend running

Some backends need more than `pip install` (Whisper’s *system* ffmpeg, GPU wheels,
first-run model weights, or an API key). scribed turns that into structured,
OS-aware guidance — handy for humans and AI agents alike:

```python
scribed.doctor()  # what's usable now vs what each missing one needs
scribed.check("faster-whisper")  # -> True/False (usable right now?)
print(
    scribed.requirements("whisper").instructions()
)  # exact plan: system deps + pip + weights
scribed.install("faster-whisper", yes=True)  # plan, or actually run the pip install
```

## The ledger — choose with eyes open

The catalog describes *every* engine we researched, not only the ones with a
working façade. It lives in data (`scribed/data/backends.json`), not code, so you
can read, filter, diff, and extend it:

```python
scribed.catalog  # the whole ledger
scribed.find(is_local=True, open_source=True)  # only local OSS engines
scribed.find(diarization="yes", is_remote=True)  # speaker-labelling cloud APIs
scribed.find(implemented=True)  # only what scribed can run today
scribed.catalog.supports_language("French")  # engines that list French
scribed.catalog.to_dataframe()  # browse as a pandas table
```

`implemented` is computed live from the registry, so the ledger can never lie
about what scribed can actually run.

## The result model

Every backend returns the same `Transcript` — progressive disclosure from “just
the text” to full structure:

```python
t = scribed.transcribe("interview.wav", backend="deepgram", diarize=True)

str(t)  # the full transcript text
t.text  # same string
t.language  # detected language
t.duration  # audio duration (seconds)
for seg in t:  # Segment: .text .start .end .speaker .confidence .words
    ...
t.words  # flattened word-level units (when the engine reports them)
t.speakers  # ['speaker_0', 'speaker_1', ...] when diarized
t.srt  # SRT subtitles
t.vtt  # WebVTT subtitles
t.as_textgrid()  # Praat TextGrid (tiers in/out: scribed.textgrid)
t.raw  # the untouched backend response
```

## Transcribe from an address, and find who can do what

Some hosted services fetch the audio themselves, so nothing is downloaded or uploaded
by you (handy on a small server, or for a recording over the upload limit):

```python
t = scribed.transcribe(
    "https://example.org/episode.mp3", backend="groq", word_timestamps=True
)
scribed.list_backends(
    "remote_fetch"
)  # backends that take an address: ['elevenlabs', 'groq']
scribed.list_backends("word_timestamps")  # backends that return word times
```

Any other backend downloads the address first. The address is handed to the third party,
so for one it cannot reach (a private network) pass `remote_fetch=False` to download it here.

## Who said what: local diarization

```python
import scribed

t = scribed.who_said_what(
    "meeting.m4a", language="fr"
)  # diarize + transcribe, all local
for seg in t:
    print(seg.start, seg.speaker, seg.text)  # Speaker A, Speaker B, ...
print(scribed.diarize.turns_markdown(t))  # one line per turn
t = scribed.who_said_what(
    "meeting.m4a",
    transcript="meeting.json",  # reuse a transcript
    labels={"Speaker B": "Ada"},
)  # names for this transcript only
```

`scribed.diarize.diarize(audio)` returns the turns alone. `scribed.diarize.turn_for(start, end, turns)` gives the turn a time span belongs to, for segments of your own. The default diarizer is pyannote’s `speaker-diarization-3.1`, run on your machine in an isolated environment scribed builds once under `~/.local/share/scribed/envs/` (needs `uv`, and `$HF_TOKEN` from an account that accepted the terms of the gated models, the first time), so torch never enters your own environment; `pyannote_diarizer(model="pyannote/speaker-diarization-community-1")` runs pyannote 4 in an environment of its own. Three seams: `diarizer=` (any `(wav_path, **hints) -> turns`), `identify=` (names the clusters it can, the rest are lettered; voxy’s `voiceprints.identifier()` matches enrolled voice prints), and `labels=`. CLI: `scribed diarize meeting.m4a`, `scribed who-said-what meeting.m4a --transcript meeting.json --out meeting.speakers.json` (writes the JSON and a Markdown beside it; `--identify voxy.voiceprints:identifier` names enrolled voices).

Models it downloads from huggingface.co: pyannote/speaker-diarization-3.1 and pyannote/segmentation-3.0 (MIT, gated: accept their terms) and pyannote/wespeaker-voxceleb-resnet34-LM (CC-BY-4.0: credit it if you redistribute it).

## Three tiers of access

```python
scribed.transcribe(audio)  # 1. facade, default backend
scribed.services.deepgram.transcribe(
    audio, diarize=True
)  # 2. pick a backend explicitly
scribed.services.deepgram.adapter  # 3. the raw engine adapter
```

## CLI

```bash
pip install "scribed[cli]"
scribed transcribe talk.mp3 --backend faster-whisper --output srt
scribed backends --capability diarize
scribed find --local --free --diarization
scribed status                 # readiness table: all ⊇ implemented ⊇ set-up ⊇ tested
scribed doctor                 # what's usable now, how to install the rest
scribed requirements whisper   # exact install plan
```

## Add a backend

The catalog is large; scribed ships a façade for a curated subset and gives you
the machinery (and a SKILL) to wrap any other in minutes:

```python
from scribed.make_backend import scaffold_backend, validate_adapter

scaffold_backend(
    "speechmatics"
)  # generate scribed/backends/speechmatics/ from the ledger entry
# ...fill in param_map (config.py) and implement adapter.py's _transcribe...
validate_adapter("speechmatics")  # smoke-test it end to end
```

A backend is just a subpackage with a `config.py` (`BACKEND_CONFIG`) and an
`adapter.py` (`Adapter(BaseTranscriberAdapter)` implementing `_transcribe`). The
registry discovers it automatically; engine SDKs are imported lazily so
`import scribed` needs no engine SDK.

## Design notes

- **No engine SDK on import.** The base package’s only dependency is `ocracy`
  (dependency-free itself), whose `ocracy.kit` is the fleet’s shared facade kit;
  every engine SDK is an optional extra, imported lazily inside its adapter.
- **Data-driven ledger.** Engine metadata is curated research in JSON, separate
  from code, read by the shared loader `ocracy.kit.ledger`.
- **Normalized everything.** One input type (path / URL / bytes / file / numpy
  waveform), one result type (`Transcript`), one vocabulary of options translated
  per-engine via each backend’s `param_map`.

`scribed` is the speech-to-text sibling of [`ocracy`](https://github.com/addaix/ocracy)
(the same pattern for OCR).

## License

MIT


# api.html.md

# API reference

| [`scribed`](_autosummary/scribed.html.md#module-scribed)   | scribed — one facade over many speech-to-text engines, plus a ledger to choose.   |
|---------------------------------------------------------------------------|-----------------------------------------------------------------------------------|


# _autosummary/scribed.html.md

# scribed

scribed — one facade over many speech-to-text engines, plus a ledger to choose.

Transcription (“turn this audio into text”) is solved a dozen different ways:
local engines (Whisper, faster-whisper, whisper.cpp, Vosk), fast cheap cloud APIs
(Groq, OpenAI), and feature-rich premium services (Deepgram, AssemblyAI, Google,
ElevenLabs) — each with its own install, API, pricing, latency, language coverage,
diarization support, and quirks. scribed gives you:

1. **A uniform facade.** Call [`transcribe()`](_autosummary/scribed.html.md#scribed.transcribe) and get the same
   [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript) back no matter which backend ran:
   ```default
   import scribed
   t = scribed.transcribe("talk.mp3")          # default (first installed local) backend
   print(t)                                     # -> the transcript text
   t = scribed.transcribe("talk.mp3", backend="deepgram", diarize=True)
   print(t.srt)                                 # -> SRT subtitles
   for seg in t:
       print(seg.start, seg.speaker, seg.text)
   ```

   Convenience: [`transcribe_text()`](_autosummary/scribed.html.md#scribed.transcribe_text) returns just the string.
2. **A ledger / gallery** of *every* engine we researched — not only the ones
   with a working facade — so you can choose with eyes open:
   ```default
   scribed.catalog                                  # the whole ledger
   scribed.find(is_local=True, open_source=True)    # filter it
   scribed.find(diarization="yes", is_remote=True)
   scribed.catalog.to_dataframe()                   # browse as a table
   ```

   The ledger lives in data (`scribed/data/backends.json`), not code.
3. **Tools to build new facades.** The catalog is large; scribed ships a facade
   for a curated subset and gives you the machinery (and a SKILL) to add any
   other one in minutes:
   ```default
   from scribed.make_backend import scaffold_backend, validate_adapter
   scaffold_backend("speechmatics")   # generate a backend package from the ledger
   validate_adapter("faster-whisper") # smoke-test an adapter end to end
   ```

Three tiers of access, from simplest to most powerful:

```default
scribed.transcribe(audio)                              # facade, default backend
scribed.services.deepgram.transcribe(audio, diarize=True)  # pick a backend
scribed.services.deepgram.adapter                      # raw engine adapter
```

### Module Attributes

| [`services`](_autosummary/scribed.html.md#scribed.services)   | Singleton service collection for per-backend access (`services.deepgram`).   |
|-------------------------------------------------------------|------------------------------------------------------------------------------|

### Functions

| [`who_said_what`](_autosummary/scribed.html.md#scribed.who_said_what)(audio, \*[, transcript, turns, ...])   | A speaker-labelled transcript of `audio`, made on this machine.                                                 |
|-------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------|
| [`read_transcript`](_autosummary/scribed.html.md#scribed.read_transcript)(source, \*[, fmt])                   | Read `source` (a path to a transcript file, or the transcript text itself).                                     |
| [`transcribe`](_autosummary/scribed.html.md#scribed.transcribe)(audio, \*[, backend])                     | Transcribe audio with any backend, returning a normalized result.                                               |
| [`transcribe_text`](_autosummary/scribed.html.md#scribed.transcribe_text)(audio, \*[, backend])                | Like [`transcribe()`](_autosummary/scribed.html.md#scribed.transcribe) but returns just the transcript text string. |
| [`find`](_autosummary/scribed.html.md#scribed.find)(\*\*criteria)                                   | Filter the ledger; shorthand for `scribed.catalog.Catalog.filter()`.                                            |
| [`list_backends`](_autosummary/scribed.html.md#scribed.list_backends)([capability, model])                   | Sorted ids of implemented backends, optionally filtered by capability.                                          |
| [`register_backend`](_autosummary/scribed.html.md#scribed.register_backend)(backend_id, config[, adapter])      | Register a backend at runtime (for third-party plugins).                                                        |
| [`get_default_backend`](_autosummary/scribed.html.md#scribed.get_default_backend)([capability, ...])               | Pick a sensible default backend id for a capability.                                                            |
| [`get_config`](_autosummary/scribed.html.md#scribed.get_config)(backend_id)                               | A backend's `BACKEND_CONFIG` without loading its adapter.                                                       |
| [`make_segment`](_autosummary/scribed.html.md#scribed.make_segment)(text, \*[, start, end, ...])            | Build a normalized [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment).               |
| [`make_word`](_autosummary/scribed.html.md#scribed.make_word)(text, \*[, start, end, confidence, ...])   | Build a normalized [`Word`](_autosummary/scribed.base.html.md#scribed.base.Word).                     |
| [`scaffold_backend`](_autosummary/scribed.html.md#scribed.scaffold_backend)(backend_id, \*[, dest, ...])        | Create a new `scribed/backends/<id>/` package from the template.                                                |
| [`validate_adapter`](_autosummary/scribed.html.md#scribed.validate_adapter)(backend_id, \*[, audio, ...])       | Smoke-test a backend adapter end to end, returning a report dict.                                               |
| [`requirements`](_autosummary/scribed.html.md#scribed.requirements)(backend_id, \*[, gpu])                  | Return structured install [`Requirements`](_autosummary/scribed.html.md#scribed.Requirements) for `backend_id`.       |
| [`check`](_autosummary/scribed.html.md#scribed.check)(backend_id)                                    | Is `backend_id` importable / usable right now? (no install, no network).                                        |
| [`doctor`](_autosummary/scribed.html.md#scribed.doctor)()                                             | Report which implemented backends are usable now and what the rest need.                                        |
| [`install`](_autosummary/scribed.html.md#scribed.install)(backend_id, \*[, yes, gpu, verify, ...])     | Plan (and optionally run) the pip install for a backend.                                                        |
| [`available_backends`](_autosummary/scribed.html.md#scribed.available_backends)()                                 | Implemented backends whose dependency is importable right now.                                                  |
| [`backend_ids`](_autosummary/scribed.html.md#scribed.backend_ids)([level, info, test_audio])               | Sorted backend ids at a readiness `level` (one of `LEVELS`).                                                    |
| [`backend_info`](_autosummary/scribed.html.md#scribed.backend_info)([ids, run_tests, test_audio])           | Per-backend status: every ledger field plus `implemented`/`set_up`/`tested`.                                    |
| [`status_table`](_autosummary/scribed.html.md#scribed.status_table)([ids, info, columns, ...])              | Render an aligned Markdown table of backend status (also plain-text readable).                                  |
| [`names_with_sites`](_autosummary/scribed.html.md#scribed.names_with_sites)(ids, \*[, info])                    | `"Name (website), Name2 (website2), ..."` for `ids` (name, not id).                                             |
| [`is_set_up`](_autosummary/scribed.html.md#scribed.is_set_up)(backend_id)                                | Ready to run here & now.                                                                                        |
| [`is_tested`](_autosummary/scribed.html.md#scribed.is_tested)(backend_id, \*[, audio])                   | Actually run transcription on `audio` (a generated tone if None); True iff it worked.                           |

### Classes

| [`Transcript`](_autosummary/scribed.html.md#scribed.Transcript)(text[, segments, backend, ...])        | The normalized result of transcribing audio with any backend.                                                    |
|----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------|
| [`Segment`](_autosummary/scribed.html.md#scribed.Segment)(text[, span, confidence, speaker, ...])   | One recognized span of speech (an utterance / chunk).                                                            |
| [`Word`](_autosummary/scribed.html.md#scribed.Word)(text[, span, confidence, speaker])           | A single recognized word, with its own [`TimeSpan`](_autosummary/scribed.html.md#scribed.TimeSpan) when available. |
| [`TimeSpan`](_autosummary/scribed.html.md#scribed.TimeSpan)(start_ms, end_ms)                        | A half-open `[start_ms, end_ms)` interval in **integer milliseconds**.                                           |
| [`Channel`](_autosummary/scribed.html.md#scribed.Channel)(\*values)                                 | Which capture channel a segment came from (optional, `None` for generic STT).                                    |
| [`BackendInfo`](_autosummary/scribed.html.md#scribed.BackendInfo)(record, \*[, implemented])            | One backend's ledger entry: a read-only record, by key or by attribute.                                          |
| [`Catalog`](_autosummary/scribed.html.md#scribed.Catalog)([path, \_records])                        | scribed's ledger: `ocracy.kit.ledger.Catalog` bound to scribed's data.                                           |
| [`ServiceCollection`](_autosummary/scribed.html.md#scribed.ServiceCollection)()                               | Lazy mapping of backend ids -> `ServiceHandle`.                                                                  |
| [`BaseTranscriberAdapter`](_autosummary/scribed.html.md#scribed.BaseTranscriberAdapter)(config)                    | Optional base class for backend adapters.                                                                        |
| [`Requirements`](_autosummary/scribed.html.md#scribed.Requirements)(backend_id, implemented, ...[, ...]) | What a backend needs to run — structured for an agent to act on.                                                 |

### *class* scribed.BackendInfo(record, `*`, implemented=False)

Bases: [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)

One backend’s ledger entry: a read-only record, by key or by attribute.

New fields added to the JSON are available at once (`info.price_note`,
`info["price_note"]`) with no code change; a few common fields get typed
properties.

#### *property* id *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The backend id (`""` if absent).

#### *property* implemented *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether a working facade exists for this backend.

#### *property* is_local *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether the engine runs locally.

#### *property* is_remote *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether the engine is a remote service.

#### *property* name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The display name, falling back to the id.

#### to_dict()

A plain-dict copy of the record.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### *class* scribed.BaseTranscriberAdapter(config)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Optional base class for backend adapters.

Stores the config, builds a kwarg translator from `config['param_map']`,
and implements `transcribe` as: translate normalized kwargs -> native
kwargs -> `_transcribe()`. Subclasses implement `_transcribe()` and
return a [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript).

Adapters are not *required* to subclass this — the registry only needs an
`Adapter` class with a `transcribe(audio, **kwargs)` method — but doing
so removes the boilerplate.

#### accepts_api_key *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

`True` in a backend that resolves its key through [`credential()`](_autosummary/scribed.html.md#scribed.BaseTranscriberAdapter.credential), so
it can be handed one (see `ServiceHandle.with_api_key`).

#### can_fetch_url(url)

Can the service fetch `url` itself? (capability `remote_fetch`, and a
public address: one only this machine can reach is downloaded here instead).

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### credential()

This backend’s API key: `config['api_key']`, else the environment.

`config['api_key']` (set via [`with_config()`](_autosummary/scribed.html.md#scribed.BaseTranscriberAdapter.with_config) /
`services.<id>.with_api_key(key)`, or by a host registering the backend
with a key) wins, so a host that keeps keys out of its environment can
still use the backend. See
[`scribed.credentials.resolve_credential()`](_autosummary/scribed.credentials.html.md#scribed.credentials.resolve_credential) for the rest of the chain.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### natively_streams *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

Override to `True` in a backend that talks a live protocol (WebSocket /
streaming recognizer) and implements `_stream_native()`. When `False`
(the default), live transcription is synthesized from batch `transcribe`.

#### transcribe(audio, `*`, remote_fetch=True, \*\*kwargs)

Transcribe `audio`; kwargs are translated to the engine’s own.

A numpy waveform is taken to be at 16 kHz; pass `sample_rate=` when it is
not. The engine is then given a WAV that carries the rate. One whose
`param_map` declares `sample_rate`, or that has none, gets the array and
the rate as they are.

An `http(s)` address given to a backend that can fetch it itself (capability
`remote_fetch`) is handed to the service as is: nothing is downloaded here.
Pass `remote_fetch=False` to download it first (an address the service
cannot reach, such as a private one); backends without the capability
always download first.

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

#### *async* transcribe_live(source, `*`, vad=None, \*\*kwargs)

Stream [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)s from a live `AudioSource`.

Native-streaming backends set [`natively_streams`](_autosummary/scribed.html.md#scribed.BaseTranscriberAdapter.natively_streams) and override
`_stream_native()`; everyone else streams for free here via the
VAD-segmented batch fallback. `kwargs` flow to the per-utterance
`transcribe` (e.g. `language=`).

#### with_config(\*\*overrides)

A new adapter (own client, own state) whose config has `overrides`.

The shared registry adapter and its config are never touched, so a secret
in `overrides` stays with whoever holds the returned adapter.

* **Return type:**
  [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

### *class* scribed.Catalog(path=None, `*`, \_records=None)

Bases: `Catalog`

scribed’s ledger: `ocracy.kit.ledger.Catalog` bound to scribed’s data.

Loaded lazily from `DEFAULT_LEDGER_PATH` (override via the `path`
argument or the `SCRIBED_LEDGER` environment variable). `filter()`
returns a *new* `Catalog` over the matching subset, so filters compose:

```default
catalog.filter(is_remote=True).filter(pricing_model="free_tier_then_paid")
```

### *class* scribed.Channel(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Which capture channel a segment came from (optional, `None` for generic STT).

Generic single-source transcription leaves [`Segment.channel`](_autosummary/scribed.html.md#scribed.Segment.channel) as `None`.
Multi-source consumers (e.g. a meeting recorder capturing the microphone and
the system output separately) stamp the channel so “who spoke” survives all the
way down: `MIC` is the local user, `SYSTEM` is everyone else,
`MIXED` is a single/unknown source.

### *class* scribed.Requirements(backend_id, implemented, available, is_local, is_remote, pip_command, extra=None, system=list(), system_note=None, gpu=None, weights=None, heavy=False, alternative=None, credentials=list(), notes=list())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What a backend needs to run — structured for an agent to act on.

#### instructions()

An agent-/human-readable, copy-pasteable install plan.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### *class* scribed.Segment(text, span=None, confidence=None, speaker=None, language=None, channel=None, is_final=True, words=(), meta=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One recognized span of speech (an utterance / chunk).

The main structured unit. A diarized speaker turn is just a segment whose
`speaker` is set. Frozen — enrich by copying (`with_speaker` /
`with_channel` / [`dataclasses.replace()`](https://docs.python.org/3/library/dataclasses.html#dataclasses.replace)), never mutate.

#### text

The recognized text for this span.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### span

The segment’s time span (ms), if the backend reports timestamps.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan)]

#### confidence

Recognition confidence in `[0, 1]` (normalized), if any.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]

#### speaker

Speaker label (e.g. `"A"`, `"speaker_0"`) when diarized.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### language

Detected/declared language code for this span, if any.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### channel

Capture provenance (mic/system/…) for multi-source consumers;
`None` for generic single-source transcription.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Channel`](_autosummary/scribed.base.html.md#scribed.base.Channel)]

#### is_final

`True` for a finalized segment (always so for batch); a live
streaming engine sets `False` on interim (partial) hypotheses.

* **Type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### words

Word-level units when the backend reports word timestamps.

* **Type:**
  [`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`Word`](_autosummary/scribed.base.html.md#scribed.base.Word), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]

#### meta

Backend-specific extras (avg_logprob, no_speech_prob, engine, …).

* **Type:**
  [`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

#### *property* end *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[float](https://docs.python.org/3/builtins/functions.html#float)]*

End time in **float seconds** (convenience), or `None` if untimed.

#### offset(by_ms)

Return a copy with `span` shifted later by `by_ms` (absolute time).

* **Return type:**
  [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)

#### *property* start *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[float](https://docs.python.org/3/builtins/functions.html#float)]*

Start time in **float seconds** (convenience), or `None` if untimed.

#### with_channel(channel)

Return a copy carrying a capture-channel label (frozen -> copy).

* **Return type:**
  [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)

#### with_speaker(speaker)

Return a copy carrying a speaker label (frozen -> copy, don’t mutate).

* **Return type:**
  [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)

### *class* scribed.ServiceCollection

Bases: [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)

Lazy mapping of backend ids -> `ServiceHandle`.

Supports dict-style (`services['deepgram']`) and attribute-style
(`services.deepgram`) access.

### *class* scribed.TimeSpan(start_ms, end_ms)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A half-open `[start_ms, end_ms)` interval in **integer milliseconds**.

Integer time — never bare float seconds — so it is accumulation-safe (offsetting
a live stream’s spans never accrues float drift), hashable, and round-trippable.
The temporal analog of a bounding box.

```pycon
>>> TimeSpan(0, 1500).duration_ms
1500
>>> TimeSpan.from_seconds(1.0, 3.5).as_seconds
(1.0, 3.5)
```

#### *property* as_seconds *: [Tuple](https://docs.python.org/3/library/typing.html#typing.Tuple)[[float](https://docs.python.org/3/builtins/functions.html#float), [float](https://docs.python.org/3/builtins/functions.html#float)]*

`(start, end)` in float seconds (the format/subtitle boundary).

#### *property* duration_ms *: [int](https://docs.python.org/3/builtins/functions.html#int)*

Length of the interval in milliseconds (clamped at 0).

#### *classmethod* from_seconds(start, end)

Build a span from float seconds (e.g. from an STT engine’s output).

* **Return type:**
  [`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan)

#### offset(by_ms)

Return a copy shifted later by `by_ms` (e.g. to absolute stream time).

* **Return type:**
  [`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan)

### *class* scribed.Transcript(text, segments=(), backend='', language=None, duration=None, sample_rate=None, raw=None, meta=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

The normalized result of transcribing audio with any backend.

`text` is the headline payload: the full transcript in time order.
`segments` carries the structured spans (with times/speakers/confidences)
when the backend provides them. `raw` is the untouched backend output.
`meta` holds cross-cutting extras (model, timing, …).

Frozen: build via [`from_text()`](_autosummary/scribed.html.md#scribed.Transcript.from_text) / [`from_segments()`](_autosummary/scribed.html.md#scribed.Transcript.from_segments) or the constructor;
derive variants with [`with_meta()`](_autosummary/scribed.html.md#scribed.Transcript.with_meta) / [`filter_confidence()`](_autosummary/scribed.html.md#scribed.Transcript.filter_confidence).

Progressive disclosure:

```default
t = scribed.transcribe("talk.mp3")
print(t)                 # -> the transcript text
t.text                   # -> the same string
for seg in t:            # -> iterate Segments
    print(seg.start, seg.speaker, seg.text)   # seg.start in seconds
t.words                  # -> flattened word-level units
t.speakers               # -> sorted speaker labels (if diarized)
t.srt                    # -> SRT subtitles
t.vtt                    # -> WebVTT subtitles
t.raw                    # -> engine-specific structure
```

#### as_srt()

Render timed segments as SubRip (.srt). Segments without times or text are skipped.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### as_textgrid(`*`, words=True)

Render as a Praat TextGrid (long form): an `utterances` tier of the lines
(`speaker: text`) and, with `words=True`, a `words` tier when every
timed segment carries timed words. When lines overlap (speakers talking over
each other) and every line has a speaker, the lines and words go one tier per
speaker, `"<speaker> - utterances"` and `"<speaker> - words"` (MFA’s
convention) instead of the flat `utterances` tier; overlapping lines with an
unspeakered line get no word tier. [`parse()`](_autosummary/scribed.html.md#scribed.Transcript.parse) reads it back.

Overlapping lines are trimmed so each ends where the next begins (a segment
trimmed to nothing is dropped). A line’s text is `speaker: text`, unless
that would not read back (an unspeakered line whose text itself begins
`Word:`, or a speaker name with a space): then the `utterances` tier holds
the bare text and a `speakers` tier, over the same intervals, the speakers.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### as_vtt(`*`, words=False)

Render timed segments as WebVTT (.vtt). Segments without times or text are skipped.

With `words=True`, a segment whose words are all timed carries an inline
timestamp before every word after the first (`Step <00:00:01.500>left`),
the form YouTube’s automatic captions take. Segments without timed words
keep their plain text. Cue text and speaker names are escaped (`&`,
`<`, `>`) so they cannot be mistaken for cue markup.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### at_speaker(speaker)

Segments attributed to a given speaker.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)]

#### *property* duration_ms *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[int](https://docs.python.org/3/builtins/functions.html#int)]*

Total duration in milliseconds (convenience), or `None` if unknown.

#### filter_confidence(min_confidence)

Return a copy keeping only segments at or above `min_confidence`.

Segments without a confidence are dropped. `text` is rebuilt from the
surviving segments.

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

#### *classmethod* from_segments(segments, `*`, backend='', raw=None, text=None, joiner=' ', language=None, duration=None, sample_rate=None, \*\*meta)

Build a result from structured segments.

If `text` is not given it is synthesized by joining the segments’ text
in their given order with `joiner` (callers should pass segments
already in time order, or pre-join and pass `text` explicitly).

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

#### *classmethod* from_text(text, `*`, backend='', raw=None, \*\*meta)

Build a minimal result from just a text string (no timing/segments).

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

#### *property* mean_confidence *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[float](https://docs.python.org/3/builtins/functions.html#float)]*

Mean confidence over segments that report one, or `None`.

#### *classmethod* parse(source, `*`, fmt=None)

Read an existing transcript (SRT, WebVTT, TextGrid, word JSON, plain).

`source` is a file path or the transcript text itself; `fmt` overrides
format detection. See [`scribed.readers.read_transcript()`](_autosummary/scribed.readers.html.md#scribed.readers.read_transcript).

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

#### *property* speakers *: [List](https://docs.python.org/3/library/typing.html#typing.List)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

Sorted distinct speaker labels across segments (empty if undiarized).

#### *property* srt *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

SRT subtitles built from timed segments (empty string if untimed).

#### *property* vtt *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

WebVTT subtitles built from timed segments (empty string if untimed).

#### with_meta(\*\*kw)

Return a copy with extra metadata merged in (frozen -> copy).

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

#### *property* words *: [List](https://docs.python.org/3/library/typing.html#typing.List)[[Word](_autosummary/scribed.base.html.md#scribed.base.Word)]*

All word-level units, flattened across segments (may be empty).

### *class* scribed.Word(text, span=None, confidence=None, speaker=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A single recognized word, with its own [`TimeSpan`](_autosummary/scribed.html.md#scribed.TimeSpan) when available.

#### text

The recognized word.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### span

The word’s time span (ms), if the backend reports word timestamps.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan)]

#### confidence

Recognition confidence in `[0, 1]` (normalized by scribed
from whatever scale the backend used), if available.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]

#### speaker

Speaker label for this word, if diarized at word level.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### *property* end *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[float](https://docs.python.org/3/builtins/functions.html#float)]*

End time in **float seconds** (convenience), or `None` if untimed.

#### *property* start *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[float](https://docs.python.org/3/builtins/functions.html#float)]*

Start time in **float seconds** (convenience), or `None` if untimed.

### scribed.available_backends()

Implemented backends whose dependency is importable right now.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scribed.backend_ids(level='all', `*`, info=None, test_audio=None)

Sorted backend ids at a readiness `level` (one of `LEVELS`).

Pass a precomputed `info` (from [`backend_info()`](_autosummary/scribed.html.md#scribed.backend_info)) to avoid recomputation
— important for `"tested"`, which otherwise re-runs transcription.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scribed.backend_info(ids=None, `*`, run_tests=False, test_audio=None)

Per-backend status: every ledger field plus `implemented`/`set_up`/`tested`.

* **Parameters:**
  * **ids** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Iterable`](https://docs.python.org/3/library/typing.html#typing.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]) – Which backends (default: every ledger id).
  * **run_tests** – Which set-up backends to actually transcription-test. `True` =
    all set-up (real API calls for remotes!); `False` = none (`tested`
    is `None`); or an iterable of ids to limit testing to those.
  * **test_audio** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – Audio to test with (default: a generated tone, shared across all).
* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]
* **Returns:**
  `{id: {..., "name", "website", "implemented", "set_up", "tested"}}` where
  `tested` is `True`/`False`/`None` (None = not attempted).

### scribed.check(backend_id)

Is `backend_id` importable / usable right now? (no install, no network).

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scribed.doctor()

Report which implemented backends are usable now and what the rest need.

Returns `{"available": [...], "missing": {id: one-line install hint}}`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### scribed.find(\*\*criteria)

Filter the ledger; shorthand for `scribed.catalog.Catalog.filter()`.

Example:

```default
scribed.find(is_local=True, open_source=True, diarization="yes")
scribed.find(implemented=True)        # only backends scribed can run now
```

* **Return type:**
  [`Catalog`](_autosummary/scribed.html.md#scribed.Catalog)

### scribed.get_config(backend_id)

A backend’s `BACKEND_CONFIG` without loading its adapter.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### scribed.get_default_backend(capability='transcribe', `*`, require_available=True, allow_remote=False)

Pick a sensible default backend id for a capability.

Strategy (ASR-tuned): prefer a backend explicitly flagged `default_for` the
capability *and* whose dependency is importable; then any importable backend
for the capability; then — if `require_available` is False or nothing is
installed — the first registered candidate (using it will raise a helpful
install error).

Only **local** backends (`is_local`) are ever chosen implicitly, so a default
call never uploads audio to a third party. Pass `allow_remote=True` to let
remote services be chosen too, after every local candidate.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scribed.install(backend_id, `*`, yes=False, gpu=False, verify=True, upgrade=False)

Plan (and optionally run) the pip install for a backend.

With `yes=False` (default) this is a **dry run**: it returns the plan
without changing anything — call `result['requirements'].instructions()` to
show it. With `yes=True` it runs `pip install` for the backend’s extra in
the current interpreter, then (if `verify`) checks importability.

System dependencies and GPU wheels are *surfaced*, never run automatically
(they need sudo/brew or an environment-specific CUDA choice) — run those
yourself from `result['requirements'].system` / `.gpu`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### scribed.is_set_up(backend_id)

Ready to run here & now.

Requires the engine/client to be importable (local *and* remote), and — for a
remote backend — its (primary) credential env var to resolve. So a remote
whose key is set but whose client library isn’t installed is *not* set up
(it couldn’t actually run). Returns False for ledger-only backends.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scribed.is_tested(backend_id, `*`, audio=None)

Actually run transcription on `audio` (a generated tone if None); True iff it worked.

For remote backends this performs a real API call. Returns False if the
backend isn’t set up or the run fails.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scribed.list_backends(capability=None, `*`, model=None)

Sorted ids of implemented backends, optionally filtered by capability.

A backend matches `capability` if it appears in the backend’s
`capabilities` list (the primary `"transcribe"` is implied for all).
With `model`, per-model overrides (`capabilities_by_model`) apply, so
`list_backends("word_timestamps", model="gpt-4o-transcribe")` omits
`openai`.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scribed.make_segment(text, `*`, start=None, end=None, confidence=None, conf_scale=1.0, speaker=None, language=None, words=None, \*\*meta)

Build a normalized [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment).

`start`/`end` are **seconds** (converted to the millisecond
[`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan) internally). `confidence` is normalized to
`[0, 1]` via `conf_scale` (e.g. `conf_scale=100` for percent-scale
engines). Without either time, the segment spans its timed `words`.

* **Return type:**
  [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)

### scribed.make_word(text, `*`, start=None, end=None, confidence=None, conf_scale=1.0, speaker=None)

Build a normalized [`Word`](_autosummary/scribed.base.html.md#scribed.base.Word).

`start`/`end` are **seconds** (converted to the millisecond
[`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan) internally). `confidence` is normalized to
`[0, 1]` via `conf_scale`.

* **Return type:**
  [`Word`](_autosummary/scribed.base.html.md#scribed.base.Word)

### scribed.names_with_sites(ids, `*`, info=None)

`"Name (website), Name2 (website2), ..."` for `ids` (name, not id).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scribed.read_transcript(source, `*`, fmt=None)

Read `source` (a path to a transcript file, or the transcript text itself).

A path object, or one line that ends like a transcript file’s name
(`take1.srt`), must name a file that exists: `FileNotFoundError` otherwise.

`fmt` (one of `FORMATS`) overrides detection. The result’s `backend`
is `"file:<fmt>"`.

```pycon
>>> t = read_transcript("carl: Hello.\nned: Hi.")
>>> t.speakers, t.backend, t.segments[0].span
(['carl', 'ned'], 'file:plain', None)
```

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

### scribed.register_backend(backend_id, config, adapter=None)

Register a backend at runtime (for third-party plugins).

* **Parameters:**
  * **backend_id** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Unique identifier.
  * **config** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)) – `BACKEND_CONFIG`-shaped dict (needs at least `name`). Set
    `is_local: True` for a backend that never uploads audio: without it
    the backend is never chosen as an implicit default.
  * **adapter** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – Optional pre-instantiated adapter; else loaded lazily from
    `config['module_path']` when first used.
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### scribed.requirements(backend_id, `*`, gpu=False)

Return structured install [`Requirements`](_autosummary/scribed.html.md#scribed.Requirements) for `backend_id`.

Works for both implemented backends (uses the `scribed[extra]` install and
the recipe) and ledger-only backends (falls back to the ledger’s
`python_install` string). Pass `gpu=True` to surface GPU wheel guidance.

* **Return type:**
  [`Requirements`](_autosummary/scribed.html.md#scribed.Requirements)

### scribed.scaffold_backend(backend_id, `*`, dest=None, overwrite=False, ledger=None, extra_overrides=None)

Create a new `scribed/backends/<id>/` package from the template.

Pre-fills `config.py` from the backend’s ledger entry (if any) so you only
have to flesh out `param_map` and implement `adapter.py`’s
`_transcribe`.

* **Parameters:**
  * **backend_id** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The ledger id (e.g. `"deepgram"`, `"faster-whisper"`).
    The on-disk module name uses underscores; the config `id` keeps the
    id verbatim.
  * **dest** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Target directory (defaults to `scribed/backends/<id_underscored>`).
  * **overwrite** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Allow writing into an existing non-empty directory.
  * **ledger** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – A [`Catalog`](_autosummary/scribed.html.md#scribed.Catalog) to read the record from
    (defaults to the shipped catalog).
  * **extra_overrides** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]) – Extra config-key overrides applied on top of the record.
* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)
* **Returns:**
  The path to the created backend package.

### scribed.services *= <ServiceCollection backends=['assemblyai', 'deepgram', 'elevenlabs', 'faster-whisper', 'google-speech', 'groq', 'mlx-whisper', 'openai', 'parakeet-mlx', 'vosk', 'whisper', 'whispercpp', 'whisperx']>*

Singleton service collection for per-backend access (`services.deepgram`).

### scribed.status_table(ids=None, `*`, info=None, columns=None, run_tests=False, test_audio=None)

Render an aligned Markdown table of backend status (also plain-text readable).

Rows are ordered tested → set-up → implemented → listed, then by name, so the
“live” backends float to the top. Pass a precomputed `info` to avoid re-running
tests; otherwise `run_tests` controls which set-up backends get tested.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scribed.transcribe(audio, `*`, backend=None, \*\*kwargs)

Transcribe audio with any backend, returning a normalized result.

* **Parameters:**
  * **audio** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), Path, [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes), BinaryIO, NDArray]) – A path, `http(s)` URL, `bytes`, file-like object, or numpy
    waveform (at 16 kHz, unless you pass its `sample_rate=`).
  * **backend** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Backend id (see [`list_backends()`](_autosummary/scribed.html.md#scribed.list_backends)). Defaults to the first
    *installed* **local** backend (see [`get_default_backend()`](_autosummary/scribed.html.md#scribed.get_default_backend)); a
    remote service is never picked implicitly, name it here.
  * **\*\*kwargs** – Normalized, backend-translated options (e.g. `language`,
    `diarize`, `word_timestamps`). Unknown options for the chosen
    backend are warned about and dropped.
* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)
* **Returns:**
  A [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript) (`str(t)` is the text; `t.srt` /
  `t.vtt` give subtitles; iterate it for segments).

### scribed.transcribe_text(audio, `*`, backend=None, \*\*kwargs)

Like [`transcribe()`](_autosummary/scribed.html.md#scribed.transcribe) but returns just the transcript text string.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scribed.validate_adapter(backend_id, `*`, audio=None, expect_text=None)

Smoke-test a backend adapter end to end, returning a report dict.

Loads the adapter (reporting unavailability instead of raising), runs
`transcribe` on a generated tone (or supplied `audio`), and checks the
contract: a [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript) came back. Never raises on a
*recognition* mismatch — it returns what happened so callers can decide.

With a tone (no `audio`), `ok` means “ran and returned a Transcript”.
With `expect_text`, `ok` additionally requires the substring to appear.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### scribed.who_said_what(audio, `*`, transcript=None, turns=None, diarizer=None, identify=None, labels=None, num_speakers=None, min_speakers=None, max_speakers=None, sample_rate=None, assign_options=None, \*\*transcribe_options)

A speaker-labelled transcript of `audio`, made on this machine.

* **Parameters:**
  * **audio** – The recording (path, URL, bytes, waveform).
  * **transcript** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`PathLike`](https://docs.python.org/3/library/os.html#os.PathLike), [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – An existing transcript of it (a [`Transcript`](_autosummary/scribed.html.md#scribed.Transcript) or a file
    [`Transcript.parse()`](_autosummary/scribed.html.md#scribed.Transcript.parse) reads, ideally with word times); default: transcribe
    with `scribed.transcribe(audio, word_timestamps=True, **transcribe_options)`.
  * **turns** – Existing diarization turns, or a who-said-what JSON (skip [`diarize()`](_autosummary/scribed.diarize.html.md#module-scribed.diarize)).
  * **diarizer** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis), [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn)]]]) – See [`diarize()`](_autosummary/scribed.diarize.html.md#module-scribed.diarize).
  * **identify** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn)]], [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]]]) – `(wav_path, turns) -> {cluster: {"label", "confidence", ...}}` for
    the clusters it names (the rest get letters); voxy’s
    `voiceprints.identifier()` matches enrolled voice prints.
  * **labels** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]]]) – Names for this transcript only, by cluster or label
    (`{"Speaker B": "Ada"}`, or `{"S1": {"label": "Ada", "confidence": 0.6}}`).
  * **sample_rate** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – The sample rate of a numpy `audio`.
  * **assign_options** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]) – Keyword arguments of `assign_speakers()`.
* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

### Modules

| [`backends`](_autosummary/scribed.backends.html.md#module-scribed.backends)         | Implemented speech-to-text backends.                                                                               |
|-------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------|
| [`base`](_autosummary/scribed.base.html.md#module-scribed.base)                 | Core types and normalized result objects for scribed.                                                              |
| [`catalog`](_autosummary/scribed.catalog.html.md#scribed.catalog)                  | `ocracy.kit.ledger.Catalog` bound to scribed's data.                                                               |
| [`credentials`](_autosummary/scribed.credentials.html.md#module-scribed.credentials)   | Credential resolution for remote transcription backends.                                                           |
| [`diarize`](_autosummary/scribed.diarize.html.md#module-scribed.diarize)           | Who said what: diarize a recording locally, then put a speaker on every word.                                      |
| [`make_backend`](_autosummary/scribed.make_backend.html.md#module-scribed.make_backend) | Abstraction tools for *building* transcription facades.                                                            |
| [`readers`](_autosummary/scribed.readers.html.md#module-scribed.readers)           | Read a transcript back into a [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript). |
| [`registry`](_autosummary/scribed.registry.html.md#module-scribed.registry)         | Backend discovery, registration, and lazy loading.                                                                 |
| [`status`](_autosummary/scribed.status.html.md#module-scribed.status)             | Backend readiness status — four nested levels, info dicts, and a Markdown table.                                   |
| [`textgrid`](_autosummary/scribed.textgrid.html.md#module-scribed.textgrid)         | Praat TextGrid interval tiers, in and out: the one home for the format.                                            |
| [`tools`](_autosummary/scribed.tools.html.md#module-scribed.tools)               | Command-line tools for scribed (dispatched via `cw` in `__main__`).                                                |
| [`translation`](_autosummary/scribed.translation.html.md#module-scribed.translation)   | Parameter translation between scribed's normalized kwargs and native engines.                                      |
| [`util`](_autosummary/scribed.util.html.md#module-scribed.util)                 | Audio-input normalization and small shared helpers.                                                                |


# _autosummary/scribed.backends.html.md

# scribed.backends

Implemented speech-to-text backends.

Each real backend is a subpackage with a `config.py` (`BACKEND_CONFIG`) and an
`adapter.py` (`Adapter` with a `transcribe` method). The registry
([`scribed.registry`](_autosummary/scribed.registry.html.md#module-scribed.registry)) discovers them automatically. Subpackages whose name
starts with `_` (e.g. `scribed.backends._template`) are scaffolding
helpers, not real backends, and are skipped by discovery.

To add a backend, scaffold one from the template:

```default
from scribed.make_backend import scaffold_backend
scaffold_backend("speechmatics")   # creates scribed/backends/speechmatics/ from the template
```

### Modules

| [`assemblyai`](_autosummary/scribed.backends.assemblyai.html.md#module-scribed.backends.assemblyai)         | AssemblyAI backend for scribed.                                                    |
|--------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------|
| [`deepgram`](_autosummary/scribed.backends.deepgram.html.md#module-scribed.backends.deepgram)             | Deepgram (Nova-3) backend for scribed.                                             |
| [`elevenlabs`](_autosummary/scribed.backends.elevenlabs.html.md#module-scribed.backends.elevenlabs)         | ElevenLabs Scribe backend for scribed.                                             |
| [`faster_whisper`](_autosummary/scribed.backends.faster_whisper.html.md#module-scribed.backends.faster_whisper) | faster-whisper (CTranslate2) backend for scribed.                                  |
| [`google_speech`](_autosummary/scribed.backends.google_speech.html.md#module-scribed.backends.google_speech)   | Google Cloud Speech-to-Text backend for scribed.                                   |
| [`groq`](_autosummary/scribed.backends.groq.html.md#module-scribed.backends.groq)                     | Groq (hosted Whisper) backend for scribed.                                         |
| [`mlx_whisper`](_autosummary/scribed.backends.mlx_whisper.html.md#module-scribed.backends.mlx_whisper)       | mlx-whisper (Whisper on Apple Silicon via MLX) backend for scribed.                |
| [`openai`](_autosummary/scribed.backends.openai.html.md#module-scribed.backends.openai)                 | OpenAI transcription backend for scribed.                                          |
| [`parakeet_mlx`](_autosummary/scribed.backends.parakeet_mlx.html.md#module-scribed.backends.parakeet_mlx)     | parakeet-mlx (NVIDIA Parakeet-TDT on Apple Silicon via MLX) backend for scribed.   |
| [`vosk`](_autosummary/scribed.backends.vosk.html.md#module-scribed.backends.vosk)                     | Vosk (Kaldi) backend for scribed.                                                  |
| [`whisper`](_autosummary/scribed.backends.whisper.html.md#module-scribed.backends.whisper)               | OpenAI Whisper (PyTorch) backend for scribed.                                      |
| [`whispercpp`](_autosummary/scribed.backends.whispercpp.html.md#module-scribed.backends.whispercpp)         | whisper.cpp (pywhispercpp) backend for scribed.                                    |
| [`whisperx`](_autosummary/scribed.backends.whisperx.html.md#module-scribed.backends.whisperx)             | WhisperX (batched Whisper + alignment + optional diarization) backend for scribed. |


# _autosummary/scribed.backends.assemblyai.html.md

# scribed.backends.assemblyai

AssemblyAI backend for scribed.

### Modules

| [`adapter`](_autosummary/scribed.backends.assemblyai.adapter.html.md#module-scribed.backends.assemblyai.adapter)   | Adapter for the AssemblyAI (Universal) transcription backend.       |
|-------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------|
| [`config`](_autosummary/scribed.backends.assemblyai.config.html.md#module-scribed.backends.assemblyai.config)     | Configuration for the AssemblyAI (Universal) transcription backend. |


# _autosummary/scribed.backends.assemblyai.adapter.html.md

# scribed.backends.assemblyai.adapter

Adapter for the AssemblyAI (Universal) transcription backend.

Maps scribed’s normalized request onto `assemblyai.Transcriber.transcribe` and
the returned transcript onto a [`scribed.base.Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript). When speaker
labels are requested AssemblyAI returns `utterances` (one diarized speaker
turn each, with nested words); otherwise we build a single segment from the full
text and its word stream. AssemblyAI reports times in **milliseconds**, so we
divide by 1000 to get scribed’s seconds. The SDK and credential are resolved
lazily so `import scribed` stays dependency-free.

### Classes

| [`Adapter`](_autosummary/scribed.backends.assemblyai.adapter.html.md#scribed.backends.assemblyai.adapter.Adapter)(config)   | AssemblyAI (Universal) transcription adapter.   |
|--------------------------------------------------------------------|-------------------------------------------------|

### *class* scribed.backends.assemblyai.adapter.Adapter(config)

Bases: [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

AssemblyAI (Universal) transcription adapter.

#### accepts_api_key *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= True*

`True` in a backend that resolves its key through `credential()`, so
it can be handed one (see `ServiceHandle.with_api_key`).


# _autosummary/scribed.backends.assemblyai.config.html.md

# scribed.backends.assemblyai.config

Configuration for the AssemblyAI (Universal) transcription backend.

AssemblyAI is a hosted speech-to-text API built on its Universal model. It
provides speaker diarization (`speaker_labels`), word-level timestamps, and a
suite of audio-intelligence features (sentiment, topics, summarization, …).
The SDK uploads local files for you, so a transcribe call accepts either a local
file path or a publicly reachable URL.

The two normalized params scribed exposes here map onto
`assemblyai.TranscriptionConfig` fields: `language` -> `language_code` and
`diarize` -> `speaker_labels`. Additional native config (sentiment_analysis,
iab_categories, summarization, …) can be passed through and is forwarded to
`TranscriptionConfig` verbatim.


# _autosummary/scribed.backends.deepgram.html.md

# scribed.backends.deepgram

Deepgram (Nova-3) backend for scribed.

### Modules

| [`adapter`](_autosummary/scribed.backends.deepgram.adapter.html.md#module-scribed.backends.deepgram.adapter)   | Adapter for the Deepgram (Nova-3) transcription backend.       |
|-----------------------------------------------------------------------------------------------------|----------------------------------------------------------------|
| [`config`](_autosummary/scribed.backends.deepgram.config.html.md#module-scribed.backends.deepgram.config)     | Configuration for the Deepgram (Nova-3) transcription backend. |


# _autosummary/scribed.backends.deepgram.adapter.html.md

# scribed.backends.deepgram.adapter

Adapter for the Deepgram (Nova-3) transcription backend.

Maps scribed’s normalized request onto Deepgram’s pre-recorded REST endpoint and
the returned JSON onto a [`scribed.base.Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript). The SDK and credential
are resolved lazily so `import scribed` stays dependency-free.

When `utterances=True` (always, here) Deepgram returns
`results.utterances` — one diarized speaker turn each, with nested words — and
we build one [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment) per utterance (carrying
`speaker=str(utt.speaker)`). When utterances are absent we fall back to a single
segment built from `channels[0].alternatives[0]`. Deepgram reports times in
**seconds** and confidence already in `[0, 1]`, so no rescaling is needed.

The Deepgram Python SDK surface has shifted across major versions, so both the
SDK accessor and the response parsing here are deliberately defensive: we try the
v3 `listen.rest.v("1")` accessor first, fall back to the older
`listen.prerecorded.v("1")` one, and read response fields through `.to_dict()`
(falling back to `getattr`) so plain dicts and SDK objects are handled alike.

### Classes

| [`Adapter`](_autosummary/scribed.backends.deepgram.adapter.html.md#scribed.backends.deepgram.adapter.Adapter)(config)   | Deepgram (Nova-3) transcription adapter.   |
|--------------------------------------------------------------------|--------------------------------------------|

### *class* scribed.backends.deepgram.adapter.Adapter(config)

Bases: [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

Deepgram (Nova-3) transcription adapter.

#### accepts_api_key *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= True*

`True` in a backend that resolves its key through `credential()`, so
it can be handed one (see `ServiceHandle.with_api_key`).


# _autosummary/scribed.backends.deepgram.config.html.md

# scribed.backends.deepgram.config

Configuration for the Deepgram (Nova-3) transcription backend.

Deepgram’s hosted speech-to-text API. Nova-3 is a fast, accurate model with
diarization, word-level timestamps, and streaming — ~$0.0043/min with diarization
and $200 of free credit on signup.

The native kwargs declared here (`model`, `diarize`, `language`) are
forwarded by the adapter into `PrerecordedOptions`; the adapter additionally
sets `smart_format`, `punctuate` and `utterances` so that diarized speaker
turns come back as `results.utterances` (one [`scribed.base.Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)
each, carrying nested word-level timing).


# _autosummary/scribed.backends.elevenlabs.html.md

# scribed.backends.elevenlabs

ElevenLabs Scribe backend for scribed.

### Modules

| [`adapter`](_autosummary/scribed.backends.elevenlabs.adapter.html.md#module-scribed.backends.elevenlabs.adapter)   | Adapter for the ElevenLabs Scribe transcription backend.       |
|-------------------------------------------------------------------------------------------------------|----------------------------------------------------------------|
| [`config`](_autosummary/scribed.backends.elevenlabs.config.html.md#module-scribed.backends.elevenlabs.config)     | Configuration for the ElevenLabs Scribe transcription backend. |


# _autosummary/scribed.backends.elevenlabs.adapter.html.md

# scribed.backends.elevenlabs.adapter

Adapter for the ElevenLabs Scribe transcription backend.

Maps scribed’s normalized request onto `client.speech_to_text.convert` (model
`scribe_v1`) and the response onto a [`scribed.base.Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript).

Scribe’s response has no segment structure: it returns the full `text` plus a
flat `words` stream where each item carries `text`, `start`/`end` (in
seconds), a `type` (`"word"` | `"spacing"` | `"audio_event"`) and — when
`diarize=True` — a `speaker_id`. This adapter filters the stream down to
actual words, then groups *consecutive* words by `speaker_id` into segments
(starting a new segment whenever the speaker changes). When no speaker ids are
present (e.g. `diarize=False`), all words form a single segment. The full
`resp.text` is always carried through as the authoritative transcript.

The client and credential are resolved lazily so `import scribed` stays
dependency-free.

### Classes

| [`Adapter`](_autosummary/scribed.backends.elevenlabs.adapter.html.md#scribed.backends.elevenlabs.adapter.Adapter)(config)   | ElevenLabs Scribe transcription adapter (caches one client lazily).   |
|--------------------------------------------------------------------|-----------------------------------------------------------------------|

### *class* scribed.backends.elevenlabs.adapter.Adapter(config)

Bases: [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

ElevenLabs Scribe transcription adapter (caches one client lazily).

#### accepts_api_key *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= True*

`True` in a backend that resolves its key through `credential()`, so
it can be handed one (see `ServiceHandle.with_api_key`).

#### can_fetch_url(url)

Scribe fetches only HTTPS addresses (`cloud_storage_url`, or `source_url` in newer SDKs).

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)


# _autosummary/scribed.backends.elevenlabs.config.html.md

# scribed.backends.elevenlabs.config

Configuration for the ElevenLabs Scribe transcription backend.

Uses ElevenLabs’ hosted `speech_to_text.convert` endpoint with the
`scribe_v1` model. Scribe returns the full text plus a flat `words` stream
(each word carrying `start`/`end` in seconds, a `type` of
`word`/`spacing`/`audio_event`, and — when `diarize=True` — a
`speaker_id`). There is no segment structure in the response; the adapter
builds segments by grouping consecutive `word` items by `speaker_id`.


# _autosummary/scribed.backends.faster_whisper.html.md

# scribed.backends.faster_whisper

faster-whisper (CTranslate2) backend for scribed.

### Modules

| [`adapter`](_autosummary/scribed.backends.faster_whisper.adapter.html.md#module-scribed.backends.faster_whisper.adapter)   | Adapter for the faster-whisper backend.       |
|-----------------------------------------------------------------------------------------------------------|-----------------------------------------------|
| [`config`](_autosummary/scribed.backends.faster_whisper.config.html.md#module-scribed.backends.faster_whisper.config)     | Configuration for the faster-whisper backend. |


# _autosummary/scribed.backends.faster_whisper.adapter.html.md

# scribed.backends.faster_whisper.adapter

Adapter for the faster-whisper backend.

Maps scribed’s normalized request onto `faster_whisper.WhisperModel` and
its native `Segment`/`Word` stream onto a [`scribed.base.Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript).
The engine and model are imported and constructed lazily so `import scribed`
stays dependency-free.

### Classes

| [`Adapter`](_autosummary/scribed.backends.faster_whisper.adapter.html.md#scribed.backends.faster_whisper.adapter.Adapter)(config)   | faster-whisper adapter (caches one model per requested size).   |
|--------------------------------------------------------------------|-----------------------------------------------------------------|

### *class* scribed.backends.faster_whisper.adapter.Adapter(config)

Bases: [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

faster-whisper adapter (caches one model per requested size).


# _autosummary/scribed.backends.faster_whisper.config.html.md

# scribed.backends.faster_whisper.config

Configuration for the faster-whisper backend.

faster-whisper runs OpenAI’s Whisper models via CTranslate2 — fast, accurate, and
CPU-capable, with no system ffmpeg required (it decodes via bundled PyAV). This is
scribed’s default local engine.

Model selection (and device / compute type) are read from the environment so the
default just works, while power users can tune them:

- `SCRIBED_FASTER_WHISPER_MODEL` (default `"base"`; e.g. `small`, `large-v3`)
- `SCRIBED_FASTER_WHISPER_DEVICE` (default `"auto"`; `cpu` / `cuda`)
- `SCRIBED_FASTER_WHISPER_COMPUTE` (default `"default"`; e.g. `int8`, `float16`)

…or pass `model=` to a transcribe call.


# _autosummary/scribed.backends.google_speech.html.md

# scribed.backends.google_speech

Google Cloud Speech-to-Text backend for scribed.

### Modules

| [`adapter`](_autosummary/scribed.backends.google_speech.adapter.html.md#module-scribed.backends.google_speech.adapter)   | Adapter for the Google Cloud Speech-to-Text (v1) backend.       |
|----------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------|
| [`config`](_autosummary/scribed.backends.google_speech.config.html.md#module-scribed.backends.google_speech.config)     | Configuration for the Google Cloud Speech-to-Text (v1) backend. |


# _autosummary/scribed.backends.google_speech.adapter.html.md

# scribed.backends.google_speech.adapter

Adapter for the Google Cloud Speech-to-Text (v1) backend.

Maps scribed’s normalized request onto `google.cloud.speech` and the response
onto a [`scribed.base.Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript). The audio is decoded to a mono float32
waveform and re-encoded as int16 LINEAR16 PCM at the *source* sample rate (Google
accepts 8000-48000 Hz for LINEAR16, so no resampling is needed), which avoids
format/encoding guesswork. `long_running_recognize` is used for robustness with
audio longer than a minute.

The SDK and credentials are resolved lazily so `import scribed` stays
dependency-free. Google uses Application Default Credentials
(`GOOGLE_APPLICATION_CREDENTIALS`); the client picks them up from the
environment, so no `api_key` is passed.

### Module Attributes

| [`DFLT_LANGUAGE_CODE`](_autosummary/scribed.backends.google_speech.adapter.html.md#scribed.backends.google_speech.adapter.DFLT_LANGUAGE_CODE)   | Language used when the caller does not specify one (Google requires a code).   |
|-----------------------------------------------------------------------|--------------------------------------------------------------------------------|
| [`DFLT_OP_TIMEOUT`](_autosummary/scribed.backends.google_speech.adapter.html.md#scribed.backends.google_speech.adapter.DFLT_OP_TIMEOUT)      | Timeout (seconds) waiting on the long-running recognize operation.             |

### Classes

| [`Adapter`](_autosummary/scribed.backends.google_speech.adapter.html.md#scribed.backends.google_speech.adapter.Adapter)(config)   | Google Cloud Speech-to-Text (v1) adapter.   |
|--------------------------------------------------------------------|---------------------------------------------|

### *class* scribed.backends.google_speech.adapter.Adapter(config)

Bases: [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

Google Cloud Speech-to-Text (v1) adapter.

### scribed.backends.google_speech.adapter.DFLT_LANGUAGE_CODE *= 'en-US'*

Language used when the caller does not specify one (Google requires a code).

### scribed.backends.google_speech.adapter.DFLT_OP_TIMEOUT *= 600*

Timeout (seconds) waiting on the long-running recognize operation.


# _autosummary/scribed.backends.google_speech.config.html.md

# scribed.backends.google_speech.config

Configuration for the Google Cloud Speech-to-Text (v1) backend.

Google Cloud Speech-to-Text is a hosted ASR API. This facade uses the v1
`long_running_recognize` endpoint for robustness with audio longer than a
minute, and decodes the input to mono LINEAR16 PCM (at the source sample rate)
so there is no format-guessing or resampling. It supports speaker diarization
and word-level time offsets.

Authentication uses Application Default Credentials: point
`GOOGLE_APPLICATION_CREDENTIALS` at a service-account JSON key file and the
client picks it up from the environment — no `api_key` is passed.

The normalized params map onto the fields the adapter uses to build a
`speech.RecognitionConfig`: `language` -> `language_code`,
`diarize` -> `diarize` (toggles `SpeakerDiarizationConfig`), and
`model` -> `model` (e.g. `"latest_long"`). The adapter consumes these
explicitly rather than forwarding them blindly, since not all map 1:1 onto the
config constructor.


# _autosummary/scribed.backends.groq.html.md

# scribed.backends.groq

Groq (hosted Whisper) backend for scribed.

### Modules

| [`adapter`](_autosummary/scribed.backends.groq.adapter.html.md#module-scribed.backends.groq.adapter)   | Adapter for the Groq (hosted Whisper) transcription backend.       |
|-------------------------------------------------------------------------------------------------|--------------------------------------------------------------------|
| [`config`](_autosummary/scribed.backends.groq.config.html.md#module-scribed.backends.groq.config)     | Configuration for the Groq (hosted Whisper) transcription backend. |


# _autosummary/scribed.backends.groq.adapter.html.md

# scribed.backends.groq.adapter

Adapter for the Groq (hosted Whisper) transcription backend.

Groq’s audio-transcriptions API mirrors OpenAI’s, so this adapter is a close
sibling of [`scribed.backends.openai.adapter`](_autosummary/scribed.backends.openai.adapter.html.md#module-scribed.backends.openai.adapter): it maps scribed’s normalized
request onto `client.audio.transcriptions.create` and the `verbose_json`
response onto a [`scribed.base.Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript). The Groq SDK and credential
are resolved lazily so `import scribed` stays dependency-free, and the audio is
sent as a `(filename, bytes)` tuple via [`scribed.util.load_audio_bytes()`](_autosummary/scribed.util.html.md#scribed.util.load_audio_bytes).

### Classes

| [`Adapter`](_autosummary/scribed.backends.groq.adapter.html.md#scribed.backends.groq.adapter.Adapter)(config)   | Groq hosted-Whisper transcription adapter (client cached lazily).   |
|--------------------------------------------------------------------|---------------------------------------------------------------------|

### *class* scribed.backends.groq.adapter.Adapter(config)

Bases: [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

Groq hosted-Whisper transcription adapter (client cached lazily).

#### accepts_api_key *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= True*

`True` in a backend that resolves its key through `credential()`, so
it can be handed one (see `ServiceHandle.with_api_key`).


# _autosummary/scribed.backends.groq.config.html.md

# scribed.backends.groq.config

Configuration for the Groq (hosted Whisper) transcription backend.

Groq serves OpenAI’s Whisper models (`whisper-large-v3` and the faster
`whisper-large-v3-turbo`) on its LPU inference stack — extremely fast and
cheap. The HTTP API mirrors OpenAI’s audio-transcriptions endpoint, so
`response_format="verbose_json"` yields the same segment shape (`start`,
`end`, `text`, `avg_logprob`, `no_speech_prob`) and word/segment
timestamp granularities. `turbo` is the default for its speed/cost; switch to
`whisper-large-v3` for maximum accuracy.


# _autosummary/scribed.backends.mlx_whisper.html.md

# scribed.backends.mlx_whisper

mlx-whisper (Whisper on Apple Silicon via MLX) backend for scribed.

### Modules

| [`adapter`](_autosummary/scribed.backends.mlx_whisper.adapter.html.md#module-scribed.backends.mlx_whisper.adapter)   | Adapter for the mlx-whisper backend (Whisper on Apple Silicon via MLX).       |
|--------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------|
| [`config`](_autosummary/scribed.backends.mlx_whisper.config.html.md#module-scribed.backends.mlx_whisper.config)     | Configuration for the mlx-whisper backend (Whisper on Apple Silicon via MLX). |


# _autosummary/scribed.backends.mlx_whisper.adapter.html.md

# scribed.backends.mlx_whisper.adapter

Adapter for the mlx-whisper backend (Whisper on Apple Silicon via MLX).

Decodes the input to a float32 mono 16 kHz array (no ffmpeg needed), calls
`mlx_whisper.transcribe(array, path_or_hf_repo=...)` and maps its
openai-whisper-shaped result dict onto a [`scribed.base.Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript).
`mlx_whisper` is imported on first use, after the Apple-Silicon check, so this
module imports anywhere.

### Module Attributes

| [`MODEL_REPO_TEMPLATE`](_autosummary/scribed.backends.mlx_whisper.adapter.html.md#scribed.backends.mlx_whisper.adapter.MODEL_REPO_TEMPLATE)   | How a bare Whisper size maps to an `mlx-community` repo id.                                                          |
|------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------|
| [`MODEL_REPO_OVERRIDES`](_autosummary/scribed.backends.mlx_whisper.adapter.html.md#scribed.backends.mlx_whisper.adapter.MODEL_REPO_OVERRIDES)  | Sizes whose mlx-community repo does not follow [`MODEL_REPO_TEMPLATE`](_autosummary/scribed.backends.mlx_whisper.adapter.html.md#scribed.backends.mlx_whisper.adapter.MODEL_REPO_TEMPLATE). |

### Functions

| [`resolve_model_repo`](_autosummary/scribed.backends.mlx_whisper.adapter.html.md#scribed.backends.mlx_whisper.adapter.resolve_model_repo)(model)   | Resolve a model name to a Hugging Face repo id for `mlx_whisper`.   |
|------------------------------------------------------------------------------|---------------------------------------------------------------------|

### Classes

| [`Adapter`](_autosummary/scribed.backends.mlx_whisper.adapter.html.md#scribed.backends.mlx_whisper.adapter.Adapter)(config)   | mlx-whisper adapter (Apple Silicon only).   |
|--------------------------------------------------------------------|---------------------------------------------|

### *class* scribed.backends.mlx_whisper.adapter.Adapter(config)

Bases: [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

mlx-whisper adapter (Apple Silicon only).

#### module_name *= 'mlx_whisper'*

Engine module name — the seam tests use to inject a fake backend.

### scribed.backends.mlx_whisper.adapter.MODEL_REPO_OVERRIDES *= {'large-v3-turbo': 'mlx-community/whisper-large-v3-turbo', 'turbo': 'mlx-community/whisper-large-v3-turbo'}*

Sizes whose mlx-community repo does not follow [`MODEL_REPO_TEMPLATE`](_autosummary/scribed.backends.mlx_whisper.adapter.html.md#scribed.backends.mlx_whisper.adapter.MODEL_REPO_TEMPLATE).

### scribed.backends.mlx_whisper.adapter.MODEL_REPO_TEMPLATE *= 'mlx-community/whisper-{model}-mlx'*

How a bare Whisper size maps to an `mlx-community` repo id.

### scribed.backends.mlx_whisper.adapter.resolve_model_repo(model)

Resolve a model name to a Hugging Face repo id for `mlx_whisper`.

```pycon
>>> resolve_model_repo("base")
'mlx-community/whisper-base-mlx'
>>> resolve_model_repo("turbo")
'mlx-community/whisper-large-v3-turbo'
>>> resolve_model_repo("someone/custom-whisper")
'someone/custom-whisper'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/scribed.backends.mlx_whisper.config.html.md

# scribed.backends.mlx_whisper.config

Configuration for the mlx-whisper backend (Whisper on Apple Silicon via MLX).

[mlx-whisper](https://pypi.org/project/mlx-whisper/) is Apple’s (ml-explore)
port of OpenAI Whisper to MLX: it runs on the M-series GPU with unified memory, and
returns openai-whisper-shaped results (segments, optional word timestamps).
macOS on Apple Silicon only.

`model` is either a Hugging Face repo id (`"mlx-community/whisper-large-v3-turbo"`,
the default) or a bare Whisper size (`"tiny"`, `"base"`, `"small"`,
`"medium"`, `"large-v3"`, `"turbo"`), resolved by
[`scribed.backends.mlx_whisper.adapter.resolve_model_repo()`](_autosummary/scribed.backends.mlx_whisper.adapter.html.md#scribed.backends.mlx_whisper.adapter.resolve_model_repo).

### Module Attributes

| [`DEFAULT_MODEL`](_autosummary/scribed.backends.mlx_whisper.config.html.md#scribed.backends.mlx_whisper.config.DEFAULT_MODEL)   | Default MLX Whisper weights (fast and accurate on M2+).   |
|------------------------------------------------------------------|-----------------------------------------------------------|

### scribed.backends.mlx_whisper.config.DEFAULT_MODEL *= 'mlx-community/whisper-large-v3-turbo'*

Default MLX Whisper weights (fast and accurate on M2+).


# _autosummary/scribed.backends.openai.html.md

# scribed.backends.openai

OpenAI transcription backend for scribed.

### Modules

| [`adapter`](_autosummary/scribed.backends.openai.adapter.html.md#module-scribed.backends.openai.adapter)   | Adapter for the OpenAI transcription backend.       |
|---------------------------------------------------------------------------------------------------|-----------------------------------------------------|
| [`config`](_autosummary/scribed.backends.openai.config.html.md#module-scribed.backends.openai.config)     | Configuration for the OpenAI transcription backend. |


# _autosummary/scribed.backends.openai.adapter.html.md

# scribed.backends.openai.adapter

Adapter for the OpenAI transcription backend.

Maps scribed’s normalized request onto `client.audio.transcriptions.create` and
the response onto a [`scribed.base.Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript). The client and credential
are resolved lazily so `import scribed` stays dependency-free.

### Classes

| [`Adapter`](_autosummary/scribed.backends.openai.adapter.html.md#scribed.backends.openai.adapter.Adapter)(config)   | OpenAI transcription adapter.   |
|--------------------------------------------------------------------|---------------------------------|

### *class* scribed.backends.openai.adapter.Adapter(config)

Bases: [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

OpenAI transcription adapter.

#### accepts_api_key *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= True*

`True` in a backend that resolves its key through `credential()`, so
it can be handed one (see `ServiceHandle.with_api_key`).


# _autosummary/scribed.backends.openai.config.html.md

# scribed.backends.openai.config

Configuration for the OpenAI transcription backend.

Uses OpenAI’s hosted audio-transcriptions endpoint. `whisper-1` returns rich
`verbose_json` (segments + timing); the `gpt-4o-transcribe` /
`gpt-4o-mini-transcribe` models return text/json only (no segment timing).


# _autosummary/scribed.backends.parakeet_mlx.html.md

# scribed.backends.parakeet_mlx

parakeet-mlx (NVIDIA Parakeet-TDT on Apple Silicon via MLX) backend for scribed.

### Modules

| [`adapter`](_autosummary/scribed.backends.parakeet_mlx.adapter.html.md#module-scribed.backends.parakeet_mlx.adapter)   | Adapter for the parakeet-mlx backend (NVIDIA Parakeet-TDT on Apple Silicon).       |
|---------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------|
| [`config`](_autosummary/scribed.backends.parakeet_mlx.config.html.md#module-scribed.backends.parakeet_mlx.config)     | Configuration for the parakeet-mlx backend (NVIDIA Parakeet-TDT on Apple Silicon). |


# _autosummary/scribed.backends.parakeet_mlx.adapter.html.md

# scribed.backends.parakeet_mlx.adapter

Adapter for the parakeet-mlx backend (NVIDIA Parakeet-TDT on Apple Silicon).

Loads a model with `parakeet_mlx.from_pretrained(repo)` (cached per repo),
transcribes a temporary audio file, and maps the returned `AlignedResult`’s
sentences (text + float-second `start`/`end`) onto scribed segments.
Parakeet’s tokens are sub-word pieces, so no word list is emitted.
`parakeet_mlx` is imported on first use, after the Apple-Silicon check.

### Classes

| [`Adapter`](_autosummary/scribed.backends.parakeet_mlx.adapter.html.md#scribed.backends.parakeet_mlx.adapter.Adapter)(config)   | parakeet-mlx adapter (Apple Silicon only; caches one model per repo).   |
|--------------------------------------------------------------------|-------------------------------------------------------------------------|

### *class* scribed.backends.parakeet_mlx.adapter.Adapter(config)

Bases: [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

parakeet-mlx adapter (Apple Silicon only; caches one model per repo).

#### module_name *= 'parakeet_mlx'*

Engine module name — the seam tests use to inject a fake backend.


# _autosummary/scribed.backends.parakeet_mlx.config.html.md

# scribed.backends.parakeet_mlx.config

Configuration for the parakeet-mlx backend (NVIDIA Parakeet-TDT on Apple Silicon).

[parakeet-mlx](https://pypi.org/project/parakeet-mlx/) runs NVIDIA’s
Parakeet-TDT models on Apple Silicon via MLX: among the fastest accurate local
English (v2) / 25-European-language (v3) engines. macOS on Apple Silicon only.
The language is detected by the model itself (no `language` argument).

### Module Attributes

| [`DEFAULT_MODEL`](_autosummary/scribed.backends.parakeet_mlx.config.html.md#scribed.backends.parakeet_mlx.config.DEFAULT_MODEL)   | multilingual, 25 European languages).   |
|------------------------------------------------------------------|-----------------------------------------|

### scribed.backends.parakeet_mlx.config.DEFAULT_MODEL *= 'mlx-community/parakeet-tdt-0.6b-v3'*

multilingual, 25 European languages).

* **Type:**
  Default Parakeet weights (v3


# _autosummary/scribed.backends.vosk.html.md

# scribed.backends.vosk

Vosk (Kaldi) backend for scribed.

### Modules

| [`adapter`](_autosummary/scribed.backends.vosk.adapter.html.md#module-scribed.backends.vosk.adapter)   | Adapter for the Vosk (Kaldi) backend.       |
|-------------------------------------------------------------------------------------------------|---------------------------------------------|
| [`config`](_autosummary/scribed.backends.vosk.config.html.md#module-scribed.backends.vosk.config)     | Configuration for the Vosk (Kaldi) backend. |


# _autosummary/scribed.backends.vosk.adapter.html.md

# scribed.backends.vosk.adapter

Adapter for the Vosk (Kaldi) backend.

Vosk is an offline Kaldi-based recognizer that decodes **16 kHz mono 16-bit PCM**
fed in chunks. This adapter reads any supported audio input as a float32 mono
waveform, resamples to 16 kHz when needed, converts to little-endian int16 PCM,
streams it through a `vosk.KaldiRecognizer`, and maps Vosk’s per-result
JSON (with `SetWords(True)` word timings/confidences) onto a
[`scribed.base.Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript).

The engine SDK is imported lazily and the model is cached on the adapter so
`import scribed` stays dependency-free and repeated calls reuse the model.

Model selection:

- `SCRIBED_VOSK_MODEL` (a path to an unpacked model dir) is preferred when set.
- Otherwise `Model(lang=<language>)` (default `"en-us"`) auto-downloads a
  small model for the requested language on first use.

### Classes

| [`Adapter`](_autosummary/scribed.backends.vosk.adapter.html.md#scribed.backends.vosk.adapter.Adapter)(config)   | Vosk adapter (caches one model per requested language / model path).   |
|--------------------------------------------------------------------|------------------------------------------------------------------------|

### *class* scribed.backends.vosk.adapter.Adapter(config)

Bases: [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

Vosk adapter (caches one model per requested language / model path).


# _autosummary/scribed.backends.vosk.config.html.md

# scribed.backends.vosk.config

Configuration for the Vosk (Kaldi) backend.

Vosk is an offline, streaming speech-recognition toolkit built on Kaldi. It runs
fully locally with no network call and supports incremental (chunked) decoding,
which makes it a good fit for low-latency / privacy-sensitive transcription.

Vosk needs **16 kHz mono 16-bit PCM** audio; the adapter handles resampling and
PCM conversion, so callers can pass any supported audio input.

Model selection:

- `SCRIBED_VOSK_MODEL` — if set, a filesystem path to an unpacked Vosk model
  directory (`Model(model_path=...)`). Preferred when present.
- Otherwise the adapter uses `Model(lang=<language>)` (default `"en-us"`),
  which auto-downloads a small model for that language on first use. The
  `language` request kwarg picks the lang code.


# _autosummary/scribed.backends.whisper.html.md

# scribed.backends.whisper

OpenAI Whisper (PyTorch) backend for scribed.

### Modules

| [`adapter`](_autosummary/scribed.backends.whisper.adapter.html.md#module-scribed.backends.whisper.adapter)   | Adapter for the OpenAI Whisper (PyTorch) backend.       |
|----------------------------------------------------------------------------------------------------|---------------------------------------------------------|
| [`config`](_autosummary/scribed.backends.whisper.config.html.md#module-scribed.backends.whisper.config)     | Configuration for the OpenAI Whisper (PyTorch) backend. |


# _autosummary/scribed.backends.whisper.adapter.html.md

# scribed.backends.whisper.adapter

Adapter for the OpenAI Whisper (PyTorch) backend.

Maps scribed’s normalized request onto `whisper.load_model(...).transcribe(...)`
and the resulting result-dict onto a [`scribed.base.Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript). The engine
and model are imported and constructed lazily so `import scribed` stays
dependency-free.

The reference Whisper decodes audio with a system `ffmpeg` and expects a real
file path, so in-memory inputs are first materialized via
[`scribed.util.ensure_file_path()`](_autosummary/scribed.util.html.md#scribed.util.ensure_file_path) (and cleaned up afterwards).

### Classes

| [`Adapter`](_autosummary/scribed.backends.whisper.adapter.html.md#scribed.backends.whisper.adapter.Adapter)(config)   | OpenAI Whisper (PyTorch) adapter (caches one model per requested size).   |
|--------------------------------------------------------------------|---------------------------------------------------------------------------|

### *class* scribed.backends.whisper.adapter.Adapter(config)

Bases: [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

OpenAI Whisper (PyTorch) adapter (caches one model per requested size).


# _autosummary/scribed.backends.whisper.config.html.md

# scribed.backends.whisper.config

Configuration for the OpenAI Whisper (PyTorch) backend.

This is the original PyTorch reference implementation of Whisper
(`openai-whisper`), run fully locally. Unlike faster-whisper it requires a
system `ffmpeg` to decode audio, so the adapter always hands the engine a real
file path.

Model selection is read from the environment so the default just works, while
power users can tune it:

- `SCRIBED_WHISPER_MODEL` (default `"base"`; e.g. `small`, `large-v3`)

…or pass `model=` to a transcribe call. Word-level timestamps are available
(`word_timestamps=True`) and translation via `task="translate"`.


# _autosummary/scribed.backends.whispercpp.html.md

# scribed.backends.whispercpp

whisper.cpp (pywhispercpp) backend for scribed.

### Modules

| [`adapter`](_autosummary/scribed.backends.whispercpp.adapter.html.md#module-scribed.backends.whispercpp.adapter)   | Adapter for the whisper.cpp backend (via the `pywhispercpp` binding).   |
|-------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`config`](_autosummary/scribed.backends.whispercpp.config.html.md#module-scribed.backends.whispercpp.config)     | Configuration for the whisper.cpp (pywhispercpp) backend.               |


# _autosummary/scribed.backends.whispercpp.adapter.html.md

# scribed.backends.whispercpp.adapter

Adapter for the whisper.cpp backend (via the `pywhispercpp` binding).

Maps scribed’s normalized request onto `pywhispercpp.model.Model` and its
native `Segment` stream onto a [`scribed.base.Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript). The engine is
imported and the model constructed lazily so `import scribed` stays
dependency-free; one `Model` is cached per requested size on the adapter.

whisper.cpp reports segment timestamps in *centiseconds* (1/100th of a second),
so `seg.t0` / `seg.t1` are divided by 100 to get seconds. There are no
per-word timestamps by default; a per-segment confidence (the geometric mean of
token probabilities, in `[0, 1]`) is surfaced when whisper.cpp computes it.

### Classes

| [`Adapter`](_autosummary/scribed.backends.whispercpp.adapter.html.md#scribed.backends.whispercpp.adapter.Adapter)(config)   | whisper.cpp adapter (caches one model per requested size).   |
|--------------------------------------------------------------------|--------------------------------------------------------------|

### *class* scribed.backends.whispercpp.adapter.Adapter(config)

Bases: [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

whisper.cpp adapter (caches one model per requested size).


# _autosummary/scribed.backends.whispercpp.config.html.md

# scribed.backends.whispercpp.config

Configuration for the whisper.cpp (pywhispercpp) backend.

`pywhispercpp` is a thin Python binding over ggerganov’s whisper.cpp — a pure
C/C++ implementation of Whisper with no Python ML stack. It runs fully locally,
excels on Apple Silicon (Metal) and CPU, and keeps memory low via quantized ggml
models. The ggml weights for a model size are downloaded automatically on first
use.

Model selection is read from the environment so the default just works, while
power users can tune it:

- `SCRIBED_WHISPERCPP_MODEL` (default `"base"`; e.g. `small`, `large-v3`,
  or a direct path to a `ggml-*.bin` file)

…or pass `model=` to a transcribe call. The whisper.cpp engine returns timed
segments (no per-word timestamps by default). A per-segment confidence (the
geometric mean of token probabilities) is available and surfaced when present.


# _autosummary/scribed.backends.whisperx.html.md

# scribed.backends.whisperx

WhisperX (batched Whisper + alignment + optional diarization) backend for scribed.

### Modules

| [`adapter`](_autosummary/scribed.backends.whisperx.adapter.html.md#module-scribed.backends.whisperx.adapter)   | Adapter for the WhisperX backend (transcribe -> align -> optionally diarize).   |
|-----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`config`](_autosummary/scribed.backends.whisperx.config.html.md#module-scribed.backends.whisperx.config)     | Configuration for the WhisperX backend.                                         |


# _autosummary/scribed.backends.whisperx.adapter.html.md

# scribed.backends.whisperx.adapter

Adapter for the WhisperX backend (transcribe -> align -> optionally diarize).

Pipeline, on a float32 mono 16 kHz array (no ffmpeg needed):

1. `whisperx.load_model(model, device, compute_type=...)` (cached) then
   `.transcribe(audio, batch_size=..., language=...)`;
2. if `align`: `whisperx.load_align_model` + `whisperx.align` for accurate
   word timestamps;
3. if `diarize`: pyannote via WhisperX’s `DiarizationPipeline` +
   `whisperx.assign_word_speakers` (needs a Hugging Face token, env `HF_TOKEN`).

The result is openai-whisper-shaped, mapped by
`scribed.backends._whisper_common.whisper_result_to_segments()`. `whisperx` (and `torch`,
for device auto-detection) are imported on first use.

### Module Attributes

| [`DEFAULT_COMPUTE_TYPES`](_autosummary/scribed.backends.whisperx.adapter.html.md#scribed.backends.whisperx.adapter.DEFAULT_COMPUTE_TYPES)   | `compute_type` used when none is given, by device.   |
|--------------------------------------------------------------------------|------------------------------------------------------|

### Classes

| [`Adapter`](_autosummary/scribed.backends.whisperx.adapter.html.md#scribed.backends.whisperx.adapter.Adapter)(config)   | WhisperX adapter (caches ASR, alignment and diarization models).   |
|--------------------------------------------------------------------|--------------------------------------------------------------------|

### *class* scribed.backends.whisperx.adapter.Adapter(config)

Bases: [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

WhisperX adapter (caches ASR, alignment and diarization models).

#### module_name *= 'whisperx'*

Engine module name — the seam tests use to inject a fake backend.

### scribed.backends.whisperx.adapter.DEFAULT_COMPUTE_TYPES *= {'cpu': 'int8', 'cuda': 'float16'}*

`compute_type` used when none is given, by device.


# _autosummary/scribed.backends.whisperx.config.html.md

# scribed.backends.whisperx.config

Configuration for the WhisperX backend.

[WhisperX](https://github.com/m-bain/whisperX) = batched faster-whisper +
wav2vec2 forced alignment (accurate word timestamps) + optional pyannote speaker
diarization, in one pass — the sweet spot for multi-speaker meetings.

Diarization is off by default (speakers are a separate concern here —
see a dedicated diarizer); pass `diarize=True` to have WhisperX label
speakers. It needs a Hugging Face token (env `HF_TOKEN`) that has accepted the
pyannote model terms. `device`/`compute_type` default to CUDA + float16 when a
GPU is visible, else CPU + int8.

### Module Attributes

| [`DEFAULT_MODEL`](_autosummary/scribed.backends.whisperx.config.html.md#scribed.backends.whisperx.config.DEFAULT_MODEL)     | Default Whisper model size for WhisperX.                              |
|--------------------------------------------------------------------|-----------------------------------------------------------------------|
| [`HF_TOKEN_ENV_VARS`](_autosummary/scribed.backends.whisperx.config.html.md#scribed.backends.whisperx.config.HF_TOKEN_ENV_VARS) | Env var(s) holding the Hugging Face token pyannote diarization needs. |

### scribed.backends.whisperx.config.DEFAULT_MODEL *= 'large-v3'*

Default Whisper model size for WhisperX.

### scribed.backends.whisperx.config.HF_TOKEN_ENV_VARS *= ('HF_TOKEN', 'HUGGING_FACE_HUB_TOKEN')*

Env var(s) holding the Hugging Face token pyannote diarization needs.


# _autosummary/scribed.base.html.md

# scribed.base

Core types and normalized result objects for scribed.

Speech-to-text (ASR) engines disagree wildly on what they return: local Whisper
emits a list of timestamped segments; cloud APIs return nested JSON of
utterances/words with speaker labels and confidences; some engines return only a
plain string. scribed normalizes all of that into a small, stable set of
dataclasses so that callers get the *same shape* regardless of which backend
produced the transcript:

- [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript) — the full result of transcribing audio: a concatenated
  `text` (in time order) plus a list of structured `segments` carrying time
  spans, speakers and confidences, plus the untouched `raw` backend output for
  power users who need engine-specific detail.
- [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment) — one recognized span of speech (an utterance / chunk) with an
  optional [`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan), `speaker` (when diarized), `confidence` and
  nested word-level [`Word`](_autosummary/scribed.base.html.md#scribed.base.Word) units. Optionally an `is_final` flag (live
  streaming) and a capture `channel` (multi-source capture, e.g. mic vs system).
- [`Word`](_autosummary/scribed.base.html.md#scribed.base.Word) — a single word with its own time span (when the engine reports
  word-level timestamps).
- [`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan) — a `[start_ms, end_ms)` half-open interval in \*\*integer
  milliseconds\*\*; the temporal analog of a bounding box.

**Time is integer milliseconds, by design.** A transcript is \*standoff interval
annotation\* over the audio: segments reference the audio by time and never carry
the samples. Integer-millisecond time is accumulation-safe (offsetting a live
stream’s spans never drifts), hashable, and round-trippable to a wire format. For
ergonomics, [`Word`](_autosummary/scribed.base.html.md#scribed.base.Word)/[`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment) also expose read-only `start`/`end`
**float-second** convenience accessors derived from `span` — but `span` (in ms)
is the single source of truth.

The result dataclasses are **frozen** (immutable): a concern enriches a segment by
*copying* (`with_speaker` / `with_channel` / [`dataclasses.replace()`](https://docs.python.org/3/library/dataclasses.html#dataclasses.replace)), never
by mutating in place.

The input side is normalized too: every facade function accepts an
`AudioInput` — a path, URL, `bytes`, file-like object, or numpy waveform.
Concrete decoding happens lazily in [`scribed.util`](_autosummary/scribed.util.html.md#module-scribed.util), so importing scribed
never requires soundfile or numpy.

The design goal is *progressive disclosure*: `str(transcript)` gives you the
text, `transcript.text` is the same string, iterating yields its segments,
`transcript.srt` / `transcript.vtt` give you subtitles, and
`transcript.segments` / `transcript.raw` are there when you need structure.

### Classes

| [`Channel`](_autosummary/scribed.base.html.md#scribed.base.Channel)(\*values)                               | Which capture channel a segment came from (optional, `None` for generic STT).                                    |
|--------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------|
| [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)(text[, span, confidence, speaker, ...]) | One recognized span of speech (an utterance / chunk).                                                            |
| [`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan)(start_ms, end_ms)                      | A half-open `[start_ms, end_ms)` interval in **integer milliseconds**.                                           |
| [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)(text[, segments, backend, ...])      | The normalized result of transcribing audio with any backend.                                                    |
| [`Word`](_autosummary/scribed.base.html.md#scribed.base.Word)(text[, span, confidence, speaker])         | A single recognized word, with its own [`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan) when available. |

### *class* scribed.base.Channel(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Which capture channel a segment came from (optional, `None` for generic STT).

Generic single-source transcription leaves [`Segment.channel`](_autosummary/scribed.base.html.md#scribed.base.Segment.channel) as `None`.
Multi-source consumers (e.g. a meeting recorder capturing the microphone and
the system output separately) stamp the channel so “who spoke” survives all the
way down: `MIC` is the local user, `SYSTEM` is everyone else,
`MIXED` is a single/unknown source.

### *class* scribed.base.Segment(text, span=None, confidence=None, speaker=None, language=None, channel=None, is_final=True, words=(), meta=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One recognized span of speech (an utterance / chunk).

The main structured unit. A diarized speaker turn is just a segment whose
`speaker` is set. Frozen — enrich by copying (`with_speaker` /
`with_channel` / [`dataclasses.replace()`](https://docs.python.org/3/library/dataclasses.html#dataclasses.replace)), never mutate.

#### text

The recognized text for this span.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### span

The segment’s time span (ms), if the backend reports timestamps.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan)]

#### confidence

Recognition confidence in `[0, 1]` (normalized), if any.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]

#### speaker

Speaker label (e.g. `"A"`, `"speaker_0"`) when diarized.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### language

Detected/declared language code for this span, if any.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### channel

Capture provenance (mic/system/…) for multi-source consumers;
`None` for generic single-source transcription.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Channel`](_autosummary/scribed.base.html.md#scribed.base.Channel)]

#### is_final

`True` for a finalized segment (always so for batch); a live
streaming engine sets `False` on interim (partial) hypotheses.

* **Type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### words

Word-level units when the backend reports word timestamps.

* **Type:**
  [`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`Word`](_autosummary/scribed.base.html.md#scribed.base.Word), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]

#### meta

Backend-specific extras (avg_logprob, no_speech_prob, engine, …).

* **Type:**
  [`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

#### *property* end *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[float](https://docs.python.org/3/builtins/functions.html#float)]*

End time in **float seconds** (convenience), or `None` if untimed.

#### offset(by_ms)

Return a copy with `span` shifted later by `by_ms` (absolute time).

* **Return type:**
  [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)

#### *property* start *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[float](https://docs.python.org/3/builtins/functions.html#float)]*

Start time in **float seconds** (convenience), or `None` if untimed.

#### with_channel(channel)

Return a copy carrying a capture-channel label (frozen -> copy).

* **Return type:**
  [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)

#### with_speaker(speaker)

Return a copy carrying a speaker label (frozen -> copy, don’t mutate).

* **Return type:**
  [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)

### *class* scribed.base.TimeSpan(start_ms, end_ms)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A half-open `[start_ms, end_ms)` interval in **integer milliseconds**.

Integer time — never bare float seconds — so it is accumulation-safe (offsetting
a live stream’s spans never accrues float drift), hashable, and round-trippable.
The temporal analog of a bounding box.

```pycon
>>> TimeSpan(0, 1500).duration_ms
1500
>>> TimeSpan.from_seconds(1.0, 3.5).as_seconds
(1.0, 3.5)
```

#### *property* as_seconds *: [Tuple](https://docs.python.org/3/library/typing.html#typing.Tuple)[[float](https://docs.python.org/3/builtins/functions.html#float), [float](https://docs.python.org/3/builtins/functions.html#float)]*

`(start, end)` in float seconds (the format/subtitle boundary).

#### *property* duration_ms *: [int](https://docs.python.org/3/builtins/functions.html#int)*

Length of the interval in milliseconds (clamped at 0).

#### *classmethod* from_seconds(start, end)

Build a span from float seconds (e.g. from an STT engine’s output).

* **Return type:**
  [`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan)

#### offset(by_ms)

Return a copy shifted later by `by_ms` (e.g. to absolute stream time).

* **Return type:**
  [`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan)

### *class* scribed.base.Transcript(text, segments=(), backend='', language=None, duration=None, sample_rate=None, raw=None, meta=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

The normalized result of transcribing audio with any backend.

`text` is the headline payload: the full transcript in time order.
`segments` carries the structured spans (with times/speakers/confidences)
when the backend provides them. `raw` is the untouched backend output.
`meta` holds cross-cutting extras (model, timing, …).

Frozen: build via [`from_text()`](_autosummary/scribed.base.html.md#scribed.base.Transcript.from_text) / [`from_segments()`](_autosummary/scribed.base.html.md#scribed.base.Transcript.from_segments) or the constructor;
derive variants with [`with_meta()`](_autosummary/scribed.base.html.md#scribed.base.Transcript.with_meta) / [`filter_confidence()`](_autosummary/scribed.base.html.md#scribed.base.Transcript.filter_confidence).

Progressive disclosure:

```default
t = scribed.transcribe("talk.mp3")
print(t)                 # -> the transcript text
t.text                   # -> the same string
for seg in t:            # -> iterate Segments
    print(seg.start, seg.speaker, seg.text)   # seg.start in seconds
t.words                  # -> flattened word-level units
t.speakers               # -> sorted speaker labels (if diarized)
t.srt                    # -> SRT subtitles
t.vtt                    # -> WebVTT subtitles
t.raw                    # -> engine-specific structure
```

#### as_srt()

Render timed segments as SubRip (.srt). Segments without times or text are skipped.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### as_textgrid(`*`, words=True)

Render as a Praat TextGrid (long form): an `utterances` tier of the lines
(`speaker: text`) and, with `words=True`, a `words` tier when every
timed segment carries timed words. When lines overlap (speakers talking over
each other) and every line has a speaker, the lines and words go one tier per
speaker, `"<speaker> - utterances"` and `"<speaker> - words"` (MFA’s
convention) instead of the flat `utterances` tier; overlapping lines with an
unspeakered line get no word tier. [`parse()`](_autosummary/scribed.base.html.md#scribed.base.Transcript.parse) reads it back.

Overlapping lines are trimmed so each ends where the next begins (a segment
trimmed to nothing is dropped). A line’s text is `speaker: text`, unless
that would not read back (an unspeakered line whose text itself begins
`Word:`, or a speaker name with a space): then the `utterances` tier holds
the bare text and a `speakers` tier, over the same intervals, the speakers.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### as_vtt(`*`, words=False)

Render timed segments as WebVTT (.vtt). Segments without times or text are skipped.

With `words=True`, a segment whose words are all timed carries an inline
timestamp before every word after the first (`Step <00:00:01.500>left`),
the form YouTube’s automatic captions take. Segments without timed words
keep their plain text. Cue text and speaker names are escaped (`&`,
`<`, `>`) so they cannot be mistaken for cue markup.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### at_speaker(speaker)

Segments attributed to a given speaker.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)]

#### *property* duration_ms *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[int](https://docs.python.org/3/builtins/functions.html#int)]*

Total duration in milliseconds (convenience), or `None` if unknown.

#### filter_confidence(min_confidence)

Return a copy keeping only segments at or above `min_confidence`.

Segments without a confidence are dropped. `text` is rebuilt from the
surviving segments.

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

#### *classmethod* from_segments(segments, `*`, backend='', raw=None, text=None, joiner=' ', language=None, duration=None, sample_rate=None, \*\*meta)

Build a result from structured segments.

If `text` is not given it is synthesized by joining the segments’ text
in their given order with `joiner` (callers should pass segments
already in time order, or pre-join and pass `text` explicitly).

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

#### *classmethod* from_text(text, `*`, backend='', raw=None, \*\*meta)

Build a minimal result from just a text string (no timing/segments).

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

#### *property* mean_confidence *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[float](https://docs.python.org/3/builtins/functions.html#float)]*

Mean confidence over segments that report one, or `None`.

#### *classmethod* parse(source, `*`, fmt=None)

Read an existing transcript (SRT, WebVTT, TextGrid, word JSON, plain).

`source` is a file path or the transcript text itself; `fmt` overrides
format detection. See [`scribed.readers.read_transcript()`](_autosummary/scribed.readers.html.md#scribed.readers.read_transcript).

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

#### *property* speakers *: [List](https://docs.python.org/3/library/typing.html#typing.List)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]*

Sorted distinct speaker labels across segments (empty if undiarized).

#### *property* srt *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

SRT subtitles built from timed segments (empty string if untimed).

#### *property* vtt *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

WebVTT subtitles built from timed segments (empty string if untimed).

#### with_meta(\*\*kw)

Return a copy with extra metadata merged in (frozen -> copy).

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

#### *property* words *: [List](https://docs.python.org/3/library/typing.html#typing.List)[[Word](_autosummary/scribed.base.html.md#scribed.base.Word)]*

All word-level units, flattened across segments (may be empty).

### *class* scribed.base.Word(text, span=None, confidence=None, speaker=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A single recognized word, with its own [`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan) when available.

#### text

The recognized word.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### span

The word’s time span (ms), if the backend reports word timestamps.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan)]

#### confidence

Recognition confidence in `[0, 1]` (normalized by scribed
from whatever scale the backend used), if available.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]

#### speaker

Speaker label for this word, if diarized at word level.

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### *property* end *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[float](https://docs.python.org/3/builtins/functions.html#float)]*

End time in **float seconds** (convenience), or `None` if untimed.

#### *property* start *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[float](https://docs.python.org/3/builtins/functions.html#float)]*

Start time in **float seconds** (convenience), or `None` if untimed.


# _autosummary/scribed.catalog.html.md

# scribed.catalog

### scribed.catalog *= <Catalog 35 backends | 13 implemented | 19 local, 17 remote>*

`ocracy.kit.ledger.Catalog` bound to scribed’s data.

Loaded lazily from `DEFAULT_LEDGER_PATH` (override via the `path`
argument or the `SCRIBED_LEDGER` environment variable). `filter()`
returns a *new* `Catalog` over the matching subset, so filters compose:

```default
catalog.filter(is_remote=True).filter(pricing_model="free_tier_then_paid")
```

* **Type:**
  scribed’s ledger


# _autosummary/scribed.credentials.html.md

# scribed.credentials

Credential resolution for remote transcription backends.

Remote engines need an API key (or a path to a service-account JSON). Rather than
make each adapter reinvent the lookup, this module centralizes a small, layered
resolver:

1. an explicit value passed by the caller (`api_key=...`),
2. the backend’s declared environment variable(s),
3. (soft) a `.env` file discovered via `python-dotenv` if it is installed,
4. (optional) an interactive prompt, only in a REPL and only if asked.

A backend declares its variable(s) in `BACKEND_CONFIG['api_env_var']` (a string
or list). The well-known providers below give friendly defaults. The design
follows the credential pattern used by the sibling `aix` facade.

### Module Attributes

| [`PROVIDER_ENV_VARS`](_autosummary/scribed.credentials.html.md#scribed.credentials.PROVIDER_ENV_VARS)   | Friendly provider -> canonical env-var name(s) for well-known services.                               |
|----------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------|
| [`CREDENTIAL_GUIDANCE`](_autosummary/scribed.credentials.html.md#scribed.credentials.CREDENTIAL_GUIDANCE) | Where/how to get a key, per provider — powers the dynamic "missing credential" errors AND the README. |

### Functions

| [`resolve_credential`](_autosummary/scribed.credentials.html.md#scribed.credentials.resolve_credential)([provider, api_key, ...])   | Resolve a credential for a remote backend.                               |
|-------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------|
| [`credential_help`](_autosummary/scribed.credentials.html.md#scribed.credentials.credential_help)(provider)                      | A short, link-bearing 'how to get a key' message for `provider` (or ''). |

### Exceptions

| [`MissingCredentialError`](_autosummary/scribed.credentials.html.md#scribed.credentials.MissingCredentialError)   | Raised when a required credential cannot be resolved.   |
|---------------------------------------------------------------------------|---------------------------------------------------------|

### scribed.credentials.CREDENTIAL_GUIDANCE *= {'assemblyai': {'env_var': 'ASSEMBLYAI_API_KEY', 'get_key_url': 'https://www.assemblyai.com/dashboard/signup', 'note': 'Create an account and copy your API key from the dashboard. Universal model with diarization, sentiment, topics; ~$0.0062/min (batch), free tier included.'}, 'aws-transcribe': {'env_var': 'AWS_ACCESS_KEY_ID (plus AWS_SECRET_ACCESS_KEY, AWS_DEFAULT_REGION)', 'get_key_url': 'https://docs.aws.amazon.com/transcribe/latest/dg/getting-started.html', 'note': 'Create AWS credentials (IAM user/role) with Transcribe permissions. Audio must usually be staged in S3 for batch jobs.'}, 'azure-speech': {'env_var': 'AZURE_SPEECH_KEY (plus AZURE_SPEECH_REGION)', 'get_key_url': 'https://learn.microsoft.com/azure/ai-services/speech-service/get-started-speech-to-text', 'note': 'Create a Speech resource in the Azure portal; copy its key and region. Supports batch and real-time, diarization, custom models.'}, 'deepgram': {'env_var': 'DEEPGRAM_API_KEY', 'get_key_url': 'https://console.deepgram.com/signup', 'note': 'Sign up and create an API key in the Deepgram console. Nova-3 is ~$0.0043/min with diarization, streaming, and word timestamps; includes $200 free credit.'}, 'elevenlabs': {'env_var': 'ELEVENLABS_API_KEY', 'get_key_url': 'https://elevenlabs.io/app/settings/api-keys', 'note': 'Create an API key in your ElevenLabs settings. Scribe v1 offers high-accuracy transcription with diarization and word timestamps.'}, 'fireworks': {'env_var': 'FIREWORKS_API_KEY', 'get_key_url': 'https://fireworks.ai/account/api-keys', 'note': 'Create an API key in the Fireworks dashboard; fast Whisper-v3.'}, 'gladia': {'env_var': 'GLADIA_API_KEY', 'get_key_url': 'https://app.gladia.io/', 'note': 'Create an API key in the Gladia dashboard; Whisper-based API.'}, 'google-speech': {'env_var': 'GOOGLE_APPLICATION_CREDENTIALS (or GOOGLE_API_KEY)', 'get_key_url': 'https://cloud.google.com/speech-to-text/docs/before-you-begin', 'note': 'Create a Google Cloud project, enable the Speech-to-Text API, create a service account, download its JSON key, and point GOOGLE_APPLICATION_CREDENTIALS at that file. Chirp models, 125+ langs.'}, 'groq': {'env_var': 'GROQ_API_KEY', 'get_key_url': 'https://console.groq.com/keys', 'note': 'Create an API key in the Groq console. Groq serves whisper-large-v3 and turbo extremely fast and cheap (~$0.02-0.04/hr of audio).'}, 'openai': {'env_var': 'OPENAI_API_KEY', 'get_key_url': 'https://platform.openai.com/api-keys', 'note': 'Create an API key in the OpenAI platform dashboard. Transcription uses whisper-1 / gpt-4o-transcribe at $0.006/min (whisper).'}, 'rev': {'env_var': 'REV_ACCESS_TOKEN', 'get_key_url': 'https://www.rev.ai/access_token', 'note': 'Create an access token in the Rev AI console.'}, 'speechmatics': {'env_var': 'SPEECHMATICS_API_KEY', 'get_key_url': 'https://portal.speechmatics.com/', 'note': 'Create an API key in the Speechmatics portal; batch + real-time.'}}*

Where/how to get a key, per provider — powers the dynamic “missing credential”
errors AND the README. Keep links current; these are user-facing.

### *exception* scribed.credentials.MissingCredentialError

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

Raised when a required credential cannot be resolved.

Its message includes provider-specific, link-bearing guidance on how to
obtain a key (see [`CREDENTIAL_GUIDANCE`](_autosummary/scribed.credentials.html.md#scribed.credentials.CREDENTIAL_GUIDANCE)).

### scribed.credentials.PROVIDER_ENV_VARS *= {'assemblyai': ['ASSEMBLYAI_API_KEY'], 'aws-transcribe': ['AWS_ACCESS_KEY_ID'], 'azure-speech': ['AZURE_SPEECH_KEY'], 'deepgram': ['DEEPGRAM_API_KEY'], 'elevenlabs': ['ELEVENLABS_API_KEY', 'ELEVEN_API_KEY'], 'fireworks': ['FIREWORKS_API_KEY'], 'gladia': ['GLADIA_API_KEY'], 'google-speech': ['GOOGLE_APPLICATION_CREDENTIALS', 'GOOGLE_API_KEY'], 'groq': ['GROQ_API_KEY'], 'openai': ['OPENAI_API_KEY'], 'rev': ['REV_ACCESS_TOKEN'], 'speechmatics': ['SPEECHMATICS_API_KEY']}*

Friendly provider -> canonical env-var name(s) for well-known services.

### scribed.credentials.credential_help(provider)

A short, link-bearing ‘how to get a key’ message for `provider` (or ‘’).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scribed.credentials.resolve_credential(provider=None, `*`, api_key=None, env_var=None, required=True, prompt_if_missing=False)

Resolve a credential for a remote backend.

* **Parameters:**
  * **provider** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – A known provider id (see [`PROVIDER_ENV_VARS`](_autosummary/scribed.credentials.html.md#scribed.credentials.PROVIDER_ENV_VARS)) used to
    infer default env-var names.
  * **api_key** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – An explicit value; if given, it wins and is returned as-is.
  * **env_var** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Sequence`](https://docs.python.org/3/library/typing.html#typing.Sequence)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Extra env-var name(s) to check (checked before provider defaults).
  * **required** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – If True (default), raise [`MissingCredentialError`](_autosummary/scribed.credentials.html.md#scribed.credentials.MissingCredentialError) when
    nothing resolves; if False, return `None`.
  * **prompt_if_missing** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – If True and running interactively, prompt the user
    (via `getpass`) as a last resort.
* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  The resolved secret, or `None` when `required=False` and nothing was
  found.


# _autosummary/scribed.diarize.html.md

# scribed.diarize

Who said what: diarize a recording locally, then put a speaker on every word.

Three steps, each one function, so any of them can be swapped:

```default
>>> import scribed
>>> t = scribed.who_said_what("meeting.m4a", language="fr")
>>> print(scribed.diarize.turns_markdown(t))
- [00:00:01 - 00:00:09] **Speaker A**: Bonjour à tous ...
```

1. [`diarize()`](_autosummary/scribed.diarize.html.md#scribed.diarize.diarize) – *when* does each (anonymous) voice speak: a list of
   [`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn) `(start, end, cluster)`. The default diarizer is pyannote’s
   > speaker-diarization pipeline, run on this machine in an isolated environment that
   > `ps.isolated` builds once under `~/.local/share/scribed/envs/` (so torch never
   > enters your own environment). Any `(wav_path, **options) -> turns` callable can
   > replace it (`diarizer=`).
2. `identify` – *who* is each cluster: `(wav_path, turns) -> {cluster: {"label",
   "confidence", ...}}` for the clusters it can name; the others are `Speaker A`,
   `Speaker B`… in order of first appearance ([`letter_labels()`](_autosummary/scribed.diarize.html.md#scribed.diarize.letter_labels), also the
   default). voxy’s `voiceprints.identifier` names enrolled voices.
3. [`assign_speakers()`](_autosummary/scribed.diarize.html.md#scribed.diarize.assign_speakers) – give each transcribed word the label of the turn it
   overlaps most and cut segments where the speaker changes.

`labels=` names clusters for one transcript only (`{"Speaker B": "Ada"}`): no
voice is stored anywhere for that.

This module never imports voxy (voxy imports scribed). The default pipeline downloads
three models from huggingface.co: pyannote/speaker-diarization-3.1 and
pyannote/segmentation-3.0 (MIT, gated: accept their terms with the account of
`$HF_TOKEN`) and pyannote/wespeaker-voxceleb-resnet34-LM (CC-BY-4.0: credit it if you
redistribute it).

### Module Attributes

| [`DFLT_PYANNOTE_MODEL`](_autosummary/scribed.diarize.html.md#scribed.diarize.DFLT_PYANNOTE_MODEL)       | The pyannote pipeline the default diarizer runs.                                                                                                                                                                    |
|----------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`PYANNOTE_ENVS`](_autosummary/scribed.diarize.html.md#scribed.diarize.PYANNOTE_ENVS)             | `(env name, requirements)`.                                                                                                                                                                                         |
| [`DFLT_DIARIZE_THREADS`](_autosummary/scribed.diarize.html.md#scribed.diarize.DFLT_DIARIZE_THREADS)      | leaves the rest of the machine usable.                                                                                                                                                                              |
| [`DFLT_EMBEDDING_BATCH_SIZE`](_autosummary/scribed.diarize.html.md#scribed.diarize.DFLT_EMBEDDING_BATCH_SIZE) | Chunks embedded per batch (pyannote 3.1's default, 1, takes hours for a meeting on CPU).                                                                                                                            |
| [`DFLT_NEAREST_TURN_S`](_autosummary/scribed.diarize.html.md#scribed.diarize.DFLT_NEAREST_TURN_S)       | A word whose time touches no turn takes the nearest turn within this many seconds.                                                                                                                                  |
| [`DFLT_MERGE_GAP_S`](_autosummary/scribed.diarize.html.md#scribed.diarize.DFLT_MERGE_GAP_S)          | Consecutive segments of one speaker separated by less than this merge into one turn.                                                                                                                                |
| [`DFLT_ABSORB_WORDS`](_autosummary/scribed.diarize.html.md#scribed.diarize.DFLT_ABSORB_WORDS)         | Inside one transcribed segment, a piece of at most this many words and seconds between two pieces of one other speaker is a boundary wobble (word times and turns rarely agree to the word): it joins that speaker. |
| [`CONTINUATION_PREFIXES`](_autosummary/scribed.diarize.html.md#scribed.diarize.CONTINUATION_PREFIXES)     | Word texts that continue the previous word (French elision `j` + `'ai`, `est` + `-ce`): never cut before them, never put a space before them.                                                                       |

### Functions

| [`apply_labels`](_autosummary/scribed.diarize.html.md#scribed.diarize.apply_labels)(identities, labels)                   | Per-transcript names over `identities`: `labels` keys are clusters or current labels.                                             |
|-----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------|
| [`as_turns`](_autosummary/scribed.diarize.html.md#scribed.diarize.as_turns)(rows)                                     | Turns from [`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn) s, `(start, end, cluster)` rows, dicts, or a who-said-what JSON. |
| [`assign_speakers`](_autosummary/scribed.diarize.html.md#scribed.diarize.assign_speakers)(transcript, turns[, ...])          | `transcript` with a speaker on every word, cut into one segment per speaker turn.                                                 |
| [`check_output_path`](_autosummary/scribed.diarize.html.md#scribed.diarize.check_output_path)(out)                             | `out` as a path for [`write_outputs()`](_autosummary/scribed.diarize.html.md#scribed.diarize.write_outputs), refused before any work if unusable.        |
| [`close_diarizers`](_autosummary/scribed.diarize.html.md#scribed.diarize.close_diarizers)()                                  | Stop the diarization workers (free their memory).                                                                                 |
| [`complete_identities`](_autosummary/scribed.diarize.html.md#scribed.diarize.complete_identities)(identities, turns)             | `identities` plus `Speaker A`, `B`.                                                                                               |
| [`data_dir`](_autosummary/scribed.diarize.html.md#scribed.diarize.data_dir)()                                         | scribed's data folder (`$SCRIBED_DATA_DIR`, else `~/.local/share/scribed`).                                                       |
| [`diarize`](_autosummary/scribed.diarize.html.md#scribed.diarize.diarize)(audio, \*[, diarizer, num_speakers, ...])  | When does each voice speak: anonymous [`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn) s of `audio`, locally.                |
| [`first_appearance`](_autosummary/scribed.diarize.html.md#scribed.diarize.first_appearance)(turns)                            | Cluster ids in the order they first speak.                                                                                        |
| [`jsonable`](_autosummary/scribed.diarize.html.md#scribed.diarize.jsonable)(x)                                        | `json.dumps(default=...)`: numpy scalars and arrays, paths, anything else as text.                                                |
| [`letter_labels`](_autosummary/scribed.diarize.html.md#scribed.diarize.letter_labels)(_wav_path, turns)                    | `Speaker A`, `Speaker B`.                                                                                                         |
| [`mono_16k_wav`](_autosummary/scribed.diarize.html.md#scribed.diarize.mono_16k_wav)(audio, \*[, sample_rate])             | A 16 kHz mono 16-bit WAV of `audio` (any input scribed reads): `audio` itself when it already is one, else a temporary copy.      |
| [`pyannote_diarizer`](_autosummary/scribed.diarize.html.md#scribed.diarize.pyannote_diarizer)(\*[, model, requirements, ...])  | The default diarizer: pyannote in an isolated environment (built on first use).                                                   |
| [`resolve_identify`](_autosummary/scribed.diarize.html.md#scribed.diarize.resolve_identify)(ref, \*\*factory_kwargs)          | An `identify` from a `"module:factory"` reference (called with `factory_kwargs`).                                                 |
| [`speaking_time`](_autosummary/scribed.diarize.html.md#scribed.diarize.speaking_time)(turns)                               | Seconds each cluster speaks.                                                                                                      |
| [`turn_for`](_autosummary/scribed.diarize.html.md#scribed.diarize.turn_for)(start, end, turns, \*[, nearest_s])       | The turn overlapping `[start, end]` most, else the nearest within `nearest_s`.                                                    |
| [`turns_json`](_autosummary/scribed.diarize.html.md#scribed.diarize.turns_json)(transcript, \*[, words])                | A dict for `json.dumps(..., default=jsonable)`: identities, turns, one row per turn.                                              |
| [`turns_markdown`](_autosummary/scribed.diarize.html.md#scribed.diarize.turns_markdown)(transcript, \*[, confidence])       | One line per speaker turn: `- [start - end] **Label** (confidence): text`.                                                        |
| [`who_said_what`](_autosummary/scribed.diarize.html.md#scribed.diarize.who_said_what)(audio, \*[, transcript, turns, ...]) | A speaker-labelled transcript of `audio`, made on this machine.                                                                   |
| [`write_outputs`](_autosummary/scribed.diarize.html.md#scribed.diarize.write_outputs)(transcript, out)                     | Write `out` (JSON, [`turns_json()`](_autosummary/scribed.diarize.html.md#scribed.diarize.turns_json)) and the Markdown beside it (`.md`).             |

### Classes

| [`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn)(start, end, cluster)   | One stretch of one (anonymous) voice: seconds, and the diarizer's cluster id.   |
|------------------------------------------------------------------------------|---------------------------------------------------------------------------------|

### scribed.diarize.CONTINUATION_PREFIXES *= ("'", '’', '-')*

Word texts that continue the previous word (French elision `j` + `'ai`,
`est` + `-ce`): never cut before them, never put a space before them.

### scribed.diarize.DFLT_ABSORB_WORDS *= 2*

Inside one transcribed segment, a piece of at most this many words and seconds
between two pieces of one other speaker is a boundary wobble (word times and turns
rarely agree to the word): it joins that speaker. `absorb_words=0` keeps every piece.

### scribed.diarize.DFLT_DIARIZE_THREADS *= 4*

leaves the rest of the machine usable.

* **Type:**
  Torch threads of the diarization worker

### scribed.diarize.DFLT_EMBEDDING_BATCH_SIZE *= 32*

Chunks embedded per batch (pyannote 3.1’s default, 1, takes hours for a meeting on CPU).

### scribed.diarize.DFLT_MERGE_GAP_S *= 1.5*

Consecutive segments of one speaker separated by less than this merge into one turn.

### scribed.diarize.DFLT_NEAREST_TURN_S *= 1.0*

A word whose time touches no turn takes the nearest turn within this many seconds.

### scribed.diarize.DFLT_PYANNOTE_MODEL *= 'pyannote/speaker-diarization-3.1'*

The pyannote pipeline the default diarizer runs.

### scribed.diarize.PYANNOTE_ENVS *= {'pyannote/speaker-diarization-3.1': ('pyannote', ('pyannote.audio==3.3.2', 'torch==2.5.1', 'torchaudio==2.5.1', 'numpy<2', 'soundfile', 'huggingface_hub<1.0')), 'pyannote/speaker-diarization-community-1': ('pyannote4', ('pyannote.audio>=4.0,<5', 'soundfile'))}*

`(env name,
requirements)`. A pipeline not listed here needs `requirements=`.

* **Type:**
  What the isolated environment of a pipeline holds, by pipeline

### *class* scribed.diarize.Turn(start, end, cluster)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One stretch of one (anonymous) voice: seconds, and the diarizer’s cluster id.

### scribed.diarize.apply_labels(identities, labels)

Per-transcript names over `identities`: `labels` keys are clusters or current labels.

A value is a name (the owner’s word: confidence 1.0) or `{"label", "confidence",
...}` (a guess from context, with how sure it is). Nothing is stored anywhere. A
key that names no cluster raises, rather than silently labelling nobody.

```pycon
>>> ids = {"S0": {"label": "Speaker A", "confidence": None}}
>>> apply_labels(ids, {"Speaker A": "Ada"})["S0"]
{'label': 'Ada', 'confidence': 1.0, 'given': True}
>>> apply_labels(ids, {"S0": {"label": "Ada", "confidence": 0.6}})["S0"]
{'label': 'Ada', 'confidence': 0.6, 'given': True}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]

### scribed.diarize.as_turns(rows)

Turns from [`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn) s, `(start, end, cluster)` rows, dicts, or a who-said-what JSON.

```pycon
>>> as_turns([(0, 1.5, "S0"), {"start": 2, "end": 3, "cluster": "S1"}])
[Turn(start=0.0, end=1.5, cluster='S0'), Turn(start=2.0, end=3.0, cluster='S1')]
>>> as_turns({"turns": [[0, 1, "S0"]], "identities": {}})
[Turn(start=0.0, end=1.0, cluster='S0')]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn)]

### scribed.diarize.assign_speakers(transcript, turns, identities=None, `*`, nearest_s=1.0, merge_gap_s=1.5, absorb_words=2, absorb_s=0.6)

`transcript` with a speaker on every word, cut into one segment per speaker turn.

Each timed word takes the cluster of the turn it overlaps most, or the nearest one
within `nearest_s` (a segment without word times is judged whole; an untimed word
and a word continuing the previous one, `'ai` after `j`, go with the word before
it). A word in no turn joins the piece before it (else the one after). Inside one
segment, a piece of at most `absorb_words` words lasting at most `absorb_s`
between two pieces of one other cluster joins them (a whole short segment, a real
“Yes.” even at the start of a segment, is never absorbed). Segments are cut where the cluster changes, and
consecutive pieces of one cluster closer than `merge_gap_s` merge (None: no
merging). `identities` (`{cluster: {"label", "confidence", ...}}`) names the
clusters, completed by [`complete_identities()`](_autosummary/scribed.diarize.html.md#scribed.diarize.complete_identities); each segment’s `meta` keeps
its `cluster` and the identity’s other fields (`speaker_confidence`, `person`…).

```pycon
>>> w = lambda t, s, e: Word(t, TimeSpan.from_seconds(s, e))
>>> seg = Segment("hi there yes", TimeSpan.from_seconds(0, 3),
...               words=(w("hi", 0, .5), w("there", .6, 1.2), w("yes", 2, 2.5)))
>>> t = assign_speakers(Transcript.from_segments([seg]),
...                     [(0, 1.3, "S0"), (1.8, 3, "S1")])
>>> [(s.speaker, s.text) for s in t]
[('Speaker A', 'hi there'), ('Speaker B', 'yes')]
```

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

### scribed.diarize.check_output_path(out)

`out` as a path for [`write_outputs()`](_autosummary/scribed.diarize.html.md#scribed.diarize.write_outputs), refused before any work if unusable.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### scribed.diarize.close_diarizers()

Stop the diarization workers (free their memory).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### scribed.diarize.complete_identities(identities, turns)

`identities` plus `Speaker A`, `B`… for the clusters it does not label.

An identity without a `label` (extra facts about a voice it could not name) keeps
its fields under the letter.

```pycon
>>> complete_identities({"S1": {"label": "Ada", "confidence": 0.9}, "S2": {"seconds": 4}},
...                     [Turn(0, 1, "S0"), Turn(1, 2, "S1"), Turn(2, 3, "S2")])
{'S1': {'label': 'Ada', 'confidence': 0.9}, 'S2': {'seconds': 4, 'label': 'Speaker B', 'confidence': None}, 'S0': {'label': 'Speaker A', 'confidence': None}}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]

### scribed.diarize.data_dir()

scribed’s data folder (`$SCRIBED_DATA_DIR`, else `~/.local/share/scribed`).

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### scribed.diarize.diarize(audio, `*`, diarizer=None, num_speakers=None, min_speakers=None, max_speakers=None, sample_rate=None)

When does each voice speak: anonymous [`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn) s of `audio`, locally.

* **Parameters:**
  * **audio** – A path, URL, bytes or waveform (anything scribed transcribes).
  * **diarizer** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis), [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn)]]]) – `(wav_path, **options) -> turns` (default: [`pyannote_diarizer()`](_autosummary/scribed.diarize.html.md#scribed.diarize.pyannote_diarizer)).
  * **num_speakers** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – Hints, when you know them.
  * **min_speakers** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – Hints, when you know them.
  * **max_speakers** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – Hints, when you know them.
  * **sample_rate** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – The sample rate of a numpy `audio`.
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn)]

### scribed.diarize.first_appearance(turns)

Cluster ids in the order they first speak.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scribed.diarize.jsonable(x)

`json.dumps(default=...)`: numpy scalars and arrays, paths, anything else as text.

### scribed.diarize.letter_labels(\_wav_path, turns)

`Speaker A`, `Speaker B`… by first appearance (the default `identify`).

```pycon
>>> letter_labels(None, [Turn(0, 1, "S1"), Turn(1, 2, "S0"), Turn(2, 3, "S1")])
{'S1': {'label': 'Speaker A', 'confidence': None}, 'S0': {'label': 'Speaker B', 'confidence': None}}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]

### scribed.diarize.mono_16k_wav(audio, `*`, sample_rate=None)

A 16 kHz mono 16-bit WAV of `audio` (any input scribed reads): `audio`
itself when it already is one, else a temporary copy.

`sample_rate` is the rate of a numpy `audio` (required for one: guessing it
would shift every time).

* **Return type:**
  [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scribed.diarize.pyannote_diarizer(`*`, model='pyannote/speaker-diarization-3.1', requirements=None, device=None, threads=4, embedding_batch_size=32, segmentation_batch_size=32, env_dir=None)

The default diarizer: pyannote in an isolated environment (built on first use).

`model` is a pyannote pipeline; the ones in [`PYANNOTE_ENVS`](_autosummary/scribed.diarize.html.md#scribed.diarize.PYANNOTE_ENVS) (3.1, and
community-1 with pyannote 4) know their environment, any other needs
`requirements=`. `device` None takes the fastest one there is (`cuda`, then
`mps`: about five times faster than `cpu` on Apple Silicon). Returns
`(wav_path, *, num_speakers=None, min_speakers=None, max_speakers=None) ->
list[Turn]`. The worker process stays up between calls (the model loads once);
[`close_diarizers()`](_autosummary/scribed.diarize.html.md#scribed.diarize.close_diarizers) stops it. The Hugging Face token (`$HF_TOKEN`) is read
from the environment each time the process starts.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis), [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn)]]

### scribed.diarize.resolve_identify(ref, \*\*factory_kwargs)

An `identify` from a `"module:factory"` reference (called with `factory_kwargs`).

Lets a command line name an identifier that lives in another package without this
one importing it: `"voxy.voiceprints:identifier"`. A callable is returned as is.

```pycon
>>> resolve_identify("scribed.diarize:complete_identities.__call__") is not None
Traceback (most recent call last):
  ...
TypeError: complete_identities() missing 2 required positional arguments: 'identities' and 'turns'
```

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn)]], [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]]]

### scribed.diarize.speaking_time(turns)

Seconds each cluster speaks.

```pycon
>>> speaking_time([Turn(0, 2, "a"), Turn(3, 4, "b"), Turn(5, 6, "a")])
{'a': 3.0, 'b': 1.0}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`float`](https://docs.python.org/3/builtins/functions.html#float)]

### scribed.diarize.turn_for(start, end, turns, `*`, nearest_s=1.0)

The turn overlapping `[start, end]` most, else the nearest within `nearest_s`.

Times are in seconds. None when no turn overlaps the span or is that near.

```pycon
>>> ts = [Turn(0, 10, "A"), Turn(11.5, 11.6, "B")]
>>> turn_for(10.3, 10.4, ts).cluster, turn_for(5, 5, ts).cluster
('A', 'A')
>>> turn_for(20, 21, ts) is None and turn_for(0, 1, []) is None
True
```

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn)]

### scribed.diarize.turns_json(transcript, `*`, words=False)

A dict for `json.dumps(..., default=jsonable)`: identities, turns, one row per turn.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### scribed.diarize.turns_markdown(transcript, `*`, confidence=True)

One line per speaker turn: `- [start - end] **Label** (confidence): text`.

```pycon
>>> seg = Segment("Hi.", TimeSpan.from_seconds(1, 2), speaker="Ada",
...               meta={"speaker_confidence": 0.81})
>>> turns_markdown(Transcript.from_segments([seg]))
'- [00:00:01 - 00:00:02] **Ada** (0.81): Hi.'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scribed.diarize.who_said_what(audio, `*`, transcript=None, turns=None, diarizer=None, identify=None, labels=None, num_speakers=None, min_speakers=None, max_speakers=None, sample_rate=None, assign_options=None, \*\*transcribe_options)

A speaker-labelled transcript of `audio`, made on this machine.

* **Parameters:**
  * **audio** – The recording (path, URL, bytes, waveform).
  * **transcript** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`PathLike`](https://docs.python.org/3/library/os.html#os.PathLike), [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – An existing transcript of it (a `Transcript` or a file
    `Transcript.parse()` reads, ideally with word times); default: transcribe
    with `scribed.transcribe(audio, word_timestamps=True, **transcribe_options)`.
  * **turns** – Existing diarization turns, or a who-said-what JSON (skip [`diarize()`](_autosummary/scribed.diarize.html.md#scribed.diarize.diarize)).
  * **diarizer** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis), [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn)]]]) – See [`diarize()`](_autosummary/scribed.diarize.html.md#scribed.diarize.diarize).
  * **identify** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Turn`](_autosummary/scribed.diarize.html.md#scribed.diarize.Turn)]], [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]]]) – `(wav_path, turns) -> {cluster: {"label", "confidence", ...}}` for
    the clusters it names (the rest get letters); voxy’s
    `voiceprints.identifier()` matches enrolled voice prints.
  * **labels** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]]]) – Names for this transcript only, by cluster or label
    (`{"Speaker B": "Ada"}`, or `{"S1": {"label": "Ada", "confidence": 0.6}}`).
  * **sample_rate** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – The sample rate of a numpy `audio`.
  * **assign_options** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]) – Keyword arguments of [`assign_speakers()`](_autosummary/scribed.diarize.html.md#scribed.diarize.assign_speakers).
* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

### scribed.diarize.write_outputs(transcript, out)

Write `out` (JSON, [`turns_json()`](_autosummary/scribed.diarize.html.md#scribed.diarize.turns_json)) and the Markdown beside it (`.md`).

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]


# _autosummary/scribed.make_backend.html.md

# scribed.make_backend

Abstraction tools for *building* transcription facades.

Writing a new backend should be mostly declarative. This module supplies the
reusable machinery so an adapter is just “call the engine, return normalized
segments”:

- [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter) — subclass it and implement
  `_transcribe()`; kwarg translation (via the
  > backend’s `param_map`) is handled for you.
- [`make_segment()`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.make_segment) / [`make_word()`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.make_word) / [`normalize_confidence()`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.normalize_confidence) — build
  normalized [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment) / [`Word`](_autosummary/scribed.base.html.md#scribed.base.Word) from
  whatever shape the engine returned, including confidence-scale normalization.
- [`scaffold_backend()`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.scaffold_backend) — generate a new `scribed/backends/<id>/` package
  from the template, pre-filled from the ledger entry. This is the one-command
  way to start a facade for any backend in the catalog.
- [`make_test_audio()`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.make_test_audio) / [`validate_adapter()`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.validate_adapter) — smoke-test an adapter end
  to end so you know a new facade actually wires up and returns the right type.

These are the “abstraction tools and skills that know the process” — the
companion `SKILL.md` walks an agent (or human) through using them.

### Functions

| [`make_segment`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.make_segment)(text, \*[, start, end, ...])          | Build a normalized [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment).   |
|-----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------|
| [`make_word`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.make_word)(text, \*[, start, end, confidence, ...]) | Build a normalized [`Word`](_autosummary/scribed.base.html.md#scribed.base.Word).         |
| [`normalize_confidence`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.normalize_confidence)(value, \*[, scale])           | Normalize a raw confidence to `[0, 1]` (dividing by `scale`).                                       |
| [`scaffold_backend`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.scaffold_backend)(backend_id, \*[, dest, ...])      | Create a new `scribed/backends/<id>/` package from the template.                                    |
| [`make_test_audio`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.make_test_audio)(\*[, duration, sample_rate, freq]) | Return WAV `bytes` of a short sine tone (needs numpy + soundfile).                                  |
| [`validate_adapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.validate_adapter)(backend_id, \*[, audio, ...])     | Smoke-test a backend adapter end to end, returning a report dict.                                   |

### Classes

| [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)(config)   | Optional base class for backend adapters.   |
|-----------------------------------------------------------------------------------|---------------------------------------------|

### *class* scribed.make_backend.BaseTranscriberAdapter(config)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Optional base class for backend adapters.

Stores the config, builds a kwarg translator from `config['param_map']`,
and implements `transcribe` as: translate normalized kwargs -> native
kwargs -> `_transcribe()`. Subclasses implement `_transcribe()` and
return a [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript).

Adapters are not *required* to subclass this — the registry only needs an
`Adapter` class with a `transcribe(audio, **kwargs)` method — but doing
so removes the boilerplate.

#### accepts_api_key *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

`True` in a backend that resolves its key through [`credential()`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter.credential), so
it can be handed one (see `ServiceHandle.with_api_key`).

#### can_fetch_url(url)

Can the service fetch `url` itself? (capability `remote_fetch`, and a
public address: one only this machine can reach is downloaded here instead).

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### credential()

This backend’s API key: `config['api_key']`, else the environment.

`config['api_key']` (set via [`with_config()`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter.with_config) /
`services.<id>.with_api_key(key)`, or by a host registering the backend
with a key) wins, so a host that keeps keys out of its environment can
still use the backend. See
[`scribed.credentials.resolve_credential()`](_autosummary/scribed.credentials.html.md#scribed.credentials.resolve_credential) for the rest of the chain.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### natively_streams *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

Override to `True` in a backend that talks a live protocol (WebSocket /
streaming recognizer) and implements `_stream_native()`. When `False`
(the default), live transcription is synthesized from batch `transcribe`.

#### transcribe(audio, `*`, remote_fetch=True, \*\*kwargs)

Transcribe `audio`; kwargs are translated to the engine’s own.

A numpy waveform is taken to be at 16 kHz; pass `sample_rate=` when it is
not. The engine is then given a WAV that carries the rate. One whose
`param_map` declares `sample_rate`, or that has none, gets the array and
the rate as they are.

An `http(s)` address given to a backend that can fetch it itself (capability
`remote_fetch`) is handed to the service as is: nothing is downloaded here.
Pass `remote_fetch=False` to download it first (an address the service
cannot reach, such as a private one); backends without the capability
always download first.

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)

#### *async* transcribe_live(source, `*`, vad=None, \*\*kwargs)

Stream [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)s from a live `AudioSource`.

Native-streaming backends set [`natively_streams`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter.natively_streams) and override
`_stream_native()`; everyone else streams for free here via the
VAD-segmented batch fallback. `kwargs` flow to the per-utterance
`transcribe` (e.g. `language=`).

#### with_config(\*\*overrides)

A new adapter (own client, own state) whose config has `overrides`.

The shared registry adapter and its config are never touched, so a secret
in `overrides` stays with whoever holds the returned adapter.

* **Return type:**
  [`BaseTranscriberAdapter`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.BaseTranscriberAdapter)

### scribed.make_backend.make_segment(text, `*`, start=None, end=None, confidence=None, conf_scale=1.0, speaker=None, language=None, words=None, \*\*meta)

Build a normalized [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment).

`start`/`end` are **seconds** (converted to the millisecond
[`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan) internally). `confidence` is normalized to
`[0, 1]` via `conf_scale` (e.g. `conf_scale=100` for percent-scale
engines). Without either time, the segment spans its timed `words`.

* **Return type:**
  [`Segment`](_autosummary/scribed.base.html.md#scribed.base.Segment)

### scribed.make_backend.make_test_audio(`*`, duration=1.0, sample_rate=16000, freq=440.0)

Return WAV `bytes` of a short sine tone (needs numpy + soundfile).

A tone carries no speech, so it is a *wiring* smoke test: it proves an
adapter accepts audio, runs, and returns a [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)
of the right shape. To check actual recognition, pass a real speech clip to
[`validate_adapter()`](_autosummary/scribed.make_backend.html.md#scribed.make_backend.validate_adapter) via `audio=` together with `expect_text=`.

* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)

### scribed.make_backend.make_word(text, `*`, start=None, end=None, confidence=None, conf_scale=1.0, speaker=None)

Build a normalized [`Word`](_autosummary/scribed.base.html.md#scribed.base.Word).

`start`/`end` are **seconds** (converted to the millisecond
[`TimeSpan`](_autosummary/scribed.base.html.md#scribed.base.TimeSpan) internally). `confidence` is normalized to
`[0, 1]` via `conf_scale`.

* **Return type:**
  [`Word`](_autosummary/scribed.base.html.md#scribed.base.Word)

### scribed.make_backend.normalize_confidence(value, `*`, scale=1.0)

Normalize a raw confidence to `[0, 1]` (dividing by `scale`).

`None` passes through. Use `scale=100` for engines that report `0..100`.
Engines that report a log-probability should convert before calling this.

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]

### scribed.make_backend.scaffold_backend(backend_id, `*`, dest=None, overwrite=False, ledger=None, extra_overrides=None)

Create a new `scribed/backends/<id>/` package from the template.

Pre-fills `config.py` from the backend’s ledger entry (if any) so you only
have to flesh out `param_map` and implement `adapter.py`’s
`_transcribe`.

* **Parameters:**
  * **backend_id** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The ledger id (e.g. `"deepgram"`, `"faster-whisper"`).
    The on-disk module name uses underscores; the config `id` keeps the
    id verbatim.
  * **dest** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Target directory (defaults to `scribed/backends/<id_underscored>`).
  * **overwrite** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Allow writing into an existing non-empty directory.
  * **ledger** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – A [`Catalog`](_autosummary/scribed.html.md#scribed.Catalog) to read the record from
    (defaults to the shipped catalog).
  * **extra_overrides** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]) – Extra config-key overrides applied on top of the record.
* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)
* **Returns:**
  The path to the created backend package.

### scribed.make_backend.validate_adapter(backend_id, `*`, audio=None, expect_text=None)

Smoke-test a backend adapter end to end, returning a report dict.

Loads the adapter (reporting unavailability instead of raising), runs
`transcribe` on a generated tone (or supplied `audio`), and checks the
contract: a [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript) came back. Never raises on a
*recognition* mismatch — it returns what happened so callers can decide.

With a tone (no `audio`), `ok` means “ran and returned a Transcript”.
With `expect_text`, `ok` additionally requires the substring to appear.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/scribed.readers.html.md

# scribed.readers

Read a transcript back into a [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript).

scribed writes subtitles (`Transcript.srt` / `.vtt`); this module is the
reading direction, for a transcript that already exists: an SRT or WebVTT from a
recording session, a Praat TextGrid from an aligner, a word-timed JSON from an
earlier ASR run, or plain `speaker: text` lines (untimed):

```default
t = scribed.read_transcript("take1.srt")      # or Transcript.parse(...)
for seg in t:
    print(seg.speaker, seg.start, seg.end, seg.words)
```

The format is detected by file suffix, then by content; pass `fmt` to force one
of [`FORMATS`](_autosummary/scribed.readers.html.md#scribed.readers.FORMATS). A parsed transcript carries `backend="file:<fmt>"` so
downstream code can tell it from an ASR result. No dependencies.

```pycon
>>> t = read_transcript("1\n00:00:01,000 --> 00:00:02,500\n[carl] Hello there.\n")
>>> [(s.speaker, s.text, s.start, s.end) for s in t], t.backend
([('carl', 'Hello there.', 1.0, 2.5)], 'file:srt')
```

### Module Attributes

| [`FORMATS`](_autosummary/scribed.readers.html.md#scribed.readers.FORMATS)   | The transcript formats read here, in detection order.   |
|------------------------------------------------------------|---------------------------------------------------------|

### Functions

| [`detect_format`](_autosummary/scribed.readers.html.md#scribed.readers.detect_format)(text, \*[, suffix])   | Which of [`FORMATS`](_autosummary/scribed.readers.html.md#scribed.readers.FORMATS) `text` is: by file suffix first, then by content.   |
|--------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------|
| [`parse_timestamp`](_autosummary/scribed.readers.html.md#scribed.readers.parse_timestamp)(value)              | `HH:MM:SS,mmm` / `MM:SS.mmm` / plain seconds -> seconds.                                                              |
| [`read_transcript`](_autosummary/scribed.readers.html.md#scribed.readers.read_transcript)(source, \*[, fmt])  | Read `source` (a path to a transcript file, or the transcript text itself).                                           |

### scribed.readers.FORMATS *: [Tuple](https://docs.python.org/3/library/typing.html#typing.Tuple)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), ...]* *= ('vtt', 'textgrid', 'json', 'srt', 'plain')*

The transcript formats read here, in detection order.

### scribed.readers.detect_format(text, `*`, suffix='')

Which of [`FORMATS`](_autosummary/scribed.readers.html.md#scribed.readers.FORMATS) `text` is: by file suffix first, then by content.

```pycon
>>> detect_format("WEBVTT\n\n00:01.000 --> 00:02.000\nhi")
'vtt'
>>> detect_format("1\n00:00:01,000 --> 00:00:02,000\nhi"), detect_format("hi there")
('srt', 'plain')
>>> detect_format('{"segments": []}'), detect_format("", suffix=".TextGrid")
('json', 'textgrid')
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scribed.readers.parse_timestamp(value)

`HH:MM:SS,mmm` / `MM:SS.mmm` / plain seconds -> seconds.

```pycon
>>> parse_timestamp("00:01:02,500"), parse_timestamp("01:02.5"), parse_timestamp("7.25")
(62.5, 62.5, 7.25)
```

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### scribed.readers.read_transcript(source, `*`, fmt=None)

Read `source` (a path to a transcript file, or the transcript text itself).

A path object, or one line that ends like a transcript file’s name
(`take1.srt`), must name a file that exists: `FileNotFoundError` otherwise.

`fmt` (one of [`FORMATS`](_autosummary/scribed.readers.html.md#scribed.readers.FORMATS)) overrides detection. The result’s `backend`
is `"file:<fmt>"`.

```pycon
>>> t = read_transcript("carl: Hello.\nned: Hi.")
>>> t.speakers, t.backend, t.segments[0].span
(['carl', 'ned'], 'file:plain', None)
```

* **Return type:**
  [`Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript)


# _autosummary/scribed.registry.html.md

# scribed.registry

Backend discovery, registration, and lazy loading.

An *implemented* backend is a subpackage of [`scribed.backends`](_autosummary/scribed.backends.html.md#module-scribed.backends) that ships
two things:

- `config.py` defining a `BACKEND_CONFIG` dict (id, pip_install, capabilities,
  `param_map`, …), and
- `adapter.py` defining an `Adapter` class whose `transcribe(audio, **kwargs)`
  returns a [`scribed.base.Transcript`](_autosummary/scribed.base.html.md#scribed.base.Transcript).

This registry scans for those at first use, loads each adapter *lazily* (so
importing scribed never imports heavy engine SDKs), and raises a friendly
`pip install` error if a backend’s dependency is missing. Third parties can
register their own backends at runtime via [`register_backend()`](_autosummary/scribed.registry.html.md#scribed.registry.register_backend).

The design mirrors the sibling `ocracy` facade, adapted for ASR: the primary
capability is `"transcribe"` (audio -> text+timing), with optional extra
capabilities (`"diarize"`, `"stream"`, `"translate"`, …) declared per
backend. `"whisper_sized_model"` marks backends whose
`model` accepts a bare Whisper size (`small`, `large-v3`), so consumers can
derive that set with `list_backends("whisper_sized_model")` rather than hardcode it.

### Module Attributes

| [`PRIMARY_CAPABILITY`](_autosummary/scribed.registry.html.md#scribed.registry.PRIMARY_CAPABILITY)   | The capability every general ASR backend provides.   |
|-----------------------------------------------------------------------|------------------------------------------------------|

### Functions

| [`backend_capabilities`](_autosummary/scribed.registry.html.md#scribed.registry.backend_capabilities)(backend_id[, model])       | Capabilities of `backend_id`, narrowed to `model` when one is given.      |
|--------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| [`clear_registry`](_autosummary/scribed.registry.html.md#scribed.registry.clear_registry)()                                | Clear all registered backends (useful for tests).                         |
| [`get_backend`](_autosummary/scribed.registry.html.md#scribed.registry.get_backend)(backend_id)                         | Config + lazily-loaded adapter for a backend (raises on missing deps).    |
| [`get_config`](_autosummary/scribed.registry.html.md#scribed.registry.get_config)(backend_id)                          | A backend's `BACKEND_CONFIG` without loading its adapter.                 |
| [`get_default_backend`](_autosummary/scribed.registry.html.md#scribed.registry.get_default_backend)([capability, ...])          | Pick a sensible default backend id for a capability.                      |
| [`has_capability`](_autosummary/scribed.registry.html.md#scribed.registry.has_capability)(backend_id, capability[, model]) | Does `backend_id` (running `model`, if given) have `capability`?          |
| [`is_local`](_autosummary/scribed.registry.html.md#scribed.registry.is_local)(backend_id)                            | Does `backend_id` run entirely on this machine (never uploads audio)?     |
| [`list_backends`](_autosummary/scribed.registry.html.md#scribed.registry.list_backends)([capability, model])              | Sorted ids of implemented backends, optionally filtered by capability.    |
| [`register_backend`](_autosummary/scribed.registry.html.md#scribed.registry.register_backend)(backend_id, config[, adapter]) | Register a backend at runtime (for third-party plugins).                  |
| [`sdk_problem`](_autosummary/scribed.registry.html.md#scribed.registry.sdk_problem)(backend_id)                         | Why the installed SDK does not suit `backend_id`, or `None` when it does. |

### scribed.registry.PRIMARY_CAPABILITY *= 'transcribe'*

The capability every general ASR backend provides.

### scribed.registry.backend_capabilities(backend_id, model=None)

Capabilities of `backend_id`, narrowed to `model` when one is given.

A config may declare per-model overrides, keys being model names or
`fnmatch` globs:

```default
"capabilities_by_model": {"gpt-4o*": {"remove": ["word_timestamps"]}}
```

`"add"` works the same way. Without `model` (or without a matching key)
this is the backend-wide `capabilities` list.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scribed.registry.clear_registry()

Clear all registered backends (useful for tests).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### scribed.registry.get_backend(backend_id)

Config + lazily-loaded adapter for a backend (raises on missing deps).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### scribed.registry.get_config(backend_id)

A backend’s `BACKEND_CONFIG` without loading its adapter.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### scribed.registry.get_default_backend(capability='transcribe', `*`, require_available=True, allow_remote=False)

Pick a sensible default backend id for a capability.

Strategy (ASR-tuned): prefer a backend explicitly flagged `default_for` the
capability *and* whose dependency is importable; then any importable backend
for the capability; then — if `require_available` is False or nothing is
installed — the first registered candidate (using it will raise a helpful
install error).

Only **local** backends (`is_local`) are ever chosen implicitly, so a default
call never uploads audio to a third party. Pass `allow_remote=True` to let
remote services be chosen too, after every local candidate.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scribed.registry.has_capability(backend_id, capability, model=None)

Does `backend_id` (running `model`, if given) have `capability`?

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scribed.registry.is_local(backend_id)

Does `backend_id` run entirely on this machine (never uploads audio)?

A config lacking `is_local` (e.g. a third-party plugin that does not say) or
flagged `is_remote` counts as *not* local: the safe reading.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scribed.registry.list_backends(capability=None, `*`, model=None)

Sorted ids of implemented backends, optionally filtered by capability.

A backend matches `capability` if it appears in the backend’s
`capabilities` list (the primary `"transcribe"` is implied for all).
With `model`, per-model overrides (`capabilities_by_model`) apply, so
`list_backends("word_timestamps", model="gpt-4o-transcribe")` omits
`openai`.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scribed.registry.register_backend(backend_id, config, adapter=None)

Register a backend at runtime (for third-party plugins).

* **Parameters:**
  * **backend_id** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Unique identifier.
  * **config** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)) – `BACKEND_CONFIG`-shaped dict (needs at least `name`). Set
    `is_local: True` for a backend that never uploads audio: without it
    the backend is never chosen as an implicit default.
  * **adapter** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – Optional pre-instantiated adapter; else loaded lazily from
    `config['module_path']` when first used.
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### scribed.registry.sdk_problem(backend_id)

Why the installed SDK does not suit `backend_id`, or `None` when it does.

A backend whose config states `sdk_requirement` (a requirement string such as
`groq>=0.20.0`) needs an installed distribution in that range: an older SDK
lacks parameters the adapter sends, and would otherwise be reported as ready
and fail on a missing keyword. (A test keeps these equal to the extras in
`pyproject.toml`.) A distribution that cannot be read counts as fine. Cached:
reading metadata is slow.

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]


# _autosummary/scribed.status.html.md

# scribed.status

Backend readiness status — four nested levels, info dicts, and a Markdown table.

scribed describes far more ASR engines than any one machine has ready to run, so
it helps to know, at a glance, where each one stands. Four **nested** levels:

1. **all** — every engine in the ledger (`scribed/data/backends.json`).
2. **implemented** — scribed ships a working facade for it (`⊆ all`).
3. **set_up** — ready to run *here, now*: the engine/client library is importable
   and, for a remote backend, its credential env var is present (`⊆ implemented`).
4. **tested** — actually produced a transcript from a tone clip on this machine
   (`⊆ set_up`).

`all ⊇ implemented ⊇ set_up ⊇ tested`.

API:

- [`backend_ids()`](_autosummary/scribed.status.html.md#scribed.status.backend_ids) — the id list at a level.
- [`backend_info()`](_autosummary/scribed.status.html.md#scribed.status.backend_info) — `{id: {...all ledger fields..., implemented, set_up, tested}}`.
- [`status_table()`](_autosummary/scribed.status.html.md#scribed.status.status_table) — an aligned Markdown table (also readable as plain text).
- [`names_with_sites()`](_autosummary/scribed.status.html.md#scribed.status.names_with_sites) — `"Name (website), ..."` for a set of ids.

#### NOTE
computing **tested** runs real transcription — for *remote* backends that
means a real (possibly billed) API call. Use the `run_tests` argument to
control exactly which backends get called.

### Functions

| [`is_set_up`](_autosummary/scribed.status.html.md#scribed.status.is_set_up)(backend_id)                      | Ready to run here & now.                                                              |
|---------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| [`is_tested`](_autosummary/scribed.status.html.md#scribed.status.is_tested)(backend_id, \*[, audio])         | Actually run transcription on `audio` (a generated tone if None); True iff it worked. |
| [`backend_ids`](_autosummary/scribed.status.html.md#scribed.status.backend_ids)([level, info, test_audio])     | Sorted backend ids at a readiness `level` (one of `LEVELS`).                          |
| [`backend_info`](_autosummary/scribed.status.html.md#scribed.status.backend_info)([ids, run_tests, test_audio]) | Per-backend status: every ledger field plus `implemented`/`set_up`/`tested`.          |
| [`status_table`](_autosummary/scribed.status.html.md#scribed.status.status_table)([ids, info, columns, ...])    | Render an aligned Markdown table of backend status (also plain-text readable).        |
| [`names_with_sites`](_autosummary/scribed.status.html.md#scribed.status.names_with_sites)(ids, \*[, info])          | `"Name (website), Name2 (website2), ..."` for `ids` (name, not id).                   |

### scribed.status.backend_ids(level='all', `*`, info=None, test_audio=None)

Sorted backend ids at a readiness `level` (one of `LEVELS`).

Pass a precomputed `info` (from [`backend_info()`](_autosummary/scribed.status.html.md#scribed.status.backend_info)) to avoid recomputation
— important for `"tested"`, which otherwise re-runs transcription.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scribed.status.backend_info(ids=None, `*`, run_tests=False, test_audio=None)

Per-backend status: every ledger field plus `implemented`/`set_up`/`tested`.

* **Parameters:**
  * **ids** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Iterable`](https://docs.python.org/3/library/typing.html#typing.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]) – Which backends (default: every ledger id).
  * **run_tests** – Which set-up backends to actually transcription-test. `True` =
    all set-up (real API calls for remotes!); `False` = none (`tested`
    is `None`); or an iterable of ids to limit testing to those.
  * **test_audio** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – Audio to test with (default: a generated tone, shared across all).
* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]
* **Returns:**
  `{id: {..., "name", "website", "implemented", "set_up", "tested"}}` where
  `tested` is `True`/`False`/`None` (None = not attempted).

### scribed.status.is_set_up(backend_id)

Ready to run here & now.

Requires the engine/client to be importable (local *and* remote), and — for a
remote backend — its (primary) credential env var to resolve. So a remote
whose key is set but whose client library isn’t installed is *not* set up
(it couldn’t actually run). Returns False for ledger-only backends.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scribed.status.is_tested(backend_id, `*`, audio=None)

Actually run transcription on `audio` (a generated tone if None); True iff it worked.

For remote backends this performs a real API call. Returns False if the
backend isn’t set up or the run fails.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scribed.status.names_with_sites(ids, `*`, info=None)

`"Name (website), Name2 (website2), ..."` for `ids` (name, not id).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scribed.status.status_table(ids=None, `*`, info=None, columns=None, run_tests=False, test_audio=None)

Render an aligned Markdown table of backend status (also plain-text readable).

Rows are ordered tested → set-up → implemented → listed, then by name, so the
“live” backends float to the top. Pass a precomputed `info` to avoid re-running
tests; otherwise `run_tests` controls which set-up backends get tested.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/scribed.textgrid.html.md

# scribed.textgrid

Praat TextGrid interval tiers, in and out: the one home for the format.

A TextGrid holds named *interval tiers*: `{name: [(start, end, label), ...]}` in
seconds. [`read_tiers()`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.read_tiers) reads them from the long or the short text form (point
tiers are skipped); [`write_tiers()`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.write_tiers) writes the long form, padding the gaps with
empty intervals (Praat requires a tier to cover its whole span); [`trim_overlaps()`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.trim_overlaps)
makes intervals that overlap (speakers talking over each other) writable. What to *do* with tiers (which
one holds the words, speaker prefixes, phone tiers) is the caller’s business:
[`scribed.readers`](_autosummary/scribed.readers.html.md#module-scribed.readers) turns them into a transcript, and `Transcript.as_textgrid`
writes one.

The tier *conventions* the fleet’s readers share live here too, so they cannot drift
apart: which tier names hold lines, words and phones ([`LINE_TIERS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.LINE_TIERS),
[`WORD_TIERS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.WORD_TIERS), [`PHONE_TIERS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.PHONE_TIERS)), MFA’s `"<speaker> - <tier>"` names
([`speaker_and_tier()`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.speaker_and_tier)), the tier that names each line’s speaker
([`SPEAKER_TIERS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.SPEAKER_TIERS)), and which labels are speech rather than silence or a marker
([`is_speech()`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.is_speech)).

```pycon
>>> grid = write_tiers({"take": [(0.5, 1.2, 'say "hi"')]}, xmax=2.0)
>>> read_tiers(grid)
{'take': [(0.0, 0.5, ''), (0.5, 1.2, 'say "hi"'), (1.2, 2.0, '')]}
```

### Module Attributes

| [`Interval`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.Interval)        | `(start, end, label)`, in seconds.                                                                                                              |
|------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------|
| [`Tiers`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.Tiers)           | `{tier name: intervals}`.                                                                                                                       |
| [`TIME_DECIMALS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.TIME_DECIMALS)   | the reader takes no exponent).                                                                                                                  |
| [`LINE_TIERS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.LINE_TIERS)      | Tier names whose intervals are the LINES (one segment each), by preference.                                                                     |
| [`WORD_TIERS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.WORD_TIERS)      | Tier names whose intervals are the WORDS, by preference.                                                                                        |
| [`PHONE_TIERS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.PHONE_TIERS)     | `MAU`).                                                                                                                                         |
| [`SPEAKER_TIERS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.SPEAKER_TIERS)   | none).                                                                                                                                          |
| [`KNOWN_TIERS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.KNOWN_TIERS)     | Every tier name a `"<speaker> - <tier>"` name may end with (lower case), so a tier called `"notes - draft"` is not a speaker's.                 |
| [`SPEAKER_SEP`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.SPEAKER_SEP)     | MFA's separator between a speaker and its tier's name (`"carl - words"`).                                                                       |
| [`SILENCE_LABELS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.SILENCE_LABELS)  | Labels that are silence or an unknown word, not speech (compared lower case): MFA's `sil`, `sp` and `spn`, Gentle's `oov`, and the empty label. |
| [`MARKER_BRACKETS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.MARKER_BRACKETS) | A label wrapped in one of these pairs is a marker, not speech (`<unk>`, WebMAUS's `<p:>`, `[noise]`, `+breath+`).                               |

### Functions

| [`read_tiers`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.read_tiers)(text)             | `{tier name: [(start, end, label), ...]}` for every interval tier (long or short form).                                                                                                                                 |
|-------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`write_tiers`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.write_tiers)(tiers, \*, xmax) | A long-form TextGrid of interval `tiers` spanning `0..xmax`.                                                                                                                                                            |
| [`trim_overlaps`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.trim_overlaps)(intervals)     | `intervals` sorted, each ending no later than the next begins.                                                                                                                                                          |
| [`is_speech`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.is_speech)(label)             | Whether an interval label is speech, not silence ([`SILENCE_LABELS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.SILENCE_LABELS), any case) or a marker (wrapped in [`MARKER_BRACKETS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.MARKER_BRACKETS)). |
| [`speaker_and_tier`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.speaker_and_tier)(name)       | MFA's `"<speaker> - words"` -> `("<speaker>", "words")`.                                                                                                                                                                |
| [`tier_named`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.tier_named)(tiers, names)     | The name of the tier in `tiers` called one of `names` (any case, a speaker's prefix aside), by the order of `names`; None if there is none.                                                                             |

### scribed.textgrid.Interval

`(start, end, label)`, in seconds.

alias of `Tuple`[[`float`](https://docs.python.org/3/builtins/functions.html#float), [`float`](https://docs.python.org/3/builtins/functions.html#float), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scribed.textgrid.KNOWN_TIERS *= frozenset({'line', 'lines', 'mau', 'ortho', 'orthography', 'phone', 'phoneme', 'phonemes', 'phones', 'segments', 'sentence', 'sentences', 'utterance', 'utterances', 'word', 'words'})*

Every tier name a `"<speaker> - <tier>"` name may end with (lower case), so a
tier called `"notes - draft"` is not a speaker’s.

### scribed.textgrid.LINE_TIERS *: [Tuple](https://docs.python.org/3/library/typing.html#typing.Tuple)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), ...]* *= ('utterances', 'utterance', 'lines', 'line', 'sentences', 'sentence', 'segments')*

Tier names whose intervals are the LINES (one segment each), by preference.

### scribed.textgrid.MARKER_BRACKETS *: [Tuple](https://docs.python.org/3/library/typing.html#typing.Tuple)[[Tuple](https://docs.python.org/3/library/typing.html#typing.Tuple)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [str](https://docs.python.org/3/builtins/stdtypes.html#str)], ...]* *= (('<', '>'), ('[', ']'), ('+', '+'))*

A label wrapped in one of these pairs is a marker, not speech (`<unk>`,
WebMAUS’s `<p:>`, `[noise]`, `+breath+`).

### scribed.textgrid.PHONE_TIERS *: [Tuple](https://docs.python.org/3/library/typing.html#typing.Tuple)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), ...]* *= ('phones', 'phone', 'phonemes', 'phoneme', 'mau')*

`MAU`).

* **Type:**
  Tier names a forced aligner gives its phones (MFA
* **Type:**
  `phones`; WebMAUS

### scribed.textgrid.SILENCE_LABELS *= frozenset({'', 'oov', 'sil', 'sp', 'spn'})*

Labels that are silence or an unknown word, not speech (compared lower case):
MFA’s `sil`, `sp` and `spn`, Gentle’s `oov`, and the empty label.

### scribed.textgrid.SPEAKER_SEP *= ' - '*

MFA’s separator between a speaker and its tier’s name (`"carl - words"`).

### scribed.textgrid.SPEAKER_TIERS *: [Tuple](https://docs.python.org/3/library/typing.html#typing.Tuple)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), ...]* *= ('speakers', 'speaker')*

none).
Written beside a lines tier when a `speaker: text` prefix would be ambiguous.

* **Type:**
  Tier names whose intervals name the speaker of the line they cover (empty

### scribed.textgrid.TIME_DECIMALS *= 6*

the reader takes no exponent).

* **Type:**
  Decimal places written for a time (fixed-point

### scribed.textgrid.Tiers

`{tier name: intervals}`.

alias of [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`List`](https://docs.python.org/3/library/typing.html#typing.List)[`Tuple`[[`float`](https://docs.python.org/3/builtins/functions.html#float), [`float`](https://docs.python.org/3/builtins/functions.html#float), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]]

### scribed.textgrid.WORD_TIERS *: [Tuple](https://docs.python.org/3/library/typing.html#typing.Tuple)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), ...]* *= ('words', 'word', 'ortho', 'orthography')*

Tier names whose intervals are the WORDS, by preference.

### scribed.textgrid.is_speech(label)

Whether an interval label is speech, not silence ([`SILENCE_LABELS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.SILENCE_LABELS), any
case) or a marker (wrapped in [`MARKER_BRACKETS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.MARKER_BRACKETS)).

A label made only of bracket characters (a lone `+`, `<>`) is a marker too.

```pycon
>>> [is_speech(x) for x in ("hello", "SIL", "spn", "<p:>", "+breath+", "[noise]", "AH0", "+")]
[True, False, False, False, False, False, True, False]
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scribed.textgrid.read_tiers(text)

`{tier name: [(start, end, label), ...]}` for every interval tier (long or short form).

Labels are stripped; a doubled `""` is a quote.

```pycon
>>> read_tiers(write_tiers({"a": [(0, 1, "x")]}, xmax=1))
{'a': [(0.0, 1.0, 'x')]}
```

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`float`](https://docs.python.org/3/builtins/functions.html#float), [`float`](https://docs.python.org/3/builtins/functions.html#float), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]]

### scribed.textgrid.speaker_and_tier(name)

MFA’s `"<speaker> - words"` -> `("<speaker>", "words")`. Only a known tier
name after the separator ([`KNOWN_TIERS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.KNOWN_TIERS), any case) makes a speaker; any
other name -> `(None, name)`.

```pycon
>>> speaker_and_tier("carl - words"), speaker_and_tier("notes - draft")
(('carl', 'words'), (None, 'notes - draft'))
```

* **Return type:**
  [`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scribed.textgrid.tier_named(tiers, names)

The name of the tier in `tiers` called one of `names` (any case, a
speaker’s prefix aside), by the order of `names`; None if there is none.

```pycon
>>> tier_named({"Carl - Words": [], "notes": []}, WORD_TIERS)
'Carl - Words'
>>> tier_named({" phones": [], "words ": []}, WORD_TIERS)  # surrounding spaces aside
'words '
```

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scribed.textgrid.trim_overlaps(intervals)

`intervals` sorted, each ending no later than the next begins.

For speakers talking over each other, which a single tier cannot hold. An
interval that is trimmed to nothing (it starts where another starts) is
dropped (of two intervals with the same start, the later-sorting one is kept).

```pycon
>>> trim_overlaps([(1, 3, "b"), (0, 2, "a")])
[(0, 1, 'a'), (1, 3, 'b')]
```

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`float`](https://docs.python.org/3/builtins/functions.html#float), [`float`](https://docs.python.org/3/builtins/functions.html#float), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]

### scribed.textgrid.write_tiers(tiers, `*`, xmax)

A long-form TextGrid of interval `tiers` spanning `0..xmax`.

What [`read_tiers()`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.read_tiers) reads back, and what a forced aligner takes as a
transcript of timed lines. Gaps between intervals are filled with empty ones;
a `"` in a label or tier name is doubled. Times are rounded to
[`TIME_DECIMALS`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.TIME_DECIMALS) places before they are checked. Nothing is clamped: an
interval outside `0..xmax`, empty, or overlapping another is a `ValueError`
(use [`trim_overlaps()`](_autosummary/scribed.textgrid.html.md#scribed.textgrid.trim_overlaps) first where overlap is expected). The reader strips
labels, so a label’s surrounding whitespace does not survive a round trip.

```pycon
>>> write_tiers({"take": [(0.5, 1.2, "a"), (1.0, 1.5, "b")]}, xmax=2.0)
Traceback (most recent call last):
  ...
ValueError: tier 'take': interval (1.0, 1.5, 'b') overlaps the one before, which ends at 1.2
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/scribed.tools.html.md

# scribed.tools

Command-line tools for scribed (dispatched via `cw` in `__main__`).

Each function here is a thin, CLI-friendly wrapper over the Python API; `cw`
turns their signatures into subcommands and options. Run `scribed <command>
--help` (after `pip install 'scribed[cli]'`) or `python -m scribed <command>`.

### Functions

| [`transcribe`](_autosummary/scribed.tools.html.md#scribed.tools.transcribe)(audio, \*[, backend, language, ...])    | Transcribe an audio file/URL and print the result.                                                           |
|-----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------|
| [`backends`](_autosummary/scribed.tools.html.md#scribed.tools.backends)(\*[, capability])                         | List the backends scribed can run right now (optionally by capability).                                      |
| [`info`](_autosummary/scribed.tools.html.md#scribed.tools.info)(backend_id)                                   | Print a backend's full ledger record as JSON.                                                                |
| [`find`](_autosummary/scribed.tools.html.md#scribed.tools.find)(\*[, local, remote, free, implemented, ...])  | Filter the ledger and print matching backends (id, where, pricing, best-for).                                |
| [`scaffold`](_autosummary/scribed.tools.html.md#scribed.tools.scaffold)(backend_id, \*[, dest])                   | Generate a new backend package from its ledger entry.                                                        |
| [`validate`](_autosummary/scribed.tools.html.md#scribed.tools.validate)(backend_id)                               | Smoke-test a backend adapter end to end and print the report.                                                |
| [`requirements`](_autosummary/scribed.tools.html.md#scribed.tools.requirements)(backend_id, \*[, gpu])                | Show what a backend needs to run (pip, system deps, GPU, weights, creds).                                    |
| [`doctor`](_autosummary/scribed.tools.html.md#scribed.tools.doctor)()                                           | Report which backends are usable now, and how to install the rest.                                           |
| [`install`](_autosummary/scribed.tools.html.md#scribed.tools.install)(backend_id, \*[, gpu, yes])                | Plan (default) or run (`--yes`) the pip install for a backend.                                               |
| [`status`](_autosummary/scribed.tools.html.md#scribed.tools.status)(\*[, level, run_tests, names])              | Print an ASR-backend readiness table (levels, each within the one before: all, implemented, set_up, tested). |
| [`diarize`](_autosummary/scribed.tools.html.md#scribed.tools.diarize)(audio, \*[, num_speakers, ...])            | Diarize a recording on this machine: JSON `[[start, end, cluster], ...]`.                                    |
| [`who_said_what`](_autosummary/scribed.tools.html.md#scribed.tools.who_said_what)(audio, \*[, transcript, turns, ...]) | A speaker-labelled transcript: diarize locally, then a speaker on every turn.                                |

### scribed.tools.backends(`*`, capability=None)

List the backends scribed can run right now (optionally by capability).

* **Parameters:**
  **capability** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Filter to a capability, e.g. `diarize`, `stream`, `translate`.

### scribed.tools.diarize(audio, `*`, num_speakers=None, min_speakers=None, max_speakers=None, model=None, device=None)

Diarize a recording on this machine: JSON `[[start, end, cluster], ...]`.

Runs pyannote in an isolated environment that scribed builds once (needs
`$HF_TOKEN` with the pyannote model terms accepted, the first time).

* **Parameters:**
  * **audio** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Path or http(s) URL to the audio.
  * **num_speakers** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – The number of voices, when known.
  * **min_speakers** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – At least this many voices.
  * **max_speakers** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – At most this many voices.
  * **model** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – The pyannote pipeline (default `pyannote/speaker-diarization-3.1`).
  * **device** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – `cpu`, `mps` or `cuda` (default: the fastest available; `cuda`
    on Linux only).

### scribed.tools.doctor()

Report which backends are usable now, and how to install the rest.

### scribed.tools.find(`*`, local=False, remote=False, free=False, implemented=False, diarization=False, streaming=False, word_timestamps=False, language=None)

Filter the ledger and print matching backends (id, where, pricing, best-for).

Flags compose (AND). Example: `scribed find --local --free --diarization`.

* **Parameters:**
  * **local** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Keep only backends that run locally.
  * **remote** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Keep only hosted/remote backends.
  * **free** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Keep only free / open-source backends.
  * **implemented** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Keep only backends scribed can run today.
  * **diarization** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Keep only backends that label speakers.
  * **streaming** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Keep only backends that support real-time streaming.
  * **word_timestamps** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Keep only backends that emit word-level timestamps.
  * **language** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Keep only backends whose languages mention this name/code.

### scribed.tools.info(backend_id)

Print a backend’s full ledger record as JSON.

* **Parameters:**
  **backend_id** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A ledger id, e.g. `deepgram` (see `scribed find`).

### scribed.tools.install(backend_id, `*`, gpu=False, yes=False)

Plan (default) or run (`--yes`) the pip install for a backend.

Without `--yes` it prints the plan and changes nothing. System deps and GPU
wheels are surfaced, not run automatically.

* **Parameters:**
  * **backend_id** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Backend id to install, e.g. `faster-whisper`.
  * **gpu** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Surface GPU-wheel guidance.
  * **yes** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Actually run `pip install` (otherwise just print the plan).

### scribed.tools.requirements(backend_id, `*`, gpu=False)

Show what a backend needs to run (pip, system deps, GPU, weights, creds).

* **Parameters:**
  * **backend_id** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Backend id, e.g. `whisper`.
  * **gpu** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Include GPU-wheel guidance.

### scribed.tools.scaffold(backend_id, `*`, dest=None)

Generate a new backend package from its ledger entry.

* **Parameters:**
  * **backend_id** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The ledger id to scaffold (e.g. `speechmatics`).
  * **dest** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Optional destination directory.

### scribed.tools.status(`*`, level='all', run_tests=False, names=False)

Print an ASR-backend readiness table (levels, each within the one before: all, implemented, set_up, tested).

* **Parameters:**
  * **level** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Restrict rows to a level: `all` | `implemented` | `set_up` | `tested`.
  * **run_tests** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Actually transcription-test the set-up backends — makes real API
    calls for set-up remotes (off by default, so a plain `scribed status` never bills you).
  * **names** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also print, per level, a comma-separated `Name (website)` list.

### scribed.tools.transcribe(audio, `*`, backend=None, language=None, diarize=False, word_timestamps=False, output='text')

Transcribe an audio file/URL and print the result.

* **Parameters:**
  * **audio** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Path or http(s) URL to the audio.
  * **backend** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Backend id (default: first installed local one). See `scribed backends`.
  * **language** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Language code hint, e.g. `en` (omit to auto-detect).
  * **diarize** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Ask the backend to label speakers (if it supports it).
  * **word_timestamps** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Ask the backend for each word’s start and end (see
    `scribed backends --capability word_timestamps`); with `json` output each
    segment then carries its `words`.
  * **output** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `text` (default), `json` (text + segments), `srt`, or `vtt`.

### scribed.tools.validate(backend_id)

Smoke-test a backend adapter end to end and print the report.

* **Parameters:**
  **backend_id** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The backend id to validate (e.g. `faster-whisper`).

### scribed.tools.who_said_what(audio, `*`, transcript=None, turns=None, labels=None, identify=None, language=None, backend=None, num_speakers=None, min_speakers=None, max_speakers=None, output='md', out=None)

A speaker-labelled transcript: diarize locally, then a speaker on every turn.

Speakers are named `Speaker A`, `Speaker B`… unless `--identify` names
voices (voxy’s `who-said-what` passes its voice-print matcher) or `--labels`
names them for this transcript only.

* **Parameters:**
  * **audio** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Path or http(s) URL to the audio.
  * **transcript** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – An existing transcript file of it (JSON with word times is best);
    default: transcribe it with word timestamps.
  * **turns** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – A diarization JSON from `scribed diarize`, or a who-said-what JSON
    (skip diarizing again).
  * **labels** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Names for this transcript: `"Speaker A=Ada,Speaker B=Carl@0.6"` (keys
    are labels or cluster ids; `@` a confidence, for a guess from context).
  * **identify** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – A `module:factory` making the identifier, e.g.
    `voxy.voiceprints:identifier` (a callable, from Python).
  * **language** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Language hint for transcription.
  * **backend** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Transcription backend (when no transcript is given).
  * **num_speakers** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – The number of voices, when known.
  * **min_speakers** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – At least this many voices.
  * **max_speakers** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – At most this many voices.
  * **output** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `md` (one line per turn) or `json`.
  * **out** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Write the JSON here and the Markdown beside it (`.md`); returns the paths.


# _autosummary/scribed.translation.html.md

# scribed.translation

Parameter translation between scribed’s normalized kwargs and native engines.

Every backend exposes its own parameter names and scales (`language` vs
`lang` vs `language_code`; `diarize` vs `speaker_labels`;
`timestamps='word'` vs `word_timestamps=True`). A backend declares a
`param_map` in its `BACKEND_CONFIG` mapping *normalized* names to native
ones, and [`make_kwargs_translator()`](_autosummary/scribed.translation.html.md#scribed.translation.make_kwargs_translator) turns that declaration into a function
that rewrites caller kwargs into the shape the engine wants. This keeps the
facade’s vocabulary stable while letting each adapter stay a thin shim.

This mirrors the translation layer used by the sibling `ocracy` facade so the
two packages feel the same to read and extend.

### Functions

| [`make_kwargs_translator`](_autosummary/scribed.translation.html.md#scribed.translation.make_kwargs_translator)(param_map, \*[, ...])   | Create a function that translates normalized kwargs to native kwargs.           |
|-------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`validate_param`](_autosummary/scribed.translation.html.md#scribed.translation.validate_param)(name, value, config)            | Validate a single parameter against `min`/`max`/`choices` in config.            |
| [`word_granularities`](_autosummary/scribed.translation.html.md#scribed.translation.word_granularities)(on)                         | `coerce` for OpenAI-style `timestamp_granularities`: word times *and* segments. |

### scribed.translation.make_kwargs_translator(param_map, `*`, on_unsupported='warn')

Create a function that translates normalized kwargs to native kwargs.

* **Parameters:**
  * **param_map** ([`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]]) – 

    Mapping of `normalized_name -> native config dict` where the
    config dict may have:
    - `native_name` (str): the backend’s parameter name (defaults to
      the normalized name).
    - `coerce` (callable): transform the value (e.g. a bool -> the
      string a vendor expects, `["en"] -> "en"`).
    - `default` (Any): value to inject when the caller omits the param.
    - `always_on` (bool): the backend already does this (e.g. word
      timestamps); the parameter is accepted and nothing is passed on.
    - `None` as the whole value: the parameter is explicitly *not*
      supported by this backend.
  * **on_unsupported** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – What to do with caller params absent from `param_map`:
    `"warn"` (default), `"raise"`, or `"ignore"`.
* **Return type:**
  [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]
* **Returns:**
  A `translate(**kwargs) -> dict` function.

### scribed.translation.validate_param(name, value, config)

Validate a single parameter against `min`/`max`/`choices` in config.

* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)

### scribed.translation.word_granularities(on)

`coerce` for OpenAI-style `timestamp_granularities`: word times *and* segments.

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list)]


# _autosummary/scribed.util.html.md

# scribed.util

Audio-input normalization and small shared helpers.

Different ASR backends want their input in different forms: a filesystem path
(local Whisper, faster-whisper — they shell out to ffmpeg), raw `bytes` or a
file object (most cloud REST APIs), or a numpy waveform (deep-learning engines).
Callers, meanwhile, want to pass whatever they have — a path, an `http(s)` URL,
bytes, a file-like object, or a numpy array. This module bridges the two with a
handful of converters that **lazily** import soundfile / numpy / urllib only when
actually exercised, so `import scribed` stays dependency-free.

The key converters:

- [`load_audio_bytes()`](_autosummary/scribed.util.html.md#scribed.util.load_audio_bytes) — anything -> encoded audio `bytes` (for REST APIs).
- [`ensure_file_path()`](_autosummary/scribed.util.html.md#scribed.util.ensure_file_path) — anything -> a path on disk (writing a temp file for
  in-memory inputs); pair with [`cleanup_temp()`](_autosummary/scribed.util.html.md#scribed.util.cleanup_temp) or use [`audio_path()`](_autosummary/scribed.util.html.md#scribed.util.audio_path).
- [`audio_path()`](_autosummary/scribed.util.html.md#scribed.util.audio_path) — a context manager yielding a path and cleaning up.
- [`to_waveform()`](_autosummary/scribed.util.html.md#scribed.util.to_waveform) — anything -> `(numpy float32 mono, sample_rate)`.

### Functions

| [`classify_input`](_autosummary/scribed.util.html.md#scribed.util.classify_input)(audio)                              | Classify an audio input as `url`/`path`/`bytes`/`file`/`numpy`.                                                         |
|-----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------|
| [`is_url`](_autosummary/scribed.util.html.md#scribed.util.is_url)(x)                                          | True if `x` is a string that looks like an http(s) URL.                                                                 |
| [`is_public_url`](_autosummary/scribed.util.html.md#scribed.util.is_public_url)(url)                                 | Could a third party's server plausibly fetch `url`? (no DNS lookup)                                                     |
| [`load_audio_bytes`](_autosummary/scribed.util.html.md#scribed.util.load_audio_bytes)(audio, \*[, sample_rate])         | Return encoded audio `bytes` for any supported input.                                                                   |
| [`ensure_file_path`](_autosummary/scribed.util.html.md#scribed.util.ensure_file_path)(audio, \*[, suffix, sample_rate]) | Return `(path, is_temp)` for any supported input.                                                                       |
| [`cleanup_temp`](_autosummary/scribed.util.html.md#scribed.util.cleanup_temp)(path, is_temp)                        | Delete `path` iff `is_temp` (the flag returned by [`ensure_file_path()`](_autosummary/scribed.util.html.md#scribed.util.ensure_file_path)). |
| [`audio_path`](_autosummary/scribed.util.html.md#scribed.util.audio_path)(audio, \*[, suffix])                    | Context manager yielding a filesystem path for `audio`, cleaning up temps.                                              |
| [`to_waveform`](_autosummary/scribed.util.html.md#scribed.util.to_waveform)(audio, \*[, sample_rate])              | Convert any supported input into `(numpy float32 mono, sample_rate)`.                                                   |
| [`check_import`](_autosummary/scribed.util.html.md#scribed.util.check_import)(module_name, \*, install_hint[, ...]) | Import `module_name` or raise a friendly, actionable ImportError.                                                       |

### scribed.util.audio_path(audio, `*`, suffix='.wav')

Context manager yielding a filesystem path for `audio`, cleaning up temps.

Example:

```default
with audio_path(raw_bytes) as p:
    segments = model.transcribe(p)
```

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/typing.html#typing.Iterator)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scribed.util.check_import(module_name, `*`, install_hint, feature='this')

Import `module_name` or raise a friendly, actionable ImportError.

Centralizes the “you need to `pip install X`” guidance so adapters and
converters don’t each hand-roll it.

### scribed.util.classify_input(audio)

Classify an audio input as `url`/`path`/`bytes`/`file`/`numpy`.

Decided structurally (and via duck typing for file objects / numpy) so we
never import soundfile or numpy just to look at the input.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scribed.util.cleanup_temp(path, is_temp)

Delete `path` iff `is_temp` (the flag returned by [`ensure_file_path()`](_autosummary/scribed.util.html.md#scribed.util.ensure_file_path)).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### scribed.util.ensure_file_path(audio, `*`, suffix='.wav', sample_rate=16000)

Return `(path, is_temp)` for any supported input.

Existing on-disk paths are returned untouched (`is_temp=False`). In-memory
inputs (bytes/URL/file/numpy) are written to a temp file (`is_temp=True`);
the caller is responsible for cleanup (use [`cleanup_temp()`](_autosummary/scribed.util.html.md#scribed.util.cleanup_temp), or prefer
the [`audio_path()`](_autosummary/scribed.util.html.md#scribed.util.audio_path) context manager).

* **Return type:**
  [`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`bool`](https://docs.python.org/3/builtins/functions.html#bool)]

### scribed.util.is_public_url(url)

Could a third party’s server plausibly fetch `url`? (no DNS lookup)

False for a URL with credentials, `localhost`, single-label and `.local` /
`.internal` hosts, and loopback / private / link-local IP literals: those
are reachable only from here, and handing them over would leak the name (or
the credentials) for nothing.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scribed.util.is_url(x)

True if `x` is a string that looks like an http(s) URL.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scribed.util.load_audio_bytes(audio, `*`, sample_rate=16000)

Return encoded audio `bytes` for any supported input.

Pass-through for `bytes`; reads files and file objects; fetches URLs;
encodes numpy waveforms as WAV (at `sample_rate`).

* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)

### scribed.util.to_waveform(audio, `*`, sample_rate=16000)

Convert any supported input into `(numpy float32 mono, sample_rate)`.

Numpy input is down-mixed and paired with `sample_rate`. Everything else
is decoded by `scribed.audio.load_audio()` (libsndfile, falling back to
`ffmpeg` for mp3/m4a/webm/opus) and down-mixed; *no* resampling is done, so
the returned sample rate is whatever the source had (numpy inputs excepted).


# ai-agents.html.md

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


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-23 12:05 UTC** from commit cb2df38 on branch main, for **scribed 0.0.32** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.32) is behind the latest release on PyPI (0.0.33): `pip install scribed` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | cb2df382d557984bc8f6c3c19c4c18333ad922a9 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/scribed    |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/scribed                                                            |
| Run          | 51327667736                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | cb2df382d557984bc8f6c3c19c4c18333ad922a9 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme sphinxawesome_theme) |
| accent        | #00648f                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.0.33, newer than the documented version (0.0.32).

## Reproduce

```bash
git clone https://github.com/thorwhalen/scribed && cd scribed
git checkout cb2df382d557984bc8f6c3c19c4c18333ad922a9
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).


