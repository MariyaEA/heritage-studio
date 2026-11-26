from pathlib import Path

import pipeline.music as music
import pipeline.shots as shots
from pipeline.core import load


def test_shot_fallback_when_wan_missing(tmp_path,monkeypatch):
    board=load(); shot=next(item for item in board['shots'] if item['method']=='wan')
    monkeypatch.chdir(tmp_path)
    image=tmp_path/'frame.png'; image.write_bytes(b'not-used')
    calls=[]
    monkeypatch.setattr(shots,'ff',lambda *args: calls.append(args) or Path(args[-1]).write_bytes(b'clip'))
    monkeypatch.setattr(shots,'filehash',lambda path: 'imghash' if Path(path)==image else None)
    out=shots.generate(shot,image,2,320,180)
    assert out.name.endswith('_320x180.mp4')
    assert any('zoompan' in str(arg) for arg in calls[0])
    meta=out.with_suffix(out.suffix+'.json')
    assert meta.exists()


def test_music_fallback_when_ace_step_missing(tmp_path,monkeypatch):
    board=load()
    monkeypatch.chdir(tmp_path)
    out=music.generate(board,1.0)
    assert out.exists() and out.stat().st_size>0
    assert out.with_suffix(out.suffix+'.json').exists()
