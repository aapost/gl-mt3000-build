import sys
from pathlib import Path
mode, file, pkgs = sys.argv[1:]
required = [p.strip() for p in Path(pkgs).read_text().splitlines() if p.strip() and not p.startswith('#')]
lines = Path(file).read_text().splitlines()
if mode == 'config':
    active = {l.split('=',1)[0] for l in lines if l.endswith('=y')}
    must = ['CONFIG_PACKAGE_'+p for p in required] + ['CONFIG_TARGET_mediatek_filogic','CONFIG_TARGET_DEVICE_mediatek_filogic_DEVICE_glinet_gl-mt3000','CONFIG_PACKAGE_luci-app-ssclash_Nftables_Transparent_Proxy']
    extra = [s for s in active if s.startswith('CONFIG_TARGET_DEVICE_mediatek_filogic_DEVICE_') and s != must[-2]]
    bad = [s for s in active if s in {'CONFIG_PACKAGE_kmod-mt7915e','CONFIG_PACKAGE_kmod-mt7981-firmware','CONFIG_PACKAGE_mt7981-wo-firmware','CONFIG_PACKAGE_luci-app-ssclash-go','CONFIG_PACKAGE_firewall'}] + extra
    missing = [s for s in must if s not in active]
else:
    versions = {}
    for l in lines:
        if ' - ' in l:
            p,v=l.split(' - ',1); versions[p.strip()]=v.strip()
    missing = [p for p in required if p not in versions]
    bad = [p for p in ('luci-app-ssclash-go','kmod-mt7915e','kmod-mt7981-firmware','mt7981-wo-firmware','firewall') if p in versions]
    for p,v in {'luci-app-ssclash':'4.7.1','kmod-amneziawg':'3.1.20261113.02','amneziawg-tools':'3.1.20260812','luci-proto-amneziawg':'3.1.1','luci-app-fancontrol':'3.1.3'}.items():
        if not __import__('re').search(r'(?<![0-9.])'+__import__('re').escape(v)+r'(?![0-9.])', versions.get(p,'')): bad.append(f'{p}: {versions.get(p)} (expected {v})')
if missing or bad:
    sys.exit(f'Missing: {missing}\nUnexpected: {bad}')
print(f'{mode}: all required checks passed')
