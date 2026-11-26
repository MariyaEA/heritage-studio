from .core import *
import wave,io

DEFAULT_TTS_MODEL='gemini-3.8-flash-tts'
DEFAULT_TTS_VOICE='Despina'
DEFAULT_TTS_STYLE=(
    'Speak clear natural Amharic as a warm Ethiopian mother telling a gentle first-person story. '
    'Prioritize accurate Amharic pronunciation and careful Ge\'ez syllable pacing. '
    'Tone: soft, intimate, nostalgic, never rushed, never flat or robotic. '
    'Keep calm emotional warmth; pause briefly at commas and sentence ends. '
    'Do not add English. Read only the supplied Amharic text exactly.'
)

def gemini_tts(model,voice,params):
    from google import genai
    from google.genai import types
    client=genai.Client(api_key=os.environ['GEMINI_API_KEY'])
    response=client.models.generate_content(model=model,contents=params['style']+'\n'+params['text'],config=types.GenerateContentConfig(response_modalities=['AUDIO'],speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)))))
    part=next(x for x in response.candidates[0].content.parts if x.inline_data and x.inline_data.data)
    mime=(getattr(part.inline_data,'mime_type',None) or '').lower()
    return part.inline_data.data,mime

def _write_audio(path,payload,mime=''):
    data=payload if isinstance(payload,(bytes,bytearray)) else bytes(payload)
    # Gemini 3.8 unary TTS returns a complete WAV; older models returned raw PCM.
    if 'wav' in (mime or '') or data[:4]==b'RIFF':
        Path(path).write_bytes(data); return
    with wave.open(str(path),'wb') as handle:
        handle.setnchannels(1); handle.setsampwidth(2); handle.setframerate(24000); handle.writeframes(data)

def generate(s,demo=False):
    model='fixture-silence' if demo else os.environ.get('GEMINI_TTS_MODEL',DEFAULT_TTS_MODEL)
    voice=os.getenv('GEMINI_VOICE',DEFAULT_TTS_VOICE)
    style=os.getenv('GEMINI_TTS_STYLE',DEFAULT_TTS_STYLE)
    params={'text':s['narration'],'voice':voice,'style':style}
    path=ROOT/'audio'/f'{s["id"]}.wav'
    def run(destination):
        if demo: ff('-f','lavfi','-i','anullsrc=r=24000:cl=mono','-t','2',destination); return
        def request():
            audio,mime=gemini_tts(model,voice,params)
            _write_audio(destination,audio,mime)
            return audio
        call_gemini(request,'narration',model,params)
    if demo: return cached('narration',params,path,run,model,3)
    # Quota retries live in call_gemini. cached() must not add its 1s/2s backoff.
    return cached('narration',params,path,run,model,1,log_run=False)
