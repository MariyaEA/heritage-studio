import io
from pathlib import Path

import pytest
from PIL import Image

import pipeline.keyframes as keyframes
from pipeline.core import load


def _png_bytes(size=(800,600),color=(120,80,40)):
    buffer=io.BytesIO()
    Image.new('RGB',size,color).save(buffer,format='PNG')
    return buffer.getvalue()


def test_flux_klein_documents_reference_slots():
    assert keyframes.supports_reference_images('@cf/black-forest-labs/flux-2-klein-4b')
    assert keyframes.supports_reference_images('@cf/black-forest-labs/flux-2-dev')
    assert not keyframes.supports_reference_images('@cf/some/other-model')


def test_prepare_flux_input_resizes_under_512(tmp_path):
    source=tmp_path/'wide.png'
    Image.new('RGB',(1200,900),(10,20,30)).save(source)
    data,size=keyframes.prepare_flux_input(source)
    assert max(size)<=keyframes.FLUX_INPUT_MAX
    assert size==(511,383)
    with Image.open(io.BytesIO(data)) as image:
        assert image.size==size


def test_inspiration_discovery_and_detail_preference(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    refs=tmp_path/'references'; refs.mkdir()
    (refs/'image.png').write_bytes(_png_bytes())
    (refs/'image copy.png').write_bytes(_png_bytes(color=(1,2,3)))
    paths=keyframes.inspiration_paths()
    assert [path.name for path in paths]==['image.png','image copy.png']
    assert keyframes.detail_inspiration_paths()[0].name=='image copy.png'


def test_reference_payload_names_input_image_slots(tmp_path):
    a=tmp_path/'a.png'; b=tmp_path/'b.png'
    Image.new('RGB',(640,480),(1,1,1)).save(a)
    Image.new('RGB',(900,900),(2,2,2)).save(b)
    prepared,hashes,sizes=keyframes.reference_payload([a,b])
    assert [field for field,_,_ in prepared]==['input_image_0','input_image_1']
    assert len(hashes)==2
    assert all(item['upload_w']<=511 and item['upload_h']<=511 for item in sizes)


def test_generate_master_and_shots_use_master_consistency(tmp_path,monkeypatch):
    board=load()
    monkeypatch.chdir(tmp_path)
    refs=tmp_path/'references'; refs.mkdir()
    Image.new('RGB',(640,480),(90,40,20)).save(refs/'image.png')
    Image.new('RGB',(640,480),(20,40,90)).save(refs/'image copy.png')
    calls=[]

    def fake_post(model,prompt,seed,width,height,prepared_refs):
        calls.append({'model':model,'prompt':prompt,'seed':seed,'refs':[field for field,_,_ in prepared_refs],'names':[name for _,name,_ in prepared_refs]})
        class Response:
            headers={'Content-Type':'image/png'}
            content=_png_bytes((512,384))
            def raise_for_status(self): return None
        return Response()

    monkeypatch.setattr(keyframes,'_post_flux',fake_post)
    monkeypatch.setenv('FLUX_MODEL','@cf/black-forest-labs/flux-2-klein-4b')
    monkeypatch.setenv('CF_ACCOUNT_ID','test-account')
    monkeypatch.setenv('CF_API_TOKEN','test-token')

    master=keyframes.generate_master(board)
    assert master==Path('outputs/keyframes/mother_room.png')
    assert master.exists()
    assert calls[0]['refs']==['input_image_0','input_image_1']
    assert 'Master continuity still' in calls[0]['prompt']
    assert 'Habesha kemis' in calls[0]['prompt']

    shot=keyframes.generate_shot(board,board['shots'][0],master)
    assert shot==Path('outputs/keyframes/S01.png')
    assert 'Same woman, costume' in calls[1]['prompt']
    assert board['shots'][0]['image_prompt'] in calls[1]['prompt']
    assert calls[1]['seed']==board['shots'][0]['seed']
    assert calls[1]['refs']==['input_image_0']

    pour=keyframes.generate_shot(board,board['shots'][5],master)
    assert pour==Path('outputs/keyframes/S06.png')
    assert calls[2]['refs']==['input_image_0','input_image_1']
    assert 'image copy.png' in calls[2]['names']

    # Cache reuse: second master call does not hit the API again.
    before=len(calls)
    keyframes.generate_master(board)
    assert len(calls)==before


def test_storyboard_text_unchanged():
    board=load()
    assert board['shots'][0]['narration'].startswith('በኛ ቤት')
    assert 'clock' in board['shots'][0]['subtitle_en']
    assert board['shots'][5]['method']=='wan'
    assert board['end_card']['text']=='Made with AI'


def test_non_reference_model_rejects_refs(tmp_path,monkeypatch):
    monkeypatch.setenv('CF_ACCOUNT_ID','test-account')
    monkeypatch.setenv('CF_API_TOKEN','test-token')
    with pytest.raises(RuntimeError,match='reference-image'):
        keyframes._post_flux('@cf/other/no-refs','prompt',1,1024,768,[('input_image_0','a.png',b'abc')])
