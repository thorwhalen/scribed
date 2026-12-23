"""Who said what: diarize a recording locally, then put a speaker on every word.

Three steps, each one function, so any of them can be swapped::

    >>> import scribed                                                    # doctest: +SKIP
    >>> t = scribed.who_said_what("meeting.m4a", language="fr")           # doctest: +SKIP
    >>> print(scribed.diarize.turns_markdown(t))                          # doctest: +SKIP
    - [00:00:01 - 00:00:09] **Speaker A**: Bonjour à tous ...

1. :func:`diarize` -- *when* does each (anonymous) voice speak: a list of
   :class:`Turn` ``(start, end, cluster)``. The default diarizer is pyannote's
   speaker-diarization pipeline, run on this machine in an isolated environment that
   ``ps.isolated`` builds once under ``~/.local/share/scribed/envs/`` (so torch never
   enters your own environment). Any ``(wav_path, **options) -> turns`` callable can
   replace it (``diarizer=``).
2. ``identify`` -- *who* is each cluster: ``(wav_path, turns) -> {cluster: {"label",
   "confidence", ...}}`` for the clusters it can name; the others are ``Speaker A``,
   ``Speaker B``... in order of first appearance (:func:`letter_labels`, also the
   default). voxy's ``voiceprints.identifier`` names enrolled voices.
3. :func:`assign_speakers` -- give each transcribed word the label of the turn it
   overlaps most and cut segments where the speaker changes.

``labels=`` names clusters for one transcript only (``{"Speaker B": "Ada"}``): no
voice is stored anywhere for that.

This module never imports voxy (voxy imports scribed). The default pipeline downloads
three models from huggingface.co: pyannote/speaker-diarization-3.1 and
pyannote/segmentation-3.0 (MIT, gated: accept their terms with the account of
``$HF_TOKEN``) and pyannote/wespeaker-voxceleb-resnet34-LM (CC-BY-4.0: credit it if you
redistribute it).
"""

from __future__ import annotations

import importlib
import numbers
import os
import shutil
import string
import subprocess
import sys
import tempfile
import threading
import warnings
from collections.abc import Callable, Iterable, Mapping, Sequence
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Optional, Union

from scribed.base import Segment, TimeSpan, Transcript, Word

#: The pyannote pipeline the default diarizer runs.
DFLT_PYANNOTE_MODEL = "pyannote/speaker-diarization-3.1"
#: What the isolated environment of a pipeline holds, by pipeline: ``(env name,
#: requirements)``. A pipeline not listed here needs ``requirements=``.
PYANNOTE_ENVS = {
    "pyannote/speaker-diarization-3.1": (
        "pyannote",
        (
            "pyannote.audio==3.3.2",
            "torch==2.5.1",
            "torchaudio==2.5.1",
            "numpy<2",
            "soundfile",
            # pyannote 3.x passes ``use_auth_token``, which huggingface_hub 1.0 removed
            "huggingface_hub<1.0",
        ),
    ),
    "pyannote/speaker-diarization-community-1": (
        "pyannote4",
        ("pyannote.audio>=4.0,<5", "soundfile"),
    ),
}
PYANNOTE_PYTHON = "3.11"
#: Torch threads of the diarization worker: leaves the rest of the machine usable.
DFLT_DIARIZE_THREADS = 4
#: Chunks embedded per batch (pyannote 3.1's default, 1, takes hours for a meeting on CPU).
DFLT_EMBEDDING_BATCH_SIZE = 32
DFLT_SEGMENTATION_BATCH_SIZE = 32
HF_TOKEN_ENV_VARS = ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN")
DATA_DIR_ENV_VAR = "SCRIBED_DATA_DIR"
DFLT_DATA_DIR = "~/.local/share/scribed"
DIARIZE_SAMPLE_RATE = 16_000
#: A word whose time touches no turn takes the nearest turn within this many seconds.
DFLT_NEAREST_TURN_S = 1.0
#: Consecutive segments of one speaker separated by less than this merge into one turn.
DFLT_MERGE_GAP_S = 1.5
#: Inside one transcribed segment, a piece of at most this many words and seconds
#: between two pieces of one other speaker is a boundary wobble (word times and turns
#: rarely agree to the word): it joins that speaker. ``absorb_words=0`` keeps every piece.
DFLT_ABSORB_WORDS = 2
DFLT_ABSORB_S = 0.6
#: Word texts that continue the previous word (French elision ``j`` + ``'ai``,
#: ``est`` + ``-ce``): never cut before them, never put a space before them.
CONTINUATION_PREFIXES = ("'", "\u2019", "-")
OUTPUT_FORMATS = ("md", "json")

