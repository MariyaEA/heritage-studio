import os,json,hashlib,time,subprocess,re
from pathlib import Path
import jsonschema
from dotenv import load_dotenv
load_dotenv()
ROOT=Path('outputs'); ROOT.mkdir(exist_ok=True)
GEMINI_DEFAULT_REQUEST_INTERVAL_SECONDS=22.0
GEMINI_RETRY_FALLBACK_SECONDS=65.0
GEMINI_RETRY_MAX_SECONDS=120.0
GEMINI_MAX_ATTEMPTS=5
_SECRET_ENV_VARS=('GEMINI_API_KEY','GOOGLE_API_KEY','CF_API_TOKEN','CF_ACCOUNT_ID')
_SECRET_FIELD_NAMES={'api_key','apikey','gemini_api_key','google_api_key','cf_api_token','cf_account_id','authorization','token','password','secret','x_goog_api_key','x_api_key'}
_last_gemini_request_at=None
CACHE_DIGEST_VERSION=1
def digest(x): return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def filehash(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def _secret_values():
    values=[]
    for name in _SECRET_ENV_VARS:
        value=os.environ.get(name)
        if value and len(value)>=8: values.append(value)
    return values
def _scrub(value):
    if isinstance(value,dict):
        cleaned={}
        for key,item in value.items():
            normalized=str(key).lower().replace('-','_')
            cleaned[key]='[redacted]' if normalized in _SECRET_FIELD_NAMES else _scrub(item)
        return cleaned
    if isinstance(value,(list,tuple)): return [_scrub(item) for item in value]
    if isinstance(value,str):
        redacted=value
        for secret in _secret_values():
            if secret in redacted: redacted=redacted.replace(secret,'[redacted]')
        return redacted
    return value
def log(**row):
    safe=_scrub(row)
    with open('runs.jsonl','a') as f: f.write(json.dumps({'timestamp':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**safe},ensure_ascii=False)+'\n')
def _write_cache_meta(meta,payload):
    meta=Path(meta)
    tmp=meta.with_name(meta.name+'.tmp')
    tmp.write_text(json.dumps(payload))
    tmp.replace(meta)
def cached(stage,params,path,fn,model='ffmpeg',attempts=1,log_run=True):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True); meta=path.with_suffix(path.suffix+'.json'); key=digest({'stage':stage,'model':model,'params':params,'version':CACHE_DIGEST_VERSION})
    if path.exists() and meta.exists():
        try: record=json.loads(meta.read_text())
        except json.JSONDecodeError: record={}
        if record.get('key')==key and record.get('sha256')==filehash(path):
            if log_run: log(stage=stage,model=model,parameters=params,seed=params.get('seed') if isinstance(params,dict) else None,latency_s=0.0,cost_usd=None,gpu_minutes=None,status='cache_hit',attempt=0)
            return path
    for i in range(attempts):
        start=time.monotonic(); tmp=path.with_name(path.stem+'.tmp'+path.suffix)
        try:
            fn(tmp); assert tmp.stat().st_size>0; tmp.replace(path); _write_cache_meta(meta,{'key':key,'sha256':filehash(path)})
            if log_run: log(stage=stage,model=model,parameters=params,seed=params.get('seed') if isinstance(params,dict) else None,latency_s=round(time.monotonic()-start,3),cost_usd=None,gpu_minutes=None,status='ok',attempt=i+1)
            return path
        except Exception as e:
            tmp.unlink(missing_ok=True)
            if log_run: log(stage=stage,model=model,parameters=params,seed=params.get('seed') if isinstance(params,dict) else None,latency_s=round(time.monotonic()-start,3),cost_usd=None,gpu_minutes=None,status='error',error=type(e).__name__,attempt=i+1)
            if i+1==attempts: raise
            time.sleep(2**i)
def ff(*args): subprocess.run([ffmpeg_bin(),'-hide_banner','-loglevel','error','-y','-threads','1',*map(str,args)],check=True)
def duration(p): return float(subprocess.check_output([ffprobe_bin(),'-v','error','-show_entries','format=duration','-of','csv=p=0',str(p)]))
REQUIRED_FFMPEG_FILTERS=('drawtext','subtitles','sidechaincompress','loudnorm','zoompan')
def ffmpeg_bin():
    return os.environ.get('FFMPEG_BIN') or 'ffmpeg'
