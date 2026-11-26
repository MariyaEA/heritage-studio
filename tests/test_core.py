import pipeline.core as core
from pipeline.core import *
def test_storyboard(): assert len(load()['shots'])==9
def test_hash(): assert digest({'a':1,'b':2})==digest({'b':2,'a':1})
def test_cache(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path); p=tmp_path/'a.txt'; calls=[]
    def f(x): calls.append(1); x.write_text('asset')
    cached('test',{'prompt':'a'},p,f); cached('test',{'prompt':'a'},p,f); assert len(calls)==1
    cached('test',{'prompt':'b'},p,f); assert len(calls)==2
    p.write_text('corrupt'); cached('test',{'prompt':'b'},p,f); assert len(calls)==3
def test_cached_retries_with_backoff(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path); sleeps=[]; monkeypatch.setattr(core.time,'sleep',lambda seconds: sleeps.append(seconds)); calls=[]
    def f(path):
        calls.append(1)
        if len(calls)<3: raise RuntimeError('transient')
        path.write_text('ok')
    cached('test',{'prompt':'a'},tmp_path/'a.txt',f,attempts=3); assert calls==[1,1,1]; assert sleeps==[1,2]
