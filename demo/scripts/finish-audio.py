from pathlib import Path
import subprocess,json,math,wave
root=Path(__file__).resolve().parents[1]
for path in (root/'remotion/public/narration').glob('*.wav'):
    dest=path.with_suffix('.normalized.wav')
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(path),'-af','loudnorm=I=-18:TP=-1.5:LRA=8','-ar','48000','-ac','1',str(dest)],check=True)
    dest.replace(path)
scenes=json.loads((root/'remotion/src/scenes.json').read_text())
start=0;timeline=[]
for s in scenes:
    with wave.open(str(root/'remotion/public/narration'/f'{s["id"]}.wav')) as f:seconds=f.getnframes()/f.getframerate()
    frames=math.ceil(max(s['min'],seconds+.8)*30)
    timeline.append({**s,'start':start,'frames':frames,'audioSeconds':round(seconds,4)})
    start+=frames
(root/'remotion/src/timeline.json').write_text(json.dumps(timeline,indent=2))
print(f'{start} frames / {start/30:.2f} seconds')