Identify = Callable[[Optional[str], Sequence["Turn"]], Mapping[str, Mapping[str, Any]]]
Diarizer = Callable[..., Sequence["Turn"]]


@dataclass(frozen=True)
class Turn:
    """One stretch of one (anonymous) voice: seconds, and the diarizer's cluster id."""

    start: float
    end: float
    cluster: str

    @property
    def duration(self) -> float:
        return self.end - self.start


def as_turns(rows) -> list[Turn]:
    """Turns from :class:`Turn` s, ``(start, end, cluster)`` rows, dicts, or a who-said-what JSON.

    >>> as_turns([(0, 1.5, "S0"), {"start": 2, "end": 3, "cluster": "S1"}])
    [Turn(start=0.0, end=1.5, cluster='S0'), Turn(start=2.0, end=3.0, cluster='S1')]
    >>> as_turns({"turns": [[0, 1, "S0"]], "identities": {}})
    [Turn(start=0.0, end=1.0, cluster='S0')]
    """
    if isinstance(rows, Mapping):
        rows = rows["turns"]
    out = []
    for row in rows:
        if isinstance(row, Turn):
            out.append(row)
        elif isinstance(row, Mapping):
            cluster = row["cluster"] if "cluster" in row else row["speaker"]
            out.append(Turn(float(row["start"]), float(row["end"]), str(cluster)))
        else:
            start, end, cluster = row
            out.append(Turn(float(start), float(end), str(cluster)))
    return sorted(out, key=lambda t: (t.start, t.end))


# --------------------------------------------------------------------------------------
# audio


def data_dir() -> Path:
    """scribed's data folder (``$SCRIBED_DATA_DIR``, else ``~/.local/share/scribed``)."""
    return Path(os.environ.get(DATA_DIR_ENV_VAR) or DFLT_DATA_DIR).expanduser()


@contextmanager
def mono_16k_wav(audio, *, sample_rate: Optional[int] = None) -> Iterable[str]:
    """A 16 kHz mono 16-bit WAV of ``audio`` (any input scribed reads): ``audio``
    itself when it already is one, else a temporary copy.

    ``sample_rate`` is the rate of a numpy ``audio`` (required for one: guessing it
    would shift every time).
    """
    if isinstance(audio, (str, os.PathLike)) and _is_mono_16k_wav(audio):
        yield str(audio)
        return
    fd, out = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        ffmpeg = shutil.which("ffmpeg")
        is_file = isinstance(audio, (str, os.PathLike)) and Path(audio).exists()
        if ffmpeg and is_file:
            subprocess.run(
                [ffmpeg, "-y", "-v", "error", "-i", str(audio), "-ac", "1"]
                + ["-ar", str(DIARIZE_SAMPLE_RATE), "-c:a", "pcm_s16le", out],
                check=True,
                capture_output=True,
            )
        else:
            from scribed.util import check_import, classify_input, to_waveform

            check_import(
                "soundfile", install_hint="'scribed[diarize]'", feature="reading audio"
            )
            from scribed.audio import resample, to_wav_bytes

            if classify_input(audio) == "numpy":
                if sample_rate is None:
                    raise ValueError("A numpy waveform needs its sample_rate")
                mono, sr = to_waveform(audio, sample_rate=sample_rate)
            else:
                mono, sr = to_waveform(audio)
            Path(out).write_bytes(
                to_wav_bytes(
                    resample(mono, sr, DIARIZE_SAMPLE_RATE), DIARIZE_SAMPLE_RATE
                )
            )
        yield out
    finally:
        try:
            os.unlink(out)
        except OSError:
            pass


