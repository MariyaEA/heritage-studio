from .core import *
import io,requests,base64
from PIL import Image,ImageDraw

MASTER_ID='mother_room'
INSPIRATION_DIR=Path('references')
FLUX_INPUT_MAX=511
FLUX_MAX_REFERENCES=4
IMAGE_SUFFIXES={'.png','.jpg','.jpeg','.webp'}
KEYFRAME_CACHE_VERSION=2

SHOT_DIRECTIONS={
    'S01':'Wide establishing shot of the sunlit coffee-ceremony room. Fresh ketema grass on the floor, jebena and cups visible, mother seated mid-frame, calm morning mood, space around her, clean uncluttered composition.',
    'S02':'Tight close-up of the mother\'s hands washing bright green coffee beans in a shallow bowl of water. Water ripples and wet beans sharp in focus. Face mostly out of frame. Clean sensory detail.',
    'S03':'Medium shot of the mother roasting coffee beans in a metal pan over charcoal embers. Soft rising roast smoke, warm ember glow on her face and white dress, clear action, uncluttered background.',
    'S04':'Medium close-up of the mother gently wafting roast smoke toward the camera with her hands, soft smile, invitation feeling, smoke catching window light, face clearly readable.',
    'S05':'Insert close-up of frankincense smoke curling from a small burner beside a black clay jebena. Shallow depth of field, elegant smoke trails, no busy background.',
    'S06':'Hero close-up of dark coffee pouring in a high arc from a black jebena spout into a patterned sini cup. Hand and pot sharp, cups on rekebot, clean dramatic pour.',
    'S07':'Close-up of several patterned sini cups on a rekebot tray, steam rising, warm wood and cloth texture, intimate still life, no clutter.',
    'S08':'Medium close-up of the mother holding a small sini cup near her heart, warm gentle smile, eye contact soft, emotional thesis, clean portrait framing.',
    'S09':'Wide shot of the same sunlit room at the end of the ceremony, mother and setup smaller in frame, lingering feeling of home, soft pull-back composition, tidy space.',
}

def flux_model(demo=False):
    return 'fixture-image' if demo else os.getenv('FLUX_MODEL','@cf/black-forest-labs/flux-2-klein-4b')

def supports_reference_images(model):
    name=(model or '').lower()
    return any(token in name for token in ('klein','flux-2-dev','flux.2'))

def _is_detail_name(name):
    return any(token in name.lower() for token in ('pour','cup','detail','copy','sini','jebena'))

def inspiration_paths():
    if not INSPIRATION_DIR.exists(): return []
    paths=[path for path in INSPIRATION_DIR.iterdir() if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES]
    # Character/room inspiration first; pour/detail second.
    return sorted(paths,key=lambda path:(1 if _is_detail_name(path.name) else 0,path.name.lower()))

def detail_inspiration_paths():
    preferred=[path for path in inspiration_paths() if _is_detail_name(path.name)]
    return preferred or inspiration_paths()

def prepare_flux_input(path):
    """Resize so both edges are under 512px, as required by Workers AI FLUX.2 klein."""
    source=Path(path)
    with Image.open(source) as image:
        rgb=image.convert('RGB'); width,height=rgb.size
        longest=max(width,height)
        if longest>FLUX_INPUT_MAX:
            scale=FLUX_INPUT_MAX/float(longest)
            rgb=rgb.resize((max(1,int(round(width*scale))),max(1,int(round(height*scale)))),Image.Resampling.LANCZOS)
        buffer=io.BytesIO(); rgb.save(buffer,format='PNG'); return buffer.getvalue(),rgb.size

def reference_payload(paths):
    prepared=[]; hashes=[]; sizes=[]
    for index,path in enumerate(list(paths)[:FLUX_MAX_REFERENCES]):
        if path is None: continue
        path=Path(path)
        if not path.exists(): raise FileNotFoundError(path)
        data,size=prepare_flux_input(path)
        prepared.append((f'input_image_{index}',path.name,data))
        hashes.append(filehash(path))
        sizes.append({'name':path.name,'upload_w':size[0],'upload_h':size[1]})
    return prepared,hashes,sizes

def clean_look_guidance():
    return (
        ' Clean photoreal cinematic still, sharp focus on the subject, natural skin, no plastic face,'
        ' no deformed hands, no extra fingers, no warped jewelry, no text, no watermark, no collage,'
        ' no duplicate faces, no muddy blur, high detail fabric weave, tasteful shallow depth of field,'
        ' warm golden window light, rich but controlled color.'
    )

def character_from_inspiration():
    return (
        ' Match the fictional Ethiopian woman from the inspiration photos: traditional white Habesha kemis'
        ' with vivid green-red-yellow-blue geometric tilet embroidery, intricate shuruba braids with long dark hair,'
        ' large circular gold filigree earrings and matching gold pendant, serene focused expression.'
        ' Keep one consistent face and costume across the film.'
    )

