from .core import *

def audio_mix_mode():
    """Default duck keeps narration intelligible. Set HERITAGE_AUDIO_MIX=fixed for a static bed."""
    mode=(os.environ.get('HERITAGE_AUDIO_MIX') or 'duck').strip().lower()
    return 'fixed' if mode=='fixed' else 'duck'

def audio_filter_complex(mode=None):
    mode=audio_mix_mode() if mode is None else mode
    if mode=='fixed':
        return '[1:a][2:a]amix=inputs=2:duration=first:weights=1 0.22:normalize=0,loudnorm=I=-14:TP=-1:LRA=11[a]'
    return '[1:a]asplit=2[v][side];[2:a][side]sidechaincompress=threshold=0.02:ratio=6:attack=300:release=1500[m];[v][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1:LRA=11[a]'

def concat(paths,out,video=False):
    listing=out.with_suffix('.txt'); listing.write_text('\n'.join("file '"+str(p.resolve()).replace("'","'\\''")+"'" for p in paths)); ff('-f','concat','-safe',0,'-i',listing,'-c','copy',out)
def assemble(b,voices,images,ds,score,w,h,radio=False,demo=False):
    from .shots import generate
    clips=[]; audio=[]; subs=[]; t=0
    def stamp(t):
        ms=round(t*1000); return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    for i,(s,v,d) in enumerate(zip(b['shots'],voices,ds)):
        a=ROOT/'audio'/f'{s["id"]}_pad.wav'; ff('-i',v,'-af','apad','-t',d,'-ar',24000,'-ac',1,a); audio.append(a)
        if radio:
            clip=ROOT/'shots'/f'radio_{i}.mp4'; clip.parent.mkdir(exist_ok=True); ff('-f','lavfi','-i',f'color=black:s={w}x{h}:r=24','-t',d,'-c:v','libx264','-pix_fmt','yuv420p',clip)
        else: clip=generate(s,images[i],d,w,h,demo)
        clips.append(clip); subs.append(f'{i+1}\n{stamp(t)} --> {stamp(t+d)}\n{s["subtitle_en"]}\n'); t+=d
    end=b['end_card']['duration']; card=ROOT/'shots'/f'end_{w}x{h}.mp4'; ff('-f','lavfi','-i',f'color=black:s={w}x{h}:r=24','-t',end,'-vf',f"drawtext=text='{'TEST FIXTURE' if demo else 'Made with AI'}':fontcolor=white:fontsize={max(20,w//20)}:x=(w-tw)/2:y=(h-th)/2",'-c:v','libx264','-pix_fmt','yuv420p',card); clips.append(card)
    silence=ROOT/'audio'/'end.wav'; ff('-f','lavfi','-i','anullsrc=r=24000:cl=mono','-t',end,silence); audio.append(silence)
    tag='radio' if radio else f'{w}x{h}'; video=ROOT/f'video_{tag}.mp4'; voice=ROOT/f'voice_{tag}.wav'; concat(clips,video); concat(audio,voice); srt=ROOT/f'{tag}.srt'; srt.write_text('\n'.join(subs)); out=ROOT/'final'/f'{tag}.mp4'; out.parent.mkdir(exist_ok=True)
    filt=audio_filter_complex(); args=['-i',video,'-i',voice,'-i',score,'-filter_complex',filt,'-map','0:v','-map','[a]'];
    if not radio: args+=['-vf',f"subtitles={srt}:force_style='FontSize=16,MarginV=30,Alignment=2'"]
    ff(*args,'-c:v','libx264','-preset','ultrafast','-c:a','aac','-pix_fmt','yuv420p','-shortest',out); return out