def _is_mono_16k_wav(path) -> bool:
    import wave

    try:
        with wave.open(str(path), "rb") as w:
            return (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (
                1,
                2,
                DIARIZE_SAMPLE_RATE,
            )
    except (OSError, EOFError, wave.Error):
        return False


# --------------------------------------------------------------------------------------
# step 1: diarize

_WORKERS: dict = {}
_WORKERS_LOCK = (
    threading.Lock()
)  # seam candidate: ps.isolated.WorkerPool (thorwhalen/ps#32)


def _torch_backend() -> str:
    """``cpu`` wheels on a Mac (they include MPS); ``auto`` elsewhere (CUDA when present)."""
    return "cpu" if sys.platform == "darwin" else "auto"


def pyannote_diarizer(
    *,
    model: str = DFLT_PYANNOTE_MODEL,
    requirements: Optional[Sequence[str]] = None,
    device: Optional[str] = None,
    threads: Optional[int] = DFLT_DIARIZE_THREADS,
    embedding_batch_size: int = DFLT_EMBEDDING_BATCH_SIZE,
    segmentation_batch_size: int = DFLT_SEGMENTATION_BATCH_SIZE,
    env_dir: Optional[Union[str, os.PathLike]] = None,
) -> Diarizer:
    """The default diarizer: pyannote in an isolated environment (built on first use).

    ``model`` is a pyannote pipeline; the ones in :data:`PYANNOTE_ENVS` (3.1, and
    community-1 with pyannote 4) know their environment, any other needs
    ``requirements=``. ``device`` None takes the fastest one there is (``cuda``, then
    ``mps``: about five times faster than ``cpu`` on Apple Silicon). Returns
    ``(wav_path, *, num_speakers=None, min_speakers=None, max_speakers=None) ->
    list[Turn]``. The worker process stays up between calls (the model loads once);
    :func:`close_diarizers` stops it. The Hugging Face token (``$HF_TOKEN``) is read
    from the environment each time the process starts.
    """
    if requirements is None:
        if model not in PYANNOTE_ENVS:
            raise ValueError(
                f"No known environment for {model!r}: pass requirements= (known: "
                f"{sorted(PYANNOTE_ENVS)})"
            )
        env_name, requirements = PYANNOTE_ENVS[model]
    else:
        env_name = "pyannote-" + model.replace("/", "--")
    init = {
        "model": model,
        "device": device,
        "threads": threads,
        "token_env_vars": list(HF_TOKEN_ENV_VARS),
        "embedding_batch_size": embedding_batch_size,
        "segmentation_batch_size": segmentation_batch_size,
    }
    path = Path(env_dir) if env_dir else data_dir() / "envs" / env_name

    def diarizer(wav_path, **options) -> list[Turn]:
        worker = _pyannote_worker(env_name, tuple(requirements), path, init)
        reply = worker.call("diarize", audio=str(Path(wav_path).resolve()), **options)
        return as_turns(reply["turns"])

    return diarizer


def _pyannote_worker(env_name, requirements, path, init):
    import json

    key = (env_name, requirements, str(path), json.dumps(init, sort_keys=True))
    with _WORKERS_LOCK:
        if key not in _WORKERS:
            from scribed.util import check_import

            check_import(
                "ps", install_hint="'scribed[diarize]'", feature="local diarization"
            )
            from ps import isolated  # the isolation component; stdlib-only

            spec = isolated.EnvSpec(
                env_name,
                requirements,
                python=PYANNOTE_PYTHON,
                torch_backend=_torch_backend(),
            )
            python = isolated.ensure_env(spec, path)
            adapter = Path(__file__).parent / "data" / "workers" / "pyannote_adapter.py"
            # No token in env=: the process inherits os.environ each time it starts,
            # so a corrected token is used by the next start of this cached worker.
            _WORKERS[key] = isolated.Worker(
                python,
                adapter,
                init=init,
                env={"HF_HOME": str(data_dir() / "models" / "hf")},
            )
        return _WORKERS[key]


def close_diarizers() -> None:
    """Stop the diarization workers (free their memory)."""
    with _WORKERS_LOCK:
        workers = list(_WORKERS.values())
        _WORKERS.clear()
    for worker in workers:
        worker.close()


def diarize(
    audio,
    *,
    diarizer: Optional[Diarizer] = None,
    num_speakers: Optional[int] = None,
    min_speakers: Optional[int] = None,
    max_speakers: Optional[int] = None,
    sample_rate: Optional[int] = None,
) -> list[Turn]:
    """When does each voice speak: anonymous :class:`Turn` s of ``audio``, locally.

    Args:
        audio: A path, URL, bytes or waveform (anything scribed transcribes).
        diarizer: ``(wav_path, **options) -> turns`` (default: :func:`pyannote_diarizer`).
        num_speakers, min_speakers, max_speakers: Hints, when you know them.
        sample_rate: The sample rate of a numpy ``audio``.
    """
    diarizer = diarizer or pyannote_diarizer()
    options = _speaker_hints(num_speakers, min_speakers, max_speakers)
    with mono_16k_wav(audio, sample_rate=sample_rate) as wav:
        return as_turns(diarizer(wav, **options))


def _speaker_hints(num, lo, hi) -> dict:
    return {
        k: v
        for k, v in (("num_speakers", num), ("min_speakers", lo), ("max_speakers", hi))
        if v is not None
    }


# --------------------------------------------------------------------------------------
# step 2: identify (default: letters)


def speaking_time(turns: Iterable[Turn]) -> dict[str, float]:
    """Seconds each cluster speaks.

    >>> speaking_time([Turn(0, 2, "a"), Turn(3, 4, "b"), Turn(5, 6, "a")])
    {'a': 3.0, 'b': 1.0}
    """
    out: dict[str, float] = {}
    for t in turns:
        out[t.cluster] = out.get(t.cluster, 0.0) + t.duration
    return out


def first_appearance(turns: Iterable[Turn]) -> list[str]:
    """Cluster ids in the order they first speak."""
    order: list[str] = []
    for t in sorted(turns, key=lambda t: t.start):
        if t.cluster not in order:
            order.append(t.cluster)
    return order


def letter_labels(_wav_path, turns: Sequence[Turn]) -> dict[str, dict]:
    """``Speaker A``, ``Speaker B``... by first appearance (the default ``identify``).

    >>> letter_labels(None, [Turn(0, 1, "S1"), Turn(1, 2, "S0"), Turn(2, 3, "S1")])
    {'S1': {'label': 'Speaker A', 'confidence': None}, 'S0': {'label': 'Speaker B', 'confidence': None}}
    """
    return {
        cluster: {"label": f"Speaker {_letters(i)}", "confidence": None}
        for i, cluster in enumerate(first_appearance(turns))
    }


def complete_identities(
    identities: Mapping[str, Mapping[str, Any]], turns: Sequence[Turn]
) -> dict[str, dict]:
    """``identities`` plus ``Speaker A``, ``B``... for the clusters it does not label.

    An identity without a ``label`` (extra facts about a voice it could not name) keeps
    its fields under the letter.

    >>> complete_identities({"S1": {"label": "Ada", "confidence": 0.9}, "S2": {"seconds": 4}},
    ...                     [Turn(0, 1, "S0"), Turn(1, 2, "S1"), Turn(2, 3, "S2")])
    {'S1': {'label': 'Ada', 'confidence': 0.9}, 'S2': {'seconds': 4, 'label': 'Speaker B', 'confidence': None}, 'S0': {'label': 'Speaker A', 'confidence': None}}
    """
    out = {c: dict(v) for c, v in identities.items()}
    unnamed = [c for c in first_appearance(turns) if not out.get(c, {}).get("label")]
    letters = letter_labels(None, [Turn(i, i + 1, c) for i, c in enumerate(unnamed)])
    for cluster, letter in letters.items():
        out[cluster] = {**out.get(cluster, {}), **letter}
    return out


def _letters(i: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA.

    >>> [_letters(i) for i in (0, 25, 26, 27)]
    ['A', 'Z', 'AA', 'AB']
    """
    letters = string.ascii_uppercase
    out = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        out = letters[r] + out
    return out


def apply_labels(
    identities: Mapping[str, Mapping[str, Any]],
    labels: Optional[Mapping[str, Union[str, Mapping[str, Any]]]],
) -> dict[str, dict]:
    """Per-transcript names over ``identities``: ``labels`` keys are clusters or current labels.

    A value is a name (the owner's word: confidence 1.0) or ``{"label", "confidence",
    ...}`` (a guess from context, with how sure it is). Nothing is stored anywhere. A
    key that names no cluster raises, rather than silently labelling nobody.

    >>> ids = {"S0": {"label": "Speaker A", "confidence": None}}
    >>> apply_labels(ids, {"Speaker A": "Ada"})["S0"]
    {'label': 'Ada', 'confidence': 1.0, 'given': True}
    >>> apply_labels(ids, {"S0": {"label": "Ada", "confidence": 0.6}})["S0"]
    {'label': 'Ada', 'confidence': 0.6, 'given': True}
    """
    out = {c: dict(v) for c, v in identities.items()}
    for key, value in (labels or {}).items():
        given = {"label": value} if isinstance(value, str) else dict(value)
        given.setdefault("confidence", 1.0)
        hits = [c for c, i in identities.items() if key in (c, i.get("label"))]
        if not hits:
            known = sorted(
                {*identities, *(i.get("label") for i in identities.values())} - {None}
            )
            raise ValueError(f"Label key {key!r} names no speaker; known: {known}")
        for cluster in hits:
            out[cluster] = {**out[cluster], **given, "given": True}
    return out


# --------------------------------------------------------------------------------------
# step 3: put speakers on words


def _distance(start: float, end: float, turn: Turn) -> float:
    """Seconds between ``[start, end]`` and ``turn`` (0 when they touch or overlap)."""
    return max(0.0, turn.start - end, start - turn.end)


def turn_for(
    start: float,
    end: float,
    turns: Sequence[Turn],
    *,
    nearest_s: float = DFLT_NEAREST_TURN_S,
) -> Optional[Turn]:
    """The turn overlapping ``[start, end]`` most, else the nearest within ``nearest_s``.

    Times are in seconds. None when no turn overlaps the span or is that near.

    >>> ts = [Turn(0, 10, "A"), Turn(11.5, 11.6, "B")]
    >>> turn_for(10.3, 10.4, ts).cluster, turn_for(5, 5, ts).cluster
    ('A', 'A')
    >>> turn_for(20, 21, ts) is None and turn_for(0, 1, []) is None
    True
    """
    best, best_overlap = None, 0.0
    for t in turns:
        o = max(0.0, min(end, t.end) - max(start, t.start))
        if o > best_overlap:
            best, best_overlap = t, o
    if best is not None:
        return best
    near = min(turns, key=lambda t: _distance(start, end, t), default=None)
    if near is not None and _distance(start, end, near) <= nearest_s:
        return near
    return None


def assign_speakers(
    transcript: Transcript,
    turns,
    identities: Optional[Mapping[str, Mapping[str, Any]]] = None,
    *,
    nearest_s: float = DFLT_NEAREST_TURN_S,
    merge_gap_s: Optional[float] = DFLT_MERGE_GAP_S,
    absorb_words: int = DFLT_ABSORB_WORDS,
    absorb_s: float = DFLT_ABSORB_S,
) -> Transcript:
    """``transcript`` with a speaker on every word, cut into one segment per speaker turn.

    Each timed word takes the cluster of the turn it overlaps most, or the nearest one
    within ``nearest_s`` (a segment without word times is judged whole; an untimed word
    and a word continuing the previous one, ``'ai`` after ``j``, go with the word before
    it). A word in no turn joins the piece before it (else the one after). Inside one
    segment, a piece of at most ``absorb_words`` words lasting at most ``absorb_s``
    between two pieces of one other cluster joins them (a whole short segment, a real
    "Yes." even at the start of a segment, is never absorbed). Segments are cut where the cluster changes, and
    consecutive pieces of one cluster closer than ``merge_gap_s`` merge (None: no
    merging). ``identities`` (``{cluster: {"label", "confidence", ...}}``) names the
    clusters, completed by :func:`complete_identities`; each segment's ``meta`` keeps
    its ``cluster`` and the identity's other fields (``speaker_confidence``, ``person``...).

    >>> w = lambda t, s, e: Word(t, TimeSpan.from_seconds(s, e))
    >>> seg = Segment("hi there yes", TimeSpan.from_seconds(0, 3),
    ...               words=(w("hi", 0, .5), w("there", .6, 1.2), w("yes", 2, 2.5)))
    >>> t = assign_speakers(Transcript.from_segments([seg]),
    ...                     [(0, 1.3, "S0"), (1.8, 3, "S1")])
    >>> [(s.speaker, s.text) for s in t]
    [('Speaker A', 'hi there'), ('Speaker B', 'yes')]
    """
    turns = as_turns(turns)
    identities = complete_identities(identities or {}, turns)
    pieces: list[list] = []  # [cluster, words, segment]
    for seg in transcript.segments:
        if not any(w.span is not None for w in seg.words):
            turn = (
                turn_for(seg.start, seg.end, turns, nearest_s=nearest_s)
                if seg.start is not None and turns
                else None
            )
            pieces.append([turn.cluster if turn else None, [None], seg])
            continue
        pending: list[Word] = []  # untimed words before the first timed one
        for word in seg.words:
            current = pieces[-1] if pieces and pieces[-1][2] is seg else None
            if word.span is None:
                (current[1] if current else pending).append(word)
                continue
            if current and _continues(word):
                cluster = current[0]
            else:
                turn = (
                    turn_for(word.start, word.end, turns, nearest_s=nearest_s)
                    if turns
                    else None
                )
                cluster = turn.cluster if turn else None
            if current and current[0] == cluster:
                current[1].append(word)
            else:
                pieces.append([cluster, pending + [word], seg])
                pending = []
    pieces = _absorb(pieces, absorb_words, absorb_s)
    segments = [_piece_segment(c, ws, seg, identities) for c, ws, seg in pieces]
    if merge_gap_s is not None:
        segments = _merge_same_speaker(segments, merge_gap_s)
    return replace(
        transcript,
        text=" ".join(s.text for s in segments).strip(),
        segments=tuple(segments),
        meta={**dict(transcript.meta), "identities": identities},
    )


def _continues(word: Word) -> bool:
    return word.text.startswith(CONTINUATION_PREFIXES)


def _piece_span(piece) -> tuple[float, float]:
    _, words, seg = piece
    timed = [w for w in words if w is not None and w.span is not None]
    if not timed:
        return seg.start or 0.0, seg.end or 0.0
    return timed[0].start, timed[-1].end


def _absorb(pieces: list[list], max_words: int, max_s: float) -> list[list]:
    """Give unassigned pieces, and short wobbles inside one segment, to their neighbours.

    >>> w = lambda t, s, e: Word(t, TimeSpan.from_seconds(s, e))
    >>> seg, other = Segment(""), Segment("")
    >>> ps = [["A", [w("a", 0, 1)], seg], [None, [w("b", 1, 1.2)], seg],
    ...       ["B", [w("c", 1.2, 1.4)], seg], ["A", [w("d", 1.4, 3)], seg]]
    >>> [(c, [x.text for x in ws]) for c, ws, _ in _absorb(ps, 2, 0.6)]
    [('A', ['a', 'b', 'c', 'd'])]
    >>> ps = [["A", [w("a", 0, 1)], seg], ["B", [w("Yes.", 1.2, 1.4)], other],
    ...       ["A", [w("d", 1.4, 3)], seg]]
    >>> [c for c, _, _ in _absorb(ps, 2, 0.6)]  # a whole segment of its own stays
    ['A', 'B', 'A']
    """
    if not pieces:
        return pieces
    clusters = [p[0] for p in pieces]
    for i, c in enumerate(clusters):
        if c is None:  # unassigned -> the previous assigned cluster, else the next one
            prev = next(
                (clusters[j] for j in range(i - 1, -1, -1) if clusters[j]), None
            )
            nxt = next(
                (clusters[j] for j in range(i + 1, len(clusters)) if clusters[j]), None
            )
            clusters[i] = prev or nxt
    pieces = [[c, ws, seg] for c, (_, ws, seg) in zip(clusters, pieces)]
    if max_words > 0:
        for i in range(1, len(pieces) - 1):
            before, here, after = pieces[i - 1], pieces[i], pieces[i + 1]
            start, end = _piece_span(here)
            if (
                before[0] == after[0] != here[0]
                and here[2] is before[2] is after[2]
                and here[1] != [None]
                and len(here[1]) <= max_words
                and end - start <= max_s
            ):
                here[0] = before[0]
    out: list[list] = []
    for p in pieces:
        if out and out[-1][0] == p[0] and out[-1][2] is p[2]:
            out[-1][1].extend(p[1])
        else:
            out.append([p[0], list(p[1]), p[2]])
    return out


def _piece_segment(cluster, words, seg: Segment, identities) -> Segment:
    ident = dict(identities.get(cluster, {})) if cluster else {}
    label = ident.pop("label", None) or cluster
    meta = {**dict(seg.meta), "cluster": cluster}
    if ident:
        meta["speaker_confidence"] = ident.pop("confidence", None)
        meta.update(ident)
    if words == [None]:
        return replace(seg, speaker=label, meta=meta)
    words = [replace(w, speaker=label) for w in words]
    timed = [w for w in words if w.span is not None]
    span = (
        TimeSpan(timed[0].span.start_ms, timed[-1].span.end_ms) if timed else seg.span
    )
    text = _join_words(w.text for w in words)
    return replace(
        seg, text=text, span=span, speaker=label, words=tuple(words), meta=meta
    )


def _join_words(texts: Iterable[str]) -> str:
    """Join word texts: Whisper words carry their own leading space, others do not.

    >>> _join_words([" Bonjour", " à", " tous."]), _join_words(["J", "'ai", "est", "-ce"])
    ('Bonjour à tous.', "J'ai est-ce")
    """
    texts = list(texts)
    if any(t.startswith(" ") for t in texts):
        return "".join(texts).strip()
    out = ""
    for t in (t.strip() for t in texts):
        out += t if (not out or t.startswith(CONTINUATION_PREFIXES)) else " " + t
    return out


#: Meta keys a speaker turn owns; the rest is the transcript's (kept per part on merge).
_TURN_META = (
    "cluster",
    "speaker_confidence",
    "person",
    "given",
    "seconds",
    "basis",
    "best",
)


def _merge_same_speaker(segments: list[Segment], gap_s: float) -> list[Segment]:
    def own(meta):
        return {k: v for k, v in meta.items() if k not in _TURN_META and k != "parts"}

    out: list[Segment] = []
    for seg in segments:
        prev = out[-1] if out else None
        if (
            prev is not None
            and prev.speaker == seg.speaker
            and prev.meta.get("cluster") == seg.meta.get("cluster")
            and prev.end is not None
            and seg.start is not None
            and seg.start - prev.end <= gap_s
        ):
            meta = dict(prev.meta)
            parts = list(
                meta.get("parts") or ([own(prev.meta)] if own(prev.meta) else [])
            )
            if own(seg.meta):
                parts.append(own(seg.meta))
            if parts:
                meta["parts"] = parts
            out[-1] = replace(
                prev,
                text=f"{prev.text} {seg.text}".strip(),
                span=TimeSpan(prev.span.start_ms, seg.span.end_ms),
                words=prev.words + seg.words,
                meta=meta,
            )
        else:
            out.append(seg)
    return out


# --------------------------------------------------------------------------------------
# the one call


def who_said_what(
    audio,
    *,
    transcript: Optional[Union[Transcript, str, os.PathLike]] = None,
    turns=None,
    diarizer: Optional[Diarizer] = None,
    identify: Optional[Identify] = None,
    labels: Optional[Mapping[str, Union[str, Mapping[str, Any]]]] = None,
    num_speakers: Optional[int] = None,
    min_speakers: Optional[int] = None,
    max_speakers: Optional[int] = None,
    sample_rate: Optional[int] = None,
    assign_options: Optional[Mapping[str, Any]] = None,
    **transcribe_options,
) -> Transcript:
    """A speaker-labelled transcript of ``audio``, made on this machine.

    Args:
        audio: The recording (path, URL, bytes, waveform).
        transcript: An existing transcript of it (a :class:`Transcript` or a file
            :meth:`Transcript.parse` reads, ideally with word times); default: transcribe
            with ``scribed.transcribe(audio, word_timestamps=True, **transcribe_options)``.
        turns: Existing diarization turns, or a who-said-what JSON (skip :func:`diarize`).
        diarizer: See :func:`diarize`.
        identify: ``(wav_path, turns) -> {cluster: {"label", "confidence", ...}}`` for
            the clusters it names (the rest get letters); voxy's
            ``voiceprints.identifier()`` matches enrolled voice prints.
        labels: Names for this transcript only, by cluster or label
            (``{"Speaker B": "Ada"}``, or ``{"S1": {"label": "Ada", "confidence": 0.6}}``).
        sample_rate: The sample rate of a numpy ``audio``.
        assign_options: Keyword arguments of :func:`assign_speakers`.
    """
    hints = _speaker_hints(num_speakers, min_speakers, max_speakers)
    if turns is not None and hints:
        warnings.warn("Speaker hints are ignored when turns are given", stacklevel=2)
    needs_wav = turns is None or identify is not None
    if transcript is not None and not isinstance(transcript, Transcript):
        transcript = Transcript.parse(
            transcript
        )  # a bad path fails before the long part
    wav_context = (
        mono_16k_wav(audio, sample_rate=sample_rate) if needs_wav else nullcontext()
    )
    with wav_context as wav:
        if turns is None:
            turns = (diarizer or pyannote_diarizer())(wav, **hints)
        turns = as_turns(turns)
        identities = dict((identify or letter_labels)(wav, turns))
    identities = apply_labels(complete_identities(identities, turns), labels)
    if transcript is None:
        import scribed

        transcribe_options.setdefault("word_timestamps", True)
        if sample_rate is not None:
            transcribe_options.setdefault("sample_rate", sample_rate)
        transcript = scribed.transcribe(audio, **transcribe_options)
    out = assign_speakers(transcript, turns, identities, **dict(assign_options or {}))
    return out.with_meta(turns=[[t.start, t.end, t.cluster] for t in turns])


def resolve_identify(
    ref: Union[None, str, Identify], **factory_kwargs
) -> Optional[Identify]:
    """An ``identify`` from a ``"module:factory"`` reference (called with ``factory_kwargs``).

    Lets a command line name an identifier that lives in another package without this
    one importing it: ``"voxy.voiceprints:identifier"``. A callable is returned as is.

    >>> resolve_identify("scribed.diarize:complete_identities.__call__") is not None
    Traceback (most recent call last):
      ...
    TypeError: complete_identities() missing 2 required positional arguments: 'identities' and 'turns'
    """
    if ref is None or callable(ref):
        return ref
    module, _, name = ref.partition(":")
    if not name:
        raise ValueError(f"An identify reference is 'module:factory', got {ref!r}")
    factory = importlib.import_module(module)
    for attr in name.split("."):
        factory = getattr(factory, attr)
    return factory(**factory_kwargs)


# --------------------------------------------------------------------------------------
# renderings


def _hms(seconds: Optional[float]) -> str:
    """``3723.6`` -> ``'01:02:04'`` (rounded to the second).

    >>> _hms(3723.6)
    '01:02:04'
    """
    if seconds is None:
        return "--:--:--"
    s = int(round(seconds))
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def _real(x) -> Optional[float]:
    return float(x) if isinstance(x, numbers.Real) and not isinstance(x, bool) else None


def turns_markdown(transcript: Transcript, *, confidence: bool = True) -> str:
    """One line per speaker turn: ``- [start - end] **Label** (confidence): text``.

    >>> seg = Segment("Hi.", TimeSpan.from_seconds(1, 2), speaker="Ada",
    ...               meta={"speaker_confidence": 0.81})
    >>> turns_markdown(Transcript.from_segments([seg]))
    '- [00:00:01 - 00:00:02] **Ada** (0.81): Hi.'
    """
    lines = []
    for seg in transcript.segments:
        if not seg.text.strip():
            continue
        conf = _real(seg.meta.get("speaker_confidence"))
        shown = f" ({conf:.2f})" if confidence and conf is not None else ""
        lines.append(
            f"- [{_hms(seg.start)} - {_hms(seg.end)}] **{seg.speaker or '?'}**{shown}: "
            f"{seg.text.strip()}"
        )
    return "\n".join(lines)


def jsonable(x):
    """``json.dumps(default=...)``: numpy scalars and arrays, paths, anything else as text."""
    if hasattr(x, "tolist"):
        return x.tolist()
    if isinstance(x, numbers.Real):
        return float(x)
    return str(x)


def turns_json(transcript: Transcript, *, words: bool = False) -> dict:
    """A dict for ``json.dumps(..., default=jsonable)``: identities, turns, one row per turn."""

    def row(seg: Segment) -> dict:
        out = {
            "start": seg.start,
            "end": seg.end,
            "speaker": seg.speaker,
            **{k: v for k, v in seg.meta.items() if k != "words"},
            "text": seg.text,
        }
        if words and seg.words:
            out["words"] = [
                {"text": w.text, "start": w.start, "end": w.end, "speaker": w.speaker}
                for w in seg.words
            ]
        return out

    return {
        "language": transcript.language,
        "duration": transcript.duration,
        "identities": transcript.meta.get("identities", {}),
        "turns": transcript.meta.get("turns", []),
        "segments": [row(s) for s in transcript.segments],
    }


def check_output_path(out: Union[str, os.PathLike]) -> Path:
    """``out`` as a path for :func:`write_outputs`, refused before any work if unusable."""
    out = Path(out)
    if out.suffix.lower() == ".md":
        raise ValueError(
            f"{out} is where the Markdown goes: name the JSON file (e.g. .json)"
        )
    if not out.parent.is_dir():
        raise ValueError(f"No folder {out.parent} to write {out.name} in")
    return out


def write_outputs(
    transcript: Transcript, out: Union[str, os.PathLike]
) -> tuple[Path, Path]:
    """Write ``out`` (JSON, :func:`turns_json`) and the Markdown beside it (``.md``)."""
    import json

    out = check_output_path(out)
    md = out.with_suffix(".md")
    out.write_text(
        json.dumps(
            turns_json(transcript), indent=2, ensure_ascii=False, default=jsonable
        ),
        encoding="utf-8",
    )
    md.write_text(turns_markdown(transcript) + "\n", encoding="utf-8")
    return out, md
