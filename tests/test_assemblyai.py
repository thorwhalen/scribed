"""AssemblyAI replies turned into transcripts (a fake SDK, no network)."""

import sys
import types

import scribed
from scribed.base import TimeSpan


def _assemblyai_reply(monkeypatch, words):
    reply = types.SimpleNamespace(
        status="completed",
        error=None,
        text="hello there",
        words=words,
        utterances=None,
        language_code="en",
    )
    aai = types.SimpleNamespace(
        Transcriber=lambda api_key=None: types.SimpleNamespace(
            transcribe=lambda path, config=None: reply
        ),
        TranscriptionConfig=lambda **kw: kw,
    )
    monkeypatch.setitem(sys.modules, "assemblyai", aai)
    handle = scribed.services.assemblyai.with_api_key("fake")
    return handle.transcribe(b"RIFFfake")


def _aai_word(text, start, end):
    return types.SimpleNamespace(text=text, start=start, end=end, confidence=0.9)


def test_assemblyai_without_speakers_has_times_and_subtitles(monkeypatch):
    t = _assemblyai_reply(
        monkeypatch, [_aai_word("hello", 0, 900), _aai_word("there", 1000, 1500)]
    )
    assert t.segments[0].span == TimeSpan(0, 1500)
    assert "00:00:00,000 --> 00:00:01,500" in t.srt
    assert "hello there" in t.vtt


def test_assemblyai_with_no_words_stays_untimed(monkeypatch):
    assert _assemblyai_reply(monkeypatch, None).segments[0].span is None


def test_one_untimed_word_does_not_untime_the_segment(monkeypatch):
    words = [_aai_word("hello", 0, 900), _aai_word("there", None, None)]
    assert _assemblyai_reply(monkeypatch, words).segments[0].span == TimeSpan(0, 900)


def test_make_segment_spans_its_words_only_without_times():
    from scribed.make_backend import make_segment, make_word

    words = [make_word("a", start=1, end=2), make_word("b", start=2, end=3.5)]
    assert make_segment("a b", words=words).span == TimeSpan(1000, 3500)
    assert len(make_segment("a b", words=iter(words)).words) == 2
    assert make_segment("a b", start=0, end=9, words=words).span == TimeSpan(0, 9000)
    assert make_segment("a b", words=[make_word("a")]).span is None
