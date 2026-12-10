"""ElevenLabs TTS for one-off pieces (any language, e.g. Persian with eleven_v3).
Usage (CI): python tools/tts/tts.py tools/tts/<name>   (reads request.json, writes out/<seg id>.mp3 + out/log.txt)
request.json: {"voice": "<voice id>", "models": ["eleven_v3", "eleven_multilingual_v2"], "segments": [{"id": "s1", "text": "..."}]}
"""
import json, os, sys, urllib.request, urllib.error
d = sys.argv[1]; req = json.load(open(os.path.join(d, 'request.json'), encoding='utf-8'))
key = os.environ['ELEVENLABS_API_KEY']; out = os.path.join(d, 'out'); os.makedirs(out, exist_ok=True)
log = open(os.path.join(out, 'log.txt'), 'w')
models = req.get('models') or ['eleven_v3', 'eleven_multilingual_v2']
if req.get('align'):  # forced alignment: {"align": {"audio": "voice.mp3", "text": "..."}} -> out/align.json
    import uuid
    a = req['align']; audio = open(os.path.join(d, a['audio']), 'rb').read(); bnd = uuid.uuid4().hex
    body = (f'--{bnd}\r\nContent-Disposition: form-data; name="text"\r\n\r\n{a["text"]}\r\n'.encode() +
            f'--{bnd}\r\nContent-Disposition: form-data; name="file"; filename="{a["audio"]}"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode() +
            audio + f'\r\n--{bnd}--\r\n'.encode())
    r = urllib.request.Request('https://api.elevenlabs.io/v1/forced-alignment', data=body,
                               headers={'xi-api-key': key, 'Content-Type': f'multipart/form-data; boundary={bnd}'})
    try:
        res = urllib.request.urlopen(r, timeout=300).read()
        open(os.path.join(out, 'align.json'), 'wb').write(res); print('align ok', len(res), file=log, flush=True)
    except urllib.error.HTTPError as e:
        print('align fail', e.code, e.read()[:400], file=log, flush=True)
    except Exception as e:
        print('align fail', repr(e)[:400], file=log, flush=True)
if req.get('whisper'):  # word timings with faster-whisper in a clean venv: {"whisper": {"audio": "voice.mp3", "lang": "fa", "model": "small"}} -> out/words.json
    import subprocess, tempfile
    w = req['whisper']; vd = tempfile.mkdtemp(); py = os.path.join(vd, 'bin', 'python')
    code = ("import json,sys,subprocess,numpy as np\nfrom faster_whisper import WhisperModel\n"
            "pcm=subprocess.run(['ffmpeg','-v','error','-i',sys.argv[1],'-f','s16le','-ac','1','-ar','16000','-'],capture_output=True,check=True).stdout\n"
            "audio=np.frombuffer(pcm,np.int16).astype(np.float32)/32768\n"
            "m=WhisperModel(sys.argv[3],device='cpu',compute_type='int8')\n"
            "segs,info=m.transcribe(audio,language=sys.argv[4] or None,word_timestamps=True,beam_size=1)\n"
            "res=[dict(start=x.start,end=x.end,text=x.text,words=[dict(w=y.word,s=y.start,e=y.end) for y in x.words]) for x in segs]\n"
            "json.dump(res,open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False)\n")
    try:
        subprocess.run([sys.executable, '-m', 'venv', vd], check=True)
        subprocess.run([py, '-m', 'pip', 'install', '-q', 'faster-whisper'], check=True)
        r = subprocess.run([py, '-c', code, os.path.join(d, w['audio']), os.path.join(out, 'words.json'), w.get('model', 'small'), w.get('lang', '')], capture_output=True, text=True)
        print('whisper', 'ok' if r.returncode == 0 else 'fail', r.stderr[-600:], file=log, flush=True)
    except Exception as e:
        print('whisper fail', repr(e)[:400], file=log, flush=True)
for s in req.get('segments', []):
    ok = False
    for m in models:
        body = {'text': s['text'], 'model_id': m}
        if req.get('settings'): body['voice_settings'] = req['settings']
        r = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{req['voice']}?output_format=mp3_44100_128",
                                   data=json.dumps(body).encode(), headers={'xi-api-key': key, 'Content-Type': 'application/json'})
        try:
            data = urllib.request.urlopen(r, timeout=120).read()
            open(os.path.join(out, s['id'] + '.mp3'), 'wb').write(data)
            print(s['id'], 'ok', m, len(data), file=log, flush=True); ok = True; break
        except urllib.error.HTTPError as e:
            print(s['id'], 'fail', m, e.code, e.read()[:300], file=log, flush=True)
        except Exception as e:
            print(s['id'], 'fail', m, repr(e)[:300], file=log, flush=True)
    if not ok: print(s['id'], 'GAVE UP', file=log, flush=True)
log.close(); print(open(os.path.join(out, 'log.txt')).read())
