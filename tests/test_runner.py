import inspect

import pipeline.core as core
import pipeline.runner as runner
from pipeline.core import REQUIRED_FFMPEG_FILTERS, require_ffmpeg


def test_required_filters_cover_assembly():
    assert set(REQUIRED_FFMPEG_FILTERS)>=({'drawtext','subtitles','sidechaincompress','loudnorm','zoompan'})


def test_require_ffmpeg_reports_missing_filters(monkeypatch):
    monkeypatch.setattr(core,'ffmpeg_bin',lambda: 'ffmpeg')
    monkeypatch.setattr(core,'ffprobe_bin',lambda: 'ffprobe')
    monkeypatch.setattr(core.subprocess,'run',lambda *args,**kwargs: None)
    monkeypatch.setattr(core,'available_ffmpeg_filters',lambda: {'loudnorm','zoompan'})
    try:
        require_ffmpeg(('drawtext','subtitles','loudnorm'))
        raised=False
    except RuntimeError as exc:
        raised=True
        assert 'drawtext' in str(exc) and 'subtitles' in str(exc)
    assert raised


def test_runner_commands_include_separated_stages():
    source=inspect.getsource(runner.main)
    for command in ("'reference'","'keyframes'","'narration'","'film'","'assemble'","'radio'","'check-ffmpeg'","'validate'"):
        assert command in source