def master_prompt(board):
    return (
        'Master continuity still for an Amharic coffee-ceremony short film.'
        + character_from_inspiration()
        + ' Full seated figure in a sunlit Ethiopian home coffee-ceremony room with jebena, patterned sini cups,'
        ' incense smoke, mesob, ketema grass, terracotta walls and soft morning window light.'
        + ' Face and costume clearly visible, single clean composition.'
        + clean_look_guidance()
        + ' Use image 0 as the main character and clothing guide. Use later images only for ceremony props and lighting mood.'
    )

def shot_prompt(board,shot,reference_count):
    direction=SHOT_DIRECTIONS.get(shot['id'],shot['image_prompt'])
    continuity=' Same woman, costume, jewelry and room identity as image 0. Do not change her face or dress design.'
    if reference_count>1:
        continuity+=' Image 1 guides props, pour, cups or smoke only.'
    return (
        f'{shot["shot_type"]}. {direction}'
        + continuity
        + character_from_inspiration()
        + clean_look_guidance()
        + f' Storyboard beat: {shot["image_prompt"]}'
    )

def _write_response(response,path):
    response.raise_for_status()
    if 'image/' in response.headers.get('Content-Type',''): path.write_bytes(response.content)
    else:
        body=response.json(); image=body.get('result',{}).get('image') or body.get('image')
        if not image: raise RuntimeError('FLUX response did not include an image payload')
        path.write_bytes(base64.b64decode(image))
    with Image.open(path) as image: image.convert('RGB').save(path,format='PNG')

def _post_flux(model,prompt,seed,width,height,prepared_refs):
    url=f'https://api.cloudflare.com/client/v4/accounts/{os.environ["CF_ACCOUNT_ID"]}/ai/run/{model}'
    headers={'Authorization':'Bearer '+os.environ['CF_API_TOKEN']}
    fields={'prompt':prompt,'seed':str(seed),'width':str(width),'height':str(height)}
    if prepared_refs and not supports_reference_images(model):
        raise RuntimeError(f'Configured model {model} does not document reference-image inputs; use a FLUX.2 klein or flux-2-dev endpoint.')
    if supports_reference_images(model) or prepared_refs:
        files={key:(None,value) for key,value in fields.items()}
        for field,name,data in prepared_refs:
            files[field]=(name,data,'image/png')
        return requests.post(url,headers=headers,files=files,timeout=180)
    return requests.post(url,headers=headers,json={'prompt':prompt,'seed':seed,'width':width,'height':height},timeout=180)

def _generate(path,sid,prompt,seed,model,demo,source_paths):
    prepared,hashes,sizes=reference_payload(source_paths)
    params={
        'prompt':prompt,
        'seed':seed,
        'width':1280,
        'height':720,
        'reference_sha256':hashes or None,
        'reference_inputs':[field for field,_,_ in prepared] or None,
        'reference_sizes':sizes or None,
        'inspiration_dir':str(INSPIRATION_DIR) if sid==MASTER_ID else None,
        'look':'clean-v2',
        'version':KEYFRAME_CACHE_VERSION,
    }
    def run(destination):
        if demo:
            image=Image.new('RGB',(640,480),'#594637'); ImageDraw.Draw(image).text((30,30),'TEST FIXTURE '+sid,fill='white'); image.save(destination); return
        if not os.environ.get('CF_ACCOUNT_ID') or not os.environ.get('CF_API_TOKEN'):
            raise RuntimeError('CF_ACCOUNT_ID and CF_API_TOKEN are required for keyframe generation')
        response=_post_flux(model,prompt,seed,params['width'],params['height'],prepared)
        _write_response(response,destination)
    return cached('keyframe',params,path,run,model,3)

def generate_master(board,demo=False):
    model=flux_model(demo); paths=inspiration_paths()
    if not demo and not paths:
        raise FileNotFoundError('Add inspiration images under references/ before generating the master reference')
    print(f"Master reference model={model}; inspiration={', '.join(path.name for path in paths) or 'none'}; refs={'yes' if supports_reference_images(model) else 'unsupported'}",flush=True)
    return _generate(ROOT/'keyframes'/f'{MASTER_ID}.png',MASTER_ID,master_prompt(board),100,model,demo,paths)

def generate_shot(board,shot,master,demo=False):
    model=flux_model(demo); sources=[Path(master)]
    if shot['id'] in {'S02','S05','S06','S07'} or 'insert' in shot['shot_type'].lower() or 'pour' in shot['image_prompt'].lower():
        for path in detail_inspiration_paths():
            if Path(path).resolve()!=Path(master).resolve():
                sources.append(path); break
    prompt=shot_prompt(board,shot,len(sources))
    print(f"{shot['id']} model={model}; refs={len(sources)}",flush=True)
    return _generate(ROOT/'keyframes'/f'{shot["id"]}.png',shot['id'],prompt,shot['seed'],model,demo,sources)

def generate_all(board,demo=False):
    master=generate_master(board,demo)
    return master,[generate_shot(board,shot,master,demo) for shot in board['shots']]

def generate(board,s=None,demo=False,reference=None):
    if s is None: return generate_master(board,demo)
    if reference is None: reference=generate_master(board,demo)
    return generate_shot(board,s,reference,demo)
