"""Tests for scribed.diarize: turns onto words, labels, the one call, and (opt-in) pyannote.

The end-to-end test makes a two-voice recording with macOS ``say`` (synthetic, no
person's voice) and runs the real pyannote diarizer; it needs the isolated
environment and ``$HF_TOKEN``, so it runs only with ``SCRIBED_TEST_PYANNOTE=1``.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from scribed import Segment, TimeSpan, Transcript, Word
from scribed import diarize as d


def _w(text, start, end):
    return Word(text, TimeSpan.from_seconds(start, end))


def _transcript():
    words = (
        _w(" Hello", 0.0, 0.4),
        _w(" there.", 0.5, 1.0),
        _w(" Hi", 1.6, 1.9),
        _w(" Ada.", 2.0, 2.4),
        _w(" How", 3.0, 3.3),
        _w(" are", 3.4, 3.6),
        _w(" you?", 3.7, 4.0),
    )
    return Transcript.from_segments(
        [Segment("Hello there. Hi Ada. How are you?", TimeSpan.from_seconds(0, 4), words=words)],
        language="en",
    )


TURNS = [(0.0, 1.2, "S0"), (1.5, 2.6, "S1"), (2.9, 4.1, "S0")]


def test_assign_speakers_cuts_at_changes():
    t = d.assign_speakers(_transcript(), TURNS)
    assert [(s.speaker, s.text) for s in t] == [
        ("Speaker A", "Hello there."),
        ("Speaker B", "Hi Ada."),
        ("Speaker A", "How are you?"),
    ]
    assert all(w.speaker == "Speaker B" for w in t.segments[1].words)
    assert t.segments[0].meta["cluster"] == "S0"


def test_merge_gap_joins_same_speaker():
    turns = [(0.0, 1.2, "S0"), (2.9, 4.1, "S0"), (1.5, 2.6, "S0")]
    t = d.assign_speakers(_transcript(), turns, merge_gap_s=10)
    assert len(t.segments) == 1 and t.segments[0].speaker == "Speaker A"


def test_word_outside_any_turn_joins_its_neighbour():
    t = d.assign_speakers(_transcript(), [(0.0, 0.45, "S0")], nearest_s=0.3, merge_gap_s=None)
    assert {s.speaker for s in t} == {"Speaker A"}  # far words join the piece before
    t = d.assign_speakers(_transcript(), [], merge_gap_s=None)
    assert {s.speaker for s in t} == {None}  # no turns at all: nobody


def test_elision_never_cut_and_wobbles_absorbed():
    words = (_w("J", 0.0, 0.2), _w("'ai", 0.2, 0.5), _w("dit", 0.5, 0.9),
             _w("oui", 0.95, 1.0), _w("non.", 1.0, 1.6))
    tr = Transcript.from_segments([Segment("", TimeSpan.from_seconds(0, 1.6), words=words)])
    turns = [(0.0, 0.19, "S0"), (0.19, 0.6, "S1"), (0.6, 0.93, "S0"), (0.93, 1.02, "S1"), (1.02, 2, "S0")]
    t = d.assign_speakers(tr, turns)
    assert [(s.speaker, s.text) for s in t] == [("Speaker A", "J'ai dit oui non.")]
    t = d.assign_speakers(tr, turns, absorb_words=0)
    assert [s.text for s in t] == ["J'ai dit", "oui", "non."]


def test_identities_and_per_transcript_labels():
    ids = {"S0": {"label": "Dora", "confidence": 0.8, "person": "p-1"},
           "S1": {"label": "Speaker A", "confidence": None}}
    ids = d.apply_labels(ids, {"Speaker A": "Carl"})
    t = d.assign_speakers(_transcript(), TURNS, ids)
    assert [s.speaker for s in t] == ["Dora", "Carl", "Dora"]
    assert t.segments[0].meta["speaker_confidence"] == 0.8
    assert t.segments[0].meta["person"] == "p-1"
    assert t.segments[1].meta["given"] is True
    md = d.turns_markdown(t)
    assert md.splitlines()[0] == "- [00:00:00 - 00:00:01] **Dora** (0.80): Hello there."
    with pytest.raises(ValueError, match="names no speaker"):
        d.apply_labels(ids, {"Speaker Z": "Eve"})


def test_untimed_words_are_kept():
    words = (_w("hello", 0.0, 0.4), Word("big"), _w("world", 0.9, 1.3))
    tr = Transcript.from_segments([Segment("hello big world", TimeSpan.from_seconds(0, 1.3), words=words)])
    t = d.assign_speakers(tr, [(0, 2, "S0")])
    assert [s.text for s in t] == ["hello big world"]


def test_a_short_segment_of_its_own_is_not_absorbed():
    segs = [
        Segment("I think so", TimeSpan.from_seconds(0, 1.0), words=(_w("I", 0, .2), _w("think", .3, .6), _w("so", .7, 1.0))),
        Segment("No.", TimeSpan.from_seconds(1.1, 1.4), words=(_w("No.", 1.1, 1.4),)),
        Segment("and then", TimeSpan.from_seconds(1.5, 2.2), words=(_w("and", 1.5, 1.8), _w("then", 1.9, 2.2))),
    ]
    turns = [(0, 1.05, "S0"), (1.05, 1.45, "S1"), (1.45, 3, "S0")]
    t = d.assign_speakers(Transcript.from_segments(segs), turns)
    assert [(s.speaker, s.text) for s in t] == [
        ("Speaker A", "I think so"), ("Speaker B", "No."), ("Speaker A", "and then")]


def test_a_reply_opening_a_merged_segment_is_not_absorbed():
    segs = [
        Segment("Done?", TimeSpan.from_seconds(0, 0.6), words=(_w("Done?", 0, .6),)),
        Segment("Yes. So next", TimeSpan.from_seconds(0.8, 2.2),
                words=(_w("Yes.", .8, 1.1), _w("So", 1.4, 1.6), _w("next", 1.7, 2.2))),
    ]
    turns = [(0, 0.7, "S0"), (0.75, 1.2, "S1"), (1.3, 3, "S0")]
    t = d.assign_speakers(Transcript.from_segments(segs), turns)
    assert [(s.speaker, s.text) for s in t] == [
        ("Speaker A", "Done?"), ("Speaker B", "Yes."), ("Speaker A", "So next")]


def test_merge_keeps_each_parts_meta():
    segs = [Segment("a", TimeSpan.from_seconds(0, 1), meta={"id": 1}),
            Segment("b", TimeSpan.from_seconds(1.2, 2), meta={"id": 2})]
    t = d.assign_speakers(Transcript.from_segments(segs), [(0, 2, "S0")])
    assert len(t.segments) == 1 and t.segments[0].meta["parts"] == [{"id": 1}, {"id": 2}]


def test_numpy_confidences_render_and_serialise(tmp_path):
    np = pytest.importorskip("numpy")
    ids = {"S0": {"label": "Ada", "confidence": np.float32(0.75)}}
    t = d.assign_speakers(_transcript(), [(0, 5, "S0")], ids)
    assert "(0.75)" in d.turns_markdown(t)
    js, md = d.write_outputs(t, tmp_path / "out.json")
    assert json.loads(js.read_text())["identities"]["S0"]["confidence"] == 0.75
    assert md.read_text().startswith("- [")
    with pytest.raises(ValueError):
        d.write_outputs(t, tmp_path / "out.md")


def test_who_said_what_with_fakes(tmp_path):
    audio = tmp_path / "a.wav"
    _write_silence(audio, seconds=5)
    seen = {}

    def diarizer(wav, **options):
        seen["options"] = options
        return TURNS

    def identify(wav, turns):
        seen["wav_exists"] = os.path.exists(wav)
        return {"S0": {"label": "Ada", "confidence": 0.9}, "S1": {"label": "Carl", "confidence": 0.7}}

    t = d.who_said_what(
        str(audio), transcript=_transcript(), diarizer=diarizer, identify=identify,
        max_speakers=3,
    )
    assert seen == {"options": {"max_speakers": 3}, "wav_exists": True}
    assert [s.speaker for s in t] == ["Ada", "Carl", "Ada"]
    payload = d.turns_json(t)
    json.dumps(payload)  # JSON-ready
    assert payload["turns"][1] == [1.5, 2.6, "S1"]
    # its JSON is a turns input again; with given turns and no identify, no audio is read
    again = d.who_said_what("missing.wav", transcript=_transcript(), turns=payload)
    assert [s.speaker for s in again] == ["Speaker A", "Speaker B", "Speaker A"]


def test_identify_names_some_clusters_letters_the_rest(tmp_path):
    audio = tmp_path / "a.wav"
    _write_silence(audio, seconds=5)
    t = d.who_said_what(
        str(audio), transcript=_transcript(), turns=TURNS,
        identify=lambda wav, turns: {"S1": {"label": "Ada", "confidence": 0.9}},
    )
    assert [s.speaker for s in t] == ["Speaker A", "Ada", "Speaker A"]


def test_pyannote_diarizer_builds_one_worker_per_spec(monkeypatch, tmp_path):
    import types

    built, calls = [], []

    class Worker:
        def __init__(self, python, adapter, *, init, env):
            assert not set(env) & set(d.HF_TOKEN_ENV_VARS)  # inherited at start instead
            built.append((python, init["model"], env["HF_HOME"]))

        def call(self, name, **kw):
            calls.append((name, kw))
            return {"turns": [[0, 1, "S0"]]}

        def close(self):
            pass

    isolated = types.SimpleNamespace(
        EnvSpec=lambda *a, **k: (a, k), ensure_env=lambda spec, path: f"{path}/bin/python", Worker=Worker
    )
    monkeypatch.setitem(sys.modules, "ps", types.SimpleNamespace(isolated=isolated))
    monkeypatch.setenv(d.DATA_DIR_ENV_VAR, str(tmp_path))
    monkeypatch.setenv("HF_TOKEN", "hf-test")  # or the env= assert passes on any code
    d.close_diarizers()
    diarizer = d.pyannote_diarizer()
    assert diarizer("a.wav", num_speakers=2) == [d.Turn(0.0, 1.0, "S0")]
    diarizer("b.wav")
    assert len(built) == 1 and Path(built[0][0].rsplit("/bin/", 1)[0]).parts[-2:] == ("envs", "pyannote")
    assert calls[0][1]["num_speakers"] == 2
    with pytest.raises(ValueError, match="requirements="):
        d.pyannote_diarizer(model="someone/else")
    d.close_diarizers()


def test_a_corrected_token_is_used_by_the_next_start_of_the_worker(monkeypatch, tmp_path):
    from functools import partial

    isolated = pytest.importorskip("ps.isolated")
    seen = []

    def spawn(argv, *, env, **_):
        seen.append(env.get("HF_TOKEN"))
        raise OSError("no process in tests")

    monkeypatch.setattr(isolated, "ensure_env", lambda spec, path: sys.executable)
    monkeypatch.setattr(isolated, "Worker", partial(isolated.Worker, spawn=spawn))
    monkeypatch.setenv(d.DATA_DIR_ENV_VAR, str(tmp_path))
    d.close_diarizers()
    diarizer = d.pyannote_diarizer()
    for token in ("wrong", "good"):
        monkeypatch.setenv("HF_TOKEN", token)
        with pytest.raises(OSError):
            diarizer("a.wav")
    d.close_diarizers()
    assert seen == ["wrong", "good"]


def test_cli_parse_labels():
    from scribed.tools import parse_labels

    assert parse_labels("Speaker A=Ada,S1 = Carl") == {"Speaker A": "Ada", "S1": "Carl"}
    assert parse_labels("S0=a@b.c") == {"S0": "a@b.c"}
    for bad in ("S0=Ada@nan", "S0=Ada@60"):
        with pytest.raises(ValueError):
            parse_labels(bad)
    with pytest.raises(ValueError):
        parse_labels("Speaker A")


def _write_silence(path, *, seconds):
    import wave

    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x00\x00" * 16000 * seconds)


# --- opt-in: the real pyannote diarizer on synthetic voices -------------------------


def make_two_voice_wav(path, *, voices=("Samantha", "Daniel"), turns=4):
    """A recording alternating two macOS ``say`` voices, with pauses; returns the turn texts."""
    tmp = path.parent
    lines = [
        "The quarterly numbers look better than we expected this time.",
        "I agree, and the garden needs watering before the weekend.",
        "We can schedule the data export for the second week of January.",
        "That works for me, as long as the backups are verified first.",
    ]
    parts = []
    for i in range(turns):
        aiff = tmp / f"t{i}.aiff"
        subprocess.run(["say", "-v", voices[i % 2], "-o", str(aiff), lines[i % len(lines)]], check=True)
        parts.append(aiff)
    filt = "".join(f"[{i}:a]apad=pad_dur=0.8[a{i}];" for i in range(len(parts)))
    filt += "".join(f"[a{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1"
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for p in parts:
        cmd += ["-i", str(p)]
    cmd += ["-filter_complex", filt, "-ac", "1", "-ar", "16000", str(path)]
    subprocess.run(cmd, check=True)
    return [voices[i % 2] for i in range(turns)]


needs_pyannote = pytest.mark.skipif(
    not (
        os.environ.get("SCRIBED_TEST_PYANNOTE")
        and sys.platform == "darwin"
        and shutil.which("say")
        and shutil.which("ffmpeg")
    ),
    reason="opt-in (SCRIBED_TEST_PYANNOTE=1): needs macOS say, ffmpeg, the pyannote env and HF_TOKEN",
)


@needs_pyannote
def test_pyannote_separates_two_synthetic_voices(tmp_path):
    wav = tmp_path / "two.wav"
    order = make_two_voice_wav(wav)
    turns = d.diarize(str(wav), num_speakers=2)
    d.close_diarizers()
    assert len({t.cluster for t in turns}) == 2
    # the cluster speaking in each scripted turn alternates like the voices
    total = sum(t.duration for t in turns)
    assert total > 5
    firsts = [d._turn_for(a, a + 0.5, turns, 1.0).cluster for a in _turn_starts(turns, len(order))]
    assert firsts[0] != firsts[1] and firsts[0] == firsts[2]


def _turn_starts(turns, n):
    starts, last = [], None
    for t in turns:
        if t.cluster != last:
            starts.append(t.start + 0.1)
            last = t.cluster
    return starts[:n]
