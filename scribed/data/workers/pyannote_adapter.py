"""pyannote speaker diarization, run inside scribed's isolated ``pyannote`` environment.

A ``ps.isolated`` adapter file: it imports nothing from scribed. ``load`` builds the
pipeline once; ``diarize`` answers ``{"turns": [[start, end, cluster], ...]}`` for a
16 kHz mono WAV (read with soundfile, so torchaudio's decoders are never needed).
"""

import os


def load(
    model,
    device=None,
    threads=None,
    token_env_vars=("HF_TOKEN",),
    embedding_batch_size=None,
    segmentation_batch_size=None,
):
    import torch
    from pyannote.audio import Pipeline

    if threads:
        torch.set_num_threads(int(threads))
    token = next((os.environ[v] for v in token_env_vars if os.environ.get(v)), None)
    import inspect

    # pyannote 4 takes ``token``; 3.x only ``use_auth_token``
    params = inspect.signature(Pipeline.from_pretrained).parameters
    keyword = "token" if "token" in params else "use_auth_token"
    pipeline = Pipeline.from_pretrained(model, **{keyword: token})
    if pipeline is None:  # pyannote returns None (and logs why) on a gated model
        raise RuntimeError(
            f"Could not load {model!r}: accept its terms on huggingface.co with the "
            f"account of the token in {' or '.join(token_env_vars)}"
        )
    # pyannote 3.1 embeds one chunk at a time by default: hours on a CPU for a meeting
    if embedding_batch_size:
        pipeline.embedding_batch_size = int(embedding_batch_size)
    if segmentation_batch_size:
        pipeline.segmentation_batch_size = int(segmentation_batch_size)
    if not device:  # the fastest this machine has
        mps = getattr(torch.backends, "mps", None)
        device = (
            "cuda"
            if torch.cuda.is_available()
            else ("mps" if mps is not None and mps.is_available() else "cpu")
        )
    pipeline.to(torch.device(device))
    return {"pipeline": pipeline}


def diarize(state, audio, num_speakers=None, min_speakers=None, max_speakers=None):
    import soundfile as sf
    import torch

    data, sample_rate = sf.read(audio, dtype="float32", always_2d=True)
    waveform = torch.from_numpy(data.mean(axis=1)).unsqueeze(0)
    options = {
        k: v
        for k, v in (
            ("num_speakers", num_speakers),
            ("min_speakers", min_speakers),
            ("max_speakers", max_speakers),
        )
        if v is not None
    }
    output = state["pipeline"](
        {"waveform": waveform, "sample_rate": sample_rate}, **options
    )
    # pyannote 4 returns a DiarizeOutput; 3.x the Annotation itself
    annotation = getattr(output, "speaker_diarization", output)
    turns = [
        [round(float(seg.start), 3), round(float(seg.end), 3), str(label)]
        for seg, _, label in annotation.itertracks(yield_label=True)
    ]
    return {"turns": turns}
