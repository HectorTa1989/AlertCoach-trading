"""Local full-precision Chatterbox Nano narration, conditioned on the user's voice."""
import os,sys,json,math,gc,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.voice-deps'))
os.environ['HF_HOME']=str(ROOT/'.models')
os.environ['HF_HUB_DISABLE_XET']='1'
os.environ['HF_HUB_DISABLE_SYMLINKS_WARNING']='1'
import torch
import soundfile as sf
import chatterbox.tts_turbo as cb
from huggingface_hub import snapshot_download
torch.set_num_threads(4)
torch.manual_seed(48)
# All layers can share this immutable mask; separate masks waste ~750 MB.
shared={}
OriginalT3=cb.T3
def efficient_t3(*args,**kwargs):
    with torch.device('meta'): m=OriginalT3(*args,**kwargs)
    load=m.load_state_dict
    def assign(state,*a,**kw):
        kw['assign']=True
        result=load(state,*a,**kw)
        for module in m.modules():
            for key,buf in list(module._buffers.items()):
                if buf is not None and buf.device.type=='meta':
                    if key=='bias' and buf.ndim==4:
                        k=(tuple(buf.shape),buf.dtype)
                        if k not in shared:shared[k]=torch.tril(torch.ones(buf.shape[-2:],dtype=buf.dtype)).view(buf.shape)
                        module._buffers[key]=shared[k]
                    elif key=='masked_bias':module._buffers[key]=torch.tensor(-1e4,dtype=buf.dtype)
                    else:raise RuntimeError('Unexpected meta buffer '+key)
        m.text_head=torch.nn.Identity()
        return result
    m.load_state_dict=assign
    return m
cb.T3=efficient_t3
print('Downloading/loading local Nano model...',flush=True)
snapshot=snapshot_download('ResembleAI/chatterbox-nano',allow_patterns=['t3_nano_v1.safetensors','ve.safetensors','s3gen_meanflow.safetensors','*.json','*.txt','conds.pt'])
model=cb.ChatterboxTurboTTS.from_local(snapshot,device='cpu',nano=True)
ref=ROOT/'.voice-reference.wav'
if not ref.exists():subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss','12','-t','12','-i',r'D:\My voice\studio\myVoice_studio.mp3','-ar','24000','-ac','1',str(ref)],check=True)
model.prepare_conditionals(str(ref))
scenes=json.loads((ROOT/'remotion/src/scenes.json').read_text())
start=0;timeline=[]
for s in scenes:
    path=ROOT/'remotion/public/narration'/f'{s["id"]}.wav'
    if not path.exists():
        print('Generating '+s['id'],flush=True)
        wav=model.generate(s['text'])
        sf.write(str(path),wav.squeeze().detach().cpu().numpy(),model.sr)
        del wav
        gc.collect()
    seconds=sf.info(str(path)).duration
    frames=math.ceil(max(s['min'],seconds+.8)*30)
    timeline.append({**s,'start':start,'frames':frames,'audioSeconds':seconds})
    start+=frames
    print(f'{s["id"]}: {seconds:.2f}s; total {start/30:.2f}s',flush=True)
(ROOT/'remotion/src/timeline.json').write_text(json.dumps(timeline,indent=2))
print('DONE '+str(start/30),flush=True)
