from pathlib import Path
import subprocess,json
root=Path(__file__).resolve().parents[1]
video=root/'AlertCoach-demo.mp4'
timeline=json.loads((root/'remotion/src/timeline.json').read_text())
expected=sum(s['frames'] for s in timeline)
probe=subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(video)],capture_output=True,text=True,check=True)
data=json.loads(probe.stdout)
v=next(s for s in data['streams'] if s['codec_type']=='video')
a=next(s for s in data['streams'] if s['codec_type']=='audio')
assert (v['width'],v['height'])==(1920,1080)
assert v['r_frame_rate']=='30/1'
assert int(v['nb_frames'])==expected
assert not any(s['codec_type']=='subtitle' for s in data['streams'])
assert abs(float(data['format']['duration'])-expected/30)<.1
decode=subprocess.run(['ffmpeg','-hide_banner','-v','error','-i',str(video),'-f','null','NUL'],capture_output=True,text=True,check=True)
assert not decode.stderr.strip(),decode.stderr
loud=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(video),'-vn','-af','loudnorm=I=-18:TP=-1.5:LRA=8:print_format=json','-f','null','NUL'],capture_output=True,text=True,check=True)
loudness=json.JSONDecoder().raw_decode(loud.stderr[loud.stderr.rfind('{'):])[0]
report={'file':str(video),'bytes':video.stat().st_size,'durationSeconds':float(data['format']['duration']),'resolution':'1920x1080','fps':30,'frames':expected,'videoCodec':v['codec_name'],'audioCodec':a['codec_name'],'subtitleTracks':0,'fullDecode':'passed','loudness':loudness,'scenes':[{'id':s['id'],'startSeconds':s['start']/30,'durationSeconds':s['frames']/30} for s in timeline]}
(root/'qa/final-verification.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k not in ['loudness','scenes']},indent=2))
