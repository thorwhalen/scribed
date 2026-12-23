"""Inputs that used to give a wrong transcript, or a crash, without a clear reason."""

import os
import sys
import types

import pytest

import scribed
from scribed import registry
from scribed.base import Segment, TimeSpan, Transcript
from scribed.services import ServiceHandle


# --- a transcript path that does not exist ----------------------------------------


@pytest.mark.parametrize(
    "name", ["missing.json", "no such dir/take 1.SRT", "a.TextGrid", "a.srt "]
)
def test_a_mistyped_transcript_name_is_refused(name):
    with pytest.raises(FileNotFoundError, match="No transcript file"):
        scribed.read_transcript(name)


def test_a_path_object_is_never_taken_as_text(tmp_path):
    for path in (tmp_path / "missing", tmp_path):  # no suffix; a folder
        with pytest.raises(FileNotFoundError):
            scribed.read_transcript(path)


def test_any_path_object_is_read(tmp_path):
    class Custom(os.PathLike):
        def __init__(self, name):
            self.name = name

        def __fspath__(self):
            return str(tmp_path / self.name)

    (tmp_path / "take").write_text("carl: Hello.")
    assert scribed.read_transcript(Custom("take")).speakers == ["carl"]
    (entry,) = os.scandir(tmp_path)
    assert scribed.read_transcript(entry).speakers == ["carl"]
    with pytest.raises(FileNotFoundError):
        scribed.read_transcript(Custom("missing"))


def test_text_that_mentions_a_file_is_still_text():
    assert scribed.read_transcript("carl: Hello.").text == "Hello."
    assert scribed.read_transcript("ned: open notes.txt\n").text == "open notes.txt"
    two = scribed.read_transcript("carl: Hi.\nned: see notes.txt")
    assert two.speakers == ["carl", "ned"]
    assert scribed.read_transcript("carl: a\0b").speakers == ["carl"]
    long = "word " * 1000 + "notes.txt"
    assert scribed.read_transcript(long).text == long


def test_who_said_what_reads_the_transcript_before_it_diarizes(tmp_path):
    pytest.importorskip("numpy")
    from scribed import diarize as d

    def diarizer(wav, **hints):
        raise AssertionError("diarized before the transcript was checked")

    wav = tmp_path / "take.wav"
    wav.write_bytes(scribed.make_backend.make_test_audio())
    with pytest.raises(FileNotFoundError, match="missing.json"):
        d.who_said_what(wav, transcript="missing.json", diarizer=diarizer)


# --- the sample rate of a waveform ------------------------------------------------


_LANGUAGE = {"language": {}}


def _heard_by(monkeypatch, load, *, param_map=_LANGUAGE):
    """Register a fake engine that records what ``load`` makes of its audio."""
    heard = []

    class Adapter(scribed.BaseTranscriberAdapter):
        def _transcribe(self, audio, **native):
            heard.append((load(audio), native))
            return Transcript.from_segments([Segment("hi", TimeSpan(0, 1000))])

    config = {"id": "fake-rate", "name": "fake-rate", "param_map": param_map}
    registry._discover_backends()
    adapter = Adapter(config)
    entry = {"config": config, "adapter": adapter}
    monkeypatch.setitem(registry._registry, "fake-rate", entry)
    handle = ServiceHandle("fake-rate", adapter=adapter)
    monkeypatch.setitem(scribed.services._handles, "fake-rate", handle)
    return heard


def _measured(data, sr):
    """``(seconds, peak)`` of a waveform."""
    return len(data) / sr, float(abs(data).max()) if len(data) else 0.0


def _as_a_file(audio):
    import soundfile as sf

    from scribed.util import audio_path

    with audio_path(audio) as p:
        return _measured(*sf.read(p))


def _decoded(audio):
    from scribed.util import to_waveform

    return _measured(*to_waveform(audio))


def _for_whisper(audio):
    from scribed.backends._whisper_common import to_waveform_16k

    return _measured(to_waveform_16k(audio), 16_000)


