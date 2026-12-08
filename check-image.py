"""Check embedded image metadata and tar structure; not a hardware test."""
import json, sys, tarfile
from pathlib import Path, PurePosixPath
img, meta = map(Path, sys.argv[1:]); data=json.loads(meta.read_text())
ids=data.get('supported_devices',[])+data.get('new_supported_devices',[])
if not any(x in ids for x in ('glinet,gl-mt3000','glinet,mt3000-snand')): sys.exit('MT3000 ID absent in image metadata')
if data.get('version',{}).get('target') != 'mediatek/filogic': sys.exit('Wrong image target')
with tarfile.open(img,'r:') as t:
    names = {PurePosixPath(m.name).name for m in t.getmembers() if m.isfile() and m.size > 0}
    if not {'kernel','root'}.issubset(names): sys.exit('Missing kernel/root NAND sysupgrade payload')
print('Image metadata and tar payload passed')
