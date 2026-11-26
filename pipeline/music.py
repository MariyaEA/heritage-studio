from .core import *
import math,wave,array
def generate(b,d,demo=False):
    source=Path('imports/score.wav'); use=source.exists() and not demo
    def run(p):
        if use:
            # Presence of imports/score.wav does not prove ACE-Step generated it.
            print(f'Music: using score import {source}',flush=True)
            ff('-stream_loop','-1','-i',source,'-t',d,'-ar',24000,'-ac',1,p); return
        print('Music: FALLBACK procedural-original-score (missing imports/score.wav); not ACE-Step output',flush=True)
        # Original deterministic synthesized motif, not ACE-Step output.
        rate=24000; notes=[146.83,174.61,196,220,261.63,220,196,174.61]; a=array.array('h')
        for i in range(int(d*rate)):
            t=i/rate; beat=t%0.75; f=notes[int(t/0.75)%len(notes)]; env=math.exp(-5*beat)*min(1,beat*100); fade=min(1,t/2,max(0,(d-t)/3)); a.append(int(1800*fade*(env*(math.sin(2*math.pi*f*t)+0.25*math.sin(4*math.pi*f*t))+0.2*math.sin(2*math.pi*73.415*t))))
        with wave.open(str(p),'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(a.tobytes())
    return cached('music',{'cue':b['music'],'duration':d,'source':filehash(source) if use else None},ROOT/'audio'/'score.wav',run,'score-import' if use else 'procedural-original-score')
