"""Remove only the open-source radio packages from the verified MT3000 profile."""
from pathlib import Path
import re, sys
p = Path(sys.argv[1]); s = p.read_text()
pattern = r'(?ms)^define Device/glinet_gl-mt3000\n.*?^endef$'
m = list(re.finditer(pattern, s))
if len(m) != 1: sys.exit('Expected exactly one GL-MT3000 device definition')
block = m[0].group()
for expected in ('mt7981b-glinet-gl-mt3000','KERNEL_IN_UBI := 1','append-gl-metadata','kmod-hwmon-pwmfan','glinet,mt3000-snand'):
    if expected not in block: sys.exit('Unexpected MT3000 profile: missing '+expected)
for name in ('kmod-mt7915e','kmod-mt7981-firmware','mt7981-wo-firmware'):
    block,n = re.subn(r'(?<!\S)'+re.escape(name)+r'(?=\s|$)', '-'+name, block)
    if n != 1: sys.exit('Expected exactly one default radio package '+name)
p.write_text(s[:m[0].start()]+block+s[m[0].end():]); print(block)
