import argparse
from .core import *
from . import narration,keyframes,music,assemble

def shot_durations(board,voices,adaptive=True):
    """Map each shot to a timeline length. Adaptive uses measured narration when longer than the storyboard floor."""
    if adaptive:
        return [max(shot['duration'],round(duration(voice)+0.5,2)) for shot,voice in zip(board['shots'],voices)]
    return [float(shot['duration']) for shot in board['shots']]

def _voices_and_score(board,demo):
    voices=[narration.generate(shot,demo) for shot in board['shots']]
    adaptive=(os.environ.get('HERITAGE_SHOT_DURATION') or 'adaptive').strip().lower()!='fixed'
    durations=shot_durations(board,voices,adaptive=adaptive)
    total=sum(durations)+board['end_card']['duration']
    if total>90: raise ValueError(f'Narration needs {total}s; revise pacing or storyboard before rendering.')
    score=music.generate(board,total,demo)
    return voices,durations,score

def _assemble_all(board,voices,images,durations,score,command,demo,draft):
    if command=='radio': sizes=[(320,180)]
    elif demo: sizes=[(320,180),(180,320)]
    elif draft: sizes=[(640,360),(360,640)]
    else: sizes=[(1920,1080),(1080,1920)]
    outputs=[]
    for width,height in sizes:
        out=assemble.assemble(board,voices,images,durations,score,width,height,command=='radio',demo)
        print(out); outputs.append(out)
    return outputs

def main():
    parser=argparse.ArgumentParser(description='Heritage Studio film pipeline')
    parser.add_argument('command',choices=['validate','reference','keyframes','narration','radio','film','assemble','check-ffmpeg'])
    parser.add_argument('--demo',action='store_true')
    parser.add_argument('--draft',action='store_true')
    args=parser.parse_args()
    if args.command=='check-ffmpeg':
        info=require_ffmpeg(); print('FFmpeg OK:',info['ffmpeg']); print('ffprobe OK:',info['ffprobe']); print('filters:',', '.join(info['filters'])); return
    board=load(); print('Storyboard valid')
    if args.command=='validate': return
    if args.demo:
        # Separate fixture workspace; never overwrite production assets/logs.
        os.makedirs('demo',exist_ok=True); os.chdir('demo')
    if args.command=='reference':
        print(keyframes.generate_master(board,args.demo)); return
    if args.command=='keyframes':
        master,images=keyframes.generate_all(board,args.demo)
        print(master)
        for path in images: print(path)
        return
    if args.command=='narration':
        for shot in board['shots']:
            path=narration.generate(shot,args.demo)
            print(path)
        return
    require_ffmpeg()
    voices,durations,score=_voices_and_score(board,args.demo)
    if args.command in {'film','assemble'}:
        if args.command=='assemble':
            master=ROOT/'keyframes'/'mother_room.png'
            images=[ROOT/'keyframes'/f'{shot["id"]}.png' for shot in board['shots']]
            missing=[str(path) for path in [master,*images] if not path.exists()]
            if missing: raise FileNotFoundError('Missing keyframes for assemble: '+', '.join(missing))
            print(master)
        else:
            master,images=keyframes.generate_all(board,args.demo)
            print(master)
    else:
        images=[None]*len(voices)
    _assemble_all(board,voices,images,durations,score,'film' if args.command=='assemble' else args.command,args.demo,args.draft)

if __name__=='__main__': main()
