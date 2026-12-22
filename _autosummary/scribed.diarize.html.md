# scribed.diarize

Who said what: diarize a recording locally, then put a speaker on every word.

Three steps, each one function, so any of them can be swapped:

```default
>>> import scribed
>>> t = scribed.who_said_what("meeting.m4a", language="fr")
>>> print(scribed.diarize.turns_markdown(t))
- [00:00:01 - 00:00:09] **Speaker A**: Bonjour à tous ...
```

1. [`diarize()`](#scribed.diarize.diarize) – *when* does each (anonymous) voice speak: a list of
   [`Turn`](#scribed.diarize.Turn) `(start, end, cluster)`. The default diarizer is pyannote’s
   > speaker-diarization pipeline, run on this machine in an isolated environment that
   > `ps.isolated` builds once under `~/.local/share/scribed/envs/` (so torch never
   > enters your own environment). Any `(wav_path, **options) -> turns` callable can
   > replace it (`diarizer=`).
2. `identify` – *who* is each cluster: `(wav_path, turns) -> {cluster: {"label",
   "confidence", ...}}` for the clusters it can name; the others are `Speaker A`,
   `Speaker B`… in order of first appearance ([`letter_labels()`](#scribed.diarize.letter_labels), also the
   default). voxy’s `voiceprints.identifier` names enrolled voices.
3. [`assign_speakers()`](#scribed.diarize.assign_speakers) – give each transcribed word the label of the turn it
   overlaps most and cut segments where the speaker changes.

`labels=` names clusters for one transcript only (`{"Speaker B": "Ada"}`): no
voice is stored anywhere for that.

This module never imports voxy (voxy imports scribed). The default pipeline downloads
three models from huggingface.co: pyannote/speaker-diarization-3.1 and
pyannote/segmentation-3.0 (MIT, gated: accept their terms with the account of
`$HF_TOKEN`) and pyannote/wespeaker-voxceleb-resnet34-LM (CC-BY-4.0: credit it if you
redistribute it).

### Module Attributes

| [`DFLT_PYANNOTE_MODEL`](#scribed.diarize.DFLT_PYANNOTE_MODEL)       | The pyannote pipeline the default diarizer runs.                                                                                                                                                                    |
|----------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`PYANNOTE_ENVS`](#scribed.diarize.PYANNOTE_ENVS)             | `(env name, requirements)`.                                                                                                                                                                                         |
| [`DFLT_DIARIZE_THREADS`](#scribed.diarize.DFLT_DIARIZE_THREADS)      | leaves the rest of the machine usable.                                                                                                                                                                              |
| [`DFLT_EMBEDDING_BATCH_SIZE`](#scribed.diarize.DFLT_EMBEDDING_BATCH_SIZE) | Chunks embedded per batch (pyannote 3.1's default, 1, takes hours for a meeting on CPU).                                                                                                                            |
| [`DFLT_NEAREST_TURN_S`](#scribed.diarize.DFLT_NEAREST_TURN_S)       | A word whose time touches no turn takes the nearest turn within this many seconds.                                                                                                                                  |
| [`DFLT_MERGE_GAP_S`](#scribed.diarize.DFLT_MERGE_GAP_S)          | Consecutive segments of one speaker separated by less than this merge into one turn.                                                                                                                                |
| [`DFLT_ABSORB_WORDS`](#scribed.diarize.DFLT_ABSORB_WORDS)         | Inside one transcribed segment, a piece of at most this many words and seconds between two pieces of one other speaker is a boundary wobble (word times and turns rarely agree to the word): it joins that speaker. |
| [`CONTINUATION_PREFIXES`](#scribed.diarize.CONTINUATION_PREFIXES)     | Word texts that continue the previous word (French elision `j` + `'ai`, `est` + `-ce`): never cut before them, never put a space before them.                                                                       |

### Functions

| [`apply_labels`](#scribed.diarize.apply_labels)(identities, labels)                   | Per-transcript names over `identities`: `labels` keys are clusters or current labels.                                             |
|-----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------|
| [`as_turns`](#scribed.diarize.as_turns)(rows)                                     | Turns from [`Turn`](#scribed.diarize.Turn) s, `(start, end, cluster)` rows, dicts, or a who-said-what JSON. |
| [`assign_speakers`](#scribed.diarize.assign_speakers)(transcript, turns[, ...])          | `transcript` with a speaker on every word, cut into one segment per speaker turn.                                                 |
| [`check_output_path`](#scribed.diarize.check_output_path)(out)                             | `out` as a path for [`write_outputs()`](#scribed.diarize.write_outputs), refused before any work if unusable.        |
| [`close_diarizers`](#scribed.diarize.close_diarizers)()                                  | Stop the diarization workers (free their memory).                                                                                 |
| [`complete_identities`](#scribed.diarize.complete_identities)(identities, turns)             | `identities` plus `Speaker A`, `B`.                                                                                               |
| [`data_dir`](#scribed.diarize.data_dir)()                                         | scribed's data folder (`$SCRIBED_DATA_DIR`, else `~/.local/share/scribed`).                                                       |
| [`diarize`](#scribed.diarize.diarize)(audio, \*[, diarizer, num_speakers, ...])  | When does each voice speak: anonymous [`Turn`](#scribed.diarize.Turn) s of `audio`, locally.                |
| [`first_appearance`](#scribed.diarize.first_appearance)(turns)                            | Cluster ids in the order they first speak.                                                                                        |
| [`jsonable`](#scribed.diarize.jsonable)(x)                                        | `json.dumps(default=...)`: numpy scalars and arrays, paths, anything else as text.                                                |
| [`letter_labels`](#scribed.diarize.letter_labels)(_wav_path, turns)                    | `Speaker A`, `Speaker B`.                                                                                                         |
| [`mono_16k_wav`](#scribed.diarize.mono_16k_wav)(audio, \*[, sample_rate])             | A 16 kHz mono 16-bit WAV of `audio` (any input scribed reads): `audio` itself when it already is one, else a temporary copy.      |
| [`pyannote_diarizer`](#scribed.diarize.pyannote_diarizer)(\*[, model, requirements, ...])  | The default diarizer: pyannote in an isolated environment (built on first use).                                                   |
| [`resolve_identify`](#scribed.diarize.resolve_identify)(ref, \*\*factory_kwargs)          | An `identify` from a `"module:factory"` reference (called with `factory_kwargs`).                                                 |
| [`speaking_time`](#scribed.diarize.speaking_time)(turns)                               | Seconds each cluster speaks.                                                                                                      |
| [`turn_for`](#scribed.diarize.turn_for)(start, end, turns, \*[, nearest_s])       | The turn overlapping `[start, end]` most, else the nearest within `nearest_s`.                                                    |
| [`turns_json`](#scribed.diarize.turns_json)(transcript, \*[, words])                | A dict for `json.dumps(..., default=jsonable)`: identities, turns, one row per turn.                                              |
| [`turns_markdown`](#scribed.diarize.turns_markdown)(transcript, \*[, confidence])       | One line per speaker turn: `- [start - end] **Label** (confidence): text`.                                                        |
| [`who_said_what`](#scribed.diarize.who_said_what)(audio, \*[, transcript, turns, ...]) | A speaker-labelled transcript of `audio`, made on this machine.                                                                   |
| [`write_outputs`](#scribed.diarize.write_outputs)(transcript, out)                     | Write `out` (JSON, [`turns_json()`](#scribed.diarize.turns_json)) and the Markdown beside it (`.md`).             |

### Classes

| [`Turn`](#scribed.diarize.Turn)(start, end, cluster)   | One stretch of one (anonymous) voice: seconds, and the diarizer's cluster id.   |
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

Turns from [`Turn`](#scribed.diarize.Turn) s, `(start, end, cluster)` rows, dicts, or a who-said-what JSON.

```pycon
>>> as_turns([(0, 1.5, "S0"), {"start": 2, "end": 3, "cluster": "S1"}])
[Turn(start=0.0, end=1.5, cluster='S0'), Turn(start=2.0, end=3.0, cluster='S1')]
>>> as_turns({"turns": [[0, 1, "S0"]], "identities": {}})
[Turn(start=0.0, end=1.0, cluster='S0')]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Turn`](#scribed.diarize.Turn)]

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
clusters, completed by [`complete_identities()`](#scribed.diarize.complete_identities); each segment’s `meta` keeps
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
  [`Transcript`](scribed.base.html.md#scribed.base.Transcript)

### scribed.diarize.check_output_path(out)

`out` as a path for [`write_outputs()`](#scribed.diarize.write_outputs), refused before any work if unusable.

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

When does each voice speak: anonymous [`Turn`](#scribed.diarize.Turn) s of `audio`, locally.

* **Parameters:**
  * **audio** – A path, URL, bytes or waveform (anything scribed transcribes).
  * **diarizer** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis), [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Turn`](#scribed.diarize.Turn)]]]) – `(wav_path, **options) -> turns` (default: [`pyannote_diarizer()`](#scribed.diarize.pyannote_diarizer)).
  * **num_speakers** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – Hints, when you know them.
  * **min_speakers** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – Hints, when you know them.
  * **max_speakers** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – Hints, when you know them.
  * **sample_rate** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – The sample rate of a numpy `audio`.
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Turn`](#scribed.diarize.Turn)]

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

`model` is a pyannote pipeline; the ones in [`PYANNOTE_ENVS`](#scribed.diarize.PYANNOTE_ENVS) (3.1, and
community-1 with pyannote 4) know their environment, any other needs
`requirements=`. `device` None takes the fastest one there is (`cuda`, then
`mps`: about five times faster than `cpu` on Apple Silicon). Returns
`(wav_path, *, num_speakers=None, min_speakers=None, max_speakers=None) ->
list[Turn]`. The worker process stays up between calls (the model loads once);
[`close_diarizers()`](#scribed.diarize.close_diarizers) stops it. The Hugging Face token (`$HF_TOKEN`) is read
from the environment each time the process starts.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis), [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Turn`](#scribed.diarize.Turn)]]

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
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Turn`](#scribed.diarize.Turn)]], [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]]]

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
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Turn`](#scribed.diarize.Turn)]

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
  * **transcript** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`Transcript`](scribed.base.html.md#scribed.base.Transcript), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`PathLike`](https://docs.python.org/3/library/os.html#os.PathLike), [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – An existing transcript of it (a `Transcript` or a file
    `Transcript.parse()` reads, ideally with word times); default: transcribe
    with `scribed.transcribe(audio, word_timestamps=True, **transcribe_options)`.
  * **turns** – Existing diarization turns, or a who-said-what JSON (skip [`diarize()`](#scribed.diarize.diarize)).
  * **diarizer** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis), [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Turn`](#scribed.diarize.Turn)]]]) – See [`diarize()`](#scribed.diarize.diarize).
  * **identify** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Turn`](#scribed.diarize.Turn)]], [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]]]) – `(wav_path, turns) -> {cluster: {"label", "confidence", ...}}` for
    the clusters it names (the rest get letters); voxy’s
    `voiceprints.identifier()` matches enrolled voice prints.
  * **labels** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]]]) – Names for this transcript only, by cluster or label
    (`{"Speaker B": "Ada"}`, or `{"S1": {"label": "Ada", "confidence": 0.6}}`).
  * **sample_rate** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – The sample rate of a numpy `audio`.
  * **assign_options** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]) – Keyword arguments of [`assign_speakers()`](#scribed.diarize.assign_speakers).
* **Return type:**
  [`Transcript`](scribed.base.html.md#scribed.base.Transcript)

### scribed.diarize.write_outputs(transcript, out)

Write `out` (JSON, [`turns_json()`](#scribed.diarize.turns_json)) and the Markdown beside it (`.md`).

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]