def ffprobe_bin():
    return os.environ.get('FFPROBE_BIN') or 'ffprobe'
def available_ffmpeg_filters():
    raw=subprocess.check_output([ffmpeg_bin(),'-hide_banner','-filters'],stderr=subprocess.STDOUT,text=True,errors='replace')
    names=set()
    for line in raw.splitlines():
        parts=line.split()
        if len(parts)>=2 and parts[1] not in {'Filters:','='}: names.add(parts[1])
    return names
def require_ffmpeg(filters=REQUIRED_FFMPEG_FILTERS):
    for binary in (ffmpeg_bin(),ffprobe_bin()):
        try: subprocess.run([binary,'-version'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except (FileNotFoundError,subprocess.CalledProcessError) as exc:
            raise RuntimeError(f'Missing required binary `{binary}`. Install FFmpeg with libass/drawtext (for example: brew install ffmpeg-full) and ensure it is first on PATH.') from exc
    present=available_ffmpeg_filters(); missing=[name for name in filters if name not in present]
    if missing:
        raise RuntimeError('FFmpeg is missing required filters: '+', '.join(missing)+'. Install a build with libass and libfreetype (macOS: brew install ffmpeg-full && export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH").')
    return {'ffmpeg':ffmpeg_bin(),'ffprobe':ffprobe_bin(),'filters':list(filters)}
def load():
    b=json.loads(Path('storyboard.json').read_text()); jsonschema.validate(b,json.loads(Path('schema/storyboard.schema.json').read_text())); assert len({s['id'] for s in b['shots']})==len(b['shots']); assert 60<=sum(s['duration'] for s in b['shots'])+b['end_card']['duration']<=90; assert all(len(l)<=40 for s in b['shots'] for l in s['subtitle_en'].splitlines()); return b

def gemini_request_interval_seconds():
    raw=os.environ.get('GEMINI_REQUEST_INTERVAL_SECONDS')
    if raw is None or not str(raw).strip(): return GEMINI_DEFAULT_REQUEST_INTERVAL_SECONDS
    try: value=float(raw)
    except ValueError: return GEMINI_DEFAULT_REQUEST_INTERVAL_SECONDS
    if value<0: return GEMINI_DEFAULT_REQUEST_INTERVAL_SECONDS
    return value

def reset_gemini_request_clock():
    global _last_gemini_request_at
    _last_gemini_request_at=None

def wait_for_gemini_request_interval():
    """Sleep so consecutive real Gemini calls honor GEMINI_REQUEST_INTERVAL_SECONDS.
    Returns seconds slept. Cache hits must not call this.
    """
    global _last_gemini_request_at
    interval=gemini_request_interval_seconds()
    slept=0.0
    now=time.monotonic()
    if _last_gemini_request_at is not None and interval>0:
        remaining=interval-(now-_last_gemini_request_at)
        if remaining>0:
            if remaining>=1: print(f'Waiting {remaining:.0f}s to stay within the Gemini request interval',flush=True)
            time.sleep(remaining)
            slept=remaining
            now=time.monotonic()
    _last_gemini_request_at=now
    return slept

def _status_code(exc):
    code=getattr(exc,'code',None)
    if code is None:
        response=getattr(exc,'response',None)
        code=getattr(response,'status_code',None)
    try: return int(code)
    except (TypeError,ValueError): return None

def _status_name(exc):
    status=getattr(exc,'status',None)
    return str(status).upper() if status else ''

def is_permanent_gemini_error(exc):
    code=_status_code(exc)
    status=_status_name(exc)
    if code==429 or status=='RESOURCE_EXHAUSTED': return False
    message=str(getattr(exc,'message','') or '').lower()
    if code in (401,403) or status in {'UNAUTHENTICATED','PERMISSION_DENIED','API_KEY_INVALID'}: return True
    if 'api key' in message or 'unauthenticated' in message: return True
    if code==404 or status=='NOT_FOUND': return True
    if 'model' in message and (status=='INVALID_ARGUMENT' or 'not found' in message or 'unsupported' in message or 'invalid' in message): return True
    return False

def is_gemini_rate_limit(exc):
    if _status_code(exc)==429: return True
    return _status_name(exc)=='RESOURCE_EXHAUSTED'

def _duration_seconds(value):
    if isinstance(value,bool) or value is None: return None
    if isinstance(value,dict):
        try:
            seconds=float(value.get('seconds',0) or 0)
            nanos=float(value.get('nanos',0) or 0)
        except (TypeError,ValueError): return None
        return seconds+nanos/1_000_000_000
    if isinstance(value,(int,float)): return float(value)
    if isinstance(value,str):
        text=value.strip()
        match=re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)s',text)
        if match: return float(match.group(1))
        match=re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)',text)
        if match: return float(match.group(1))
    return None