@pytest.mark.parametrize("load", [_as_a_file, _decoded, _for_whisper])
@pytest.mark.parametrize("rate", [8_000, 16_000, 48_000])
@pytest.mark.parametrize(
    "kind", ["mono", "stereo", "int16", ">i2", "int32", "uint8", "float16"]
)
def test_a_waveform_is_heard_at_its_own_rate(monkeypatch, recwarn, load, rate, kind):
    np = pytest.importorskip("numpy")
    pytest.importorskip("soundfile")
    wave = 0.1 * np.sin(np.linspace(0, 440 * 2 * np.pi, 2 * rate))
    if kind == "stereo":
        wave = np.stack([wave, wave], axis=1)
    elif kind == "uint8":
        wave = (wave * 128 + 128).astype(kind)
    elif kind == "float16":
        wave = wave.astype(kind)
    elif kind != "mono":
        info = np.iinfo(kind)
        wave = (wave * info.max).astype(kind)
    heard = _heard_by(monkeypatch, load)
    scribed.transcribe(wave, backend="fake-rate", sample_rate=rate)
    ((measured, native),) = heard
    assert measured == pytest.approx((2, 0.1), abs=0.01)
    assert "sample_rate" not in native
    assert not [w for w in recwarn if "sample_rate" in str(w.message)]


@pytest.mark.parametrize("param_map", [{"sample_rate": {}}, None])
def test_an_engine_that_takes_sample_rate_still_gets_it(monkeypatch, param_map):
    np = pytest.importorskip("numpy")
    heard = _heard_by(monkeypatch, type, param_map=param_map)
    scribed.transcribe(np.zeros(100), backend="fake-rate", sample_rate=48_000)
    assert heard == [(np.ndarray, {"sample_rate": 48_000})]


def test_who_said_what_transcribes_a_waveform_at_its_rate(monkeypatch):
    np = pytest.importorskip("numpy")
    pytest.importorskip("soundfile")
    from scribed import diarize as d

    heard = _heard_by(monkeypatch, _as_a_file, param_map={"word_timestamps": {}})
    turns = [(0.0, 2.0, "S1")]
    d.who_said_what(
        np.zeros(96_000, dtype="float32"),
        sample_rate=48_000,
        turns=turns,
        backend="fake-rate",
    )
    assert heard[0][0][0] == pytest.approx(2)


@pytest.mark.parametrize("load", [_as_a_file, _decoded])
def test_a_64_bit_waveform_is_refused_not_silenced(monkeypatch, load):
    np = pytest.importorskip("numpy")
    pytest.importorskip("soundfile")
    _heard_by(monkeypatch, load)
    mono = np.full((1600, 2), 8192, dtype="int16").sum(axis=1, dtype="int64") // 2
    with pytest.raises(ValueError, match="int64.*astype"):
        scribed.transcribe(mono, backend="fake-rate", sample_rate=48_000)


@pytest.mark.parametrize("dtype", ["float32", "int16"])
def test_whispercpp_is_given_16_khz_which_is_all_it_takes(monkeypatch, dtype):
    np = pytest.importorskip("numpy")
    sf = pytest.importorskip("soundfile")
    heard = []

    class Model:
        def __init__(self, size):
            pass

        def transcribe(self, path, **options):
            data, sr = sf.read(path)
            heard.append((sr, *_measured(data, sr), options))
            return []

    fake = types.SimpleNamespace(Model=Model)
    monkeypatch.setitem(sys.modules, "pywhispercpp", types.SimpleNamespace(model=fake))
    monkeypatch.setitem(sys.modules, "pywhispercpp.model", fake)
    adapter = scribed.services.whispercpp.adapter.with_config()
    wave = 0.1 * np.sin(np.linspace(0, 440 * 2 * np.pi, 96_000))
    if dtype == "int16":
        wave = wave * 32767
    adapter.transcribe(wave.astype(dtype), sample_rate=48_000)
    ((sr, seconds, peak, options),) = heard
    assert sr == 16_000 and seconds == 2
    assert peak == pytest.approx(0.1, abs=0.01)
    assert "sample_rate" not in options


def test_an_integer_waveform_is_scaled_for_the_diarizer_too():
    np = pytest.importorskip("numpy")
    sf = pytest.importorskip("soundfile")
    from scribed.diarize import mono_16k_wav

    with mono_16k_wav(np.full(1600, 8192, dtype="int16"), sample_rate=16_000) as wav:
        assert sf.read(wav)[0].max() == pytest.approx(0.25, abs=1e-3)
