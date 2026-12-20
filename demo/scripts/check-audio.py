from pathlib import Path
import os,sys,json,math
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.voice-deps'))
os.environ['HF_HOME']=str(ROOT/'.models')
os.environ['HF_HUB_DISABLE_XET']='1'
from faster_whisper import WhisperModel
import soundfile as sf
import numpy as np
from scipy.signal import resample_poly
model=WhisperModel('tiny.en',device='cpu',compute_type='int8',download_root=str(ROOT/'.models/asr'),cpu_threads=2,local_files_only=True)
result=[]
for s in json.loads((ROOT/'remotion/src/scenes.json').read_text()):
    if os.environ.get('CHECK_ONLY') and s['id'] not in os.environ['CHECK_ONLY'].split(','):
        continue
    audio,rate=sf.read(str(ROOT/'remotion/public/narration'/f'{s["id"]}.wav'))
    factor=math.gcd(rate,16000)
    audio=resample_poly(audio,16000//factor,rate//factor).astype(np.float32)
    segments,_=model.transcribe(audio,beam_size=5,language='en',vad_filter=False)
    text=' '.join(x.text.strip() for x in segments)
    result.append({'id':s['id'],'expected':s['text'],'transcribed':text})
    print(s['id']+': '+text,flush=True)
(ROOT/'qa/speech-check.json').write_text(json.dumps(result,indent=2))
