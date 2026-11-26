from .core import *

def motion_clip_path(shot_id):
    for candidate in (Path('imports/wan')/f'{shot_id}.mp4', ROOT/'motion'/f'{shot_id}.mp4'):
        if candidate.exists() and candidate.stat().st_size>0: return candidate
    return None

def ken_burns_filter(shot,duration_s,width,height):
    frames=max(24,int(round(duration_s*24)))
    motion=(shot.get('motion_prompt') or '').lower()
    prompt=(shot.get('image_prompt') or '').lower()
    if 'pull-back' in motion or 'pull back' in motion:
        zoom=f"1.16-on*0.16/{frames}"; x="iw/2-(iw/zoom/2)"; y="ih/2-(ih/zoom/2)"
    elif 'pan' in motion:
        zoom="1.06"; x=f"(iw-iw/zoom)*on/{frames}"; y="ih/2-(ih/zoom/2)"
    elif 'pour' in motion or 'arc' in motion or 'pour' in prompt:
        zoom=f"1.04+on*0.10/{frames}"; x="iw/2-(iw/zoom/2)"; y=f"(ih-ih/zoom)*0.25+(ih-ih/zoom)*0.35*on/{frames}"
    elif 'ripple' in motion or 'wash' in prompt:
        zoom=f"1.02+on*0.06/{frames}"; x=f"iw/2-(iw/zoom/2)+20*sin(2*PI*on/{frames})"; y="ih/2-(ih/zoom/2)"
    elif 'smoke' in motion or 'embers' in motion or 'frankincense' in motion:
        zoom=f"1.03+on*0.07/{frames}"; x="iw/2-(iw/zoom/2)"; y=f"(ih-ih/zoom)*0.55-(ih-ih/zoom)*0.25*on/{frames}"
    else:
        zoom=f"1+on*0.10/{frames}"; x="iw/2-(iw/zoom/2)"; y="ih/2-(ih/zoom/2)"
    return f"scale=2400:-1,zoompan=z='{zoom}':x='{x}':y='{y}':d={frames}:s={width}x{height}:fps=24"

def generate(s,img,d,w,h,demo=False):
    external=motion_clip_path(s['id']); use=external is not None and not demo
    want_wan=s['method']=='wan' and not demo
    params={
        'id':s['id'],
        'image':filehash(img),
        'duration':d,
        'width':w,
        'height':h,
        'motion':s['motion_prompt'],
        'external':filehash(external) if use else None,
        'motion_engine':'import' if use else 'ffmpeg-ken-burns',
        'version':2,
    }
    def run(p):
        if use:
            source='Wan/AI motion import' if 'wan' in str(external).lower() else 'AI motion clip'
            print(f"{s['id']}: using {source} {external}",flush=True)
            ff('-stream_loop','-1','-i',external,'-t',d,'-vf',f'scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=24','-an','-c:v','libx264','-preset','medium','-pix_fmt','yuv420p',p)
        else:
            if want_wan:
                print(f"{s['id']}: FALLBACK ffmpeg-ken-burns (missing imports/wan/{s['id']}.mp4 or outputs/motion/{s['id']}.mp4); not real generated video",flush=True)
            else:
                print(f"{s['id']}: ffmpeg-ken-burns camera move ({s['motion_prompt']})",flush=True)
            ff('-i',img,'-vf',ken_burns_filter(s,d,w,h),'-t',d,'-an','-c:v','libx264','-preset','medium','-pix_fmt','yuv420p',p)
    model='wan-import' if use and 'wan' in str(external).replace('\\','/').lower() else ('motion-import' if use else 'ffmpeg-ken-burns')
    return cached('shot',params,ROOT/'shots'/f'{s["id"]}_{w}x{h}.mp4',run,model)