def _iter_nodes(obj):
    if isinstance(obj,dict):
        yield obj
        for item in obj.values(): yield from _iter_nodes(item)
    elif isinstance(obj,list):
        for item in obj: yield from _iter_nodes(item)

def provider_retry_delay_seconds(exc):
    for node in _iter_nodes(getattr(exc,'details',None)):
        for field in ('retryDelay','retry_delay'):
            if field in node:
                parsed=_duration_seconds(node[field])
                if parsed is not None and parsed>=0: return parsed
    response=getattr(exc,'response',None)
    headers=getattr(response,'headers',None)
    if headers is not None:
        try: retry_after=headers.get('Retry-After')
        except (AttributeError,TypeError): retry_after=None
        if retry_after is not None:
            parsed=_duration_seconds(str(retry_after).strip())
            if parsed is not None and parsed>=0: return parsed
    message=str(getattr(exc,'message','') or '')
    match=re.search(r'retry in\s+([0-9]+(?:\.[0-9]+)?)s',message,re.IGNORECASE)
    if match: return float(match.group(1))
    return None

def gemini_retry_delay_seconds(exc):
    parsed=provider_retry_delay_seconds(exc)
    if parsed is None: delay=GEMINI_RETRY_FALLBACK_SECONDS
    else: delay=float(parsed)
    # Cap absurd provider delays (for example unpaid Pro TTS quota windows of many hours).
    if delay<0: return GEMINI_RETRY_FALLBACK_SECONDS
    return min(delay,GEMINI_RETRY_MAX_SECONDS)

def _log_gemini(stage,model,params,**row):
    seed=params.get('seed') if isinstance(params,dict) else None
    log(stage=stage,model=model,parameters=params,seed=seed,cost_usd=None,gpu_minutes=None,**row)

def call_gemini(request,stage,model,params,attempts=GEMINI_MAX_ATTEMPTS):
    """Call request() once per attempt. Pace real calls, and retry HTTP 429 only."""
    if attempts<1: raise ValueError('attempts must be at least 1')
    last_error=None
    for attempt in range(1,attempts+1):
        interval_wait=wait_for_gemini_request_interval()
        started=time.monotonic()
        try: result=request()
        except Exception as exc:
            last_error=exc
            latency=round(time.monotonic()-started,3)
            interval_wait_s=round(interval_wait,3)
            permanent=is_permanent_gemini_error(exc)
            rate_limited=is_gemini_rate_limit(exc) and not permanent
            if rate_limited and attempt<attempts:
                delay=gemini_retry_delay_seconds(exc)
                _log_gemini(stage,model,params,latency_s=latency,status='rate_limited',error='RESOURCE_EXHAUSTED',http_status=429,attempt=attempt,retry_delay_s=round(delay,3),interval_wait_s=interval_wait_s)
                print(f'Gemini TTS rate limited (HTTP 429); retrying in {delay:.0f}s (attempt {attempt+1} of {attempts})',flush=True)
                time.sleep(delay)
                continue
            if rate_limited:
                delay=gemini_retry_delay_seconds(exc)
                _log_gemini(stage,model,params,latency_s=latency,status='rate_limited',error='RESOURCE_EXHAUSTED',http_status=429,attempt=attempt,retry_delay_s=round(delay,3),interval_wait_s=interval_wait_s,retries_exhausted=True)
            else:
                row=dict(latency_s=latency,status='error',error=type(exc).__name__,attempt=attempt,interval_wait_s=interval_wait_s)
                code=_status_code(exc)
                if code is not None: row['http_status']=code
                _log_gemini(stage,model,params,**row)
            raise
        latency=round(time.monotonic()-started,3)
        _log_gemini(stage,model,params,latency_s=latency,status='ok',attempt=attempt,interval_wait_s=round(interval_wait,3))
        return result
    raise last_error
