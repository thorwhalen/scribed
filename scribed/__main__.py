# PYTHON_ARGCOMPLETE_OK
"""scribed command-line interface.

Exposes the tools in :mod:`scribed.tools` as subcommands via ``cw``::

    scribed transcribe talk.mp3 --backend faster-whisper --output srt
    scribed backends --capability diarize
    scribed find --local --free --diarization
    scribed info deepgram
    scribed scaffold speechmatics
    scribed validate faster-whisper
    scribed status

The CLI dependency (``cw``) is optional — ``import scribed`` stays dependency-free.
Install it with ``pip install 'scribed[cli]'``.

``cw.mk_parser`` returns a plain :class:`argparse.ArgumentParser`, and ``cw.run``
offers it to ``argcomplete`` before parsing, so the ``PYTHON_ARGCOMPLETE_OK`` marker
above keeps working with no adapter.
"""

import codecs


def _write_redirected_output_as_utf8(stream) -> None:
    """Switch a piped or redirected ``stream`` to UTF-8 when it is something else.

    On Windows it gets a code page (cp1252, cp850), which cannot encode help marks or
    most of the world's text: printing raised, and replacing characters would lose a
    transcript. A console is left alone (Python already writes Unicode to it).
    """
    reconfigure = getattr(stream, "reconfigure", None)  # absent on stand-ins
    if reconfigure is None or stream.isatty():
        return
    if codecs.lookup(stream.encoding).name != "utf-8":
        reconfigure(encoding="utf-8")


def main() -> None:
    import sys

    _write_redirected_output_as_utf8(sys.stdout)
    try:
        import cw
    except ImportError:  # pragma: no cover - exercised only without the extra
        sys.exit(
            "The scribed CLI requires 'cw'. Install it with: pip install 'scribed[cli]'"
        )

    from scribed.tools import _dispatch_funcs

    parser = cw.mk_parser(_dispatch_funcs)
    raise SystemExit(cw.run(parser))


if __name__ == "__main__":
    main()
