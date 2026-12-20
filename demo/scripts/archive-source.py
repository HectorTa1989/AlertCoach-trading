from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
root=Path(__file__).resolve().parents[1]
files=[]
for folder in ['remotion/src','remotion/public/narration','scripts']:
    files.extend(p for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
for name in ['README.md','remotion/render.cjs','remotion/package.json','remotion/package-lock.json']:
    p=root/name
    if p.exists():files.append(p)
with ZipFile(root/'AlertCoach-demo-source.zip','w',ZIP_DEFLATED) as z:
    for p in files:z.write(p,p.relative_to(root))
print('Archived',len(files),'source/audio files')
