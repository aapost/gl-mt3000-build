"""Offline unit smoke tests. They do not compile OpenWrt."""
from pathlib import Path
import subprocess, sys, tempfile
root=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as td:
    t=Path(td)
    base=t/'base'; base.write_text('CONFIG_TARGET_mediatek_mt7981=y\nCONFIG_TARGET_DEVICE_mediatek_filogic_DEVICE_other=y\nCONFIG_MTK_CHIP_MT7981=y\n')
    cfg=t/'config'
    def run(script,*args,ok=True):
        p=subprocess.run([sys.executable,str(root/script),*map(str,args)],capture_output=True,text=True)
        assert (p.returncode==0)==ok,(p.stdout,p.stderr)
    run('configure.py',base,root/'packages.txt',cfg)
    assert 'CONFIG_MTK_CHIP_MT7981=y' in cfg.read_text()
    run('check.py','config',cfg,root/'packages.txt')
    cfg.write_text(cfg.read_text().replace('CONFIG_PACKAGE_luci-app-fancontrol=y',''))
    run('check.py','config',cfg,root/'packages.txt',ok=False)
    pkgs=[p for p in (root/'packages.txt').read_text().splitlines() if p and not p.startswith('#')]
    versions={'luci-app-ssclash':'4.7.1-r1','kmod-amneziawg':'6.6.123~3.1.20261113.02-r1','amneziawg-tools':'3.1.20260812-r1','luci-proto-amneziawg':'3.1.1-r1','luci-app-fancontrol':'3.1.3-r1'}
    mf=t/'manifest'; mf.write_text(''.join(f'{p} - {versions.get(p,"1.0-r1")}\n' for p in pkgs))
    run('check.py','manifest',mf,root/'packages.txt')
    mf.write_text(mf.read_text().replace('6.6.123~3.1.20261113.02-r1','6.6.133.3.1.20261113.02-r1'))
    run('check.py','manifest',mf,root/'packages.txt')
    mf.write_text(mf.read_text().replace('6.6.133.3.1.20261113.02-r1','6.6.133.3.1.20261113.020-r1'))
    run('check.py','manifest',mf,root/'packages.txt',ok=False)
    mf.write_text(mf.read_text().replace('6.6.133.3.1.20261113.020-r1','6.6.133.3.1.20261113.02-r1').replace('luci-app-fancontrol - 3.1.3-r1','luci-app-fancontrol - 1.0-r1'))
    run('check.py','manifest',mf,root/'packages.txt',ok=False)
    info=t/'packageinfo'; lock=t/'lock'; proof=t/'proof.json'
    info.write_text('Source-Makefile: package/custom/luci-app-fancontrol/Makefile\nPackage: luci-app-fancontrol\nVersion: 1.0-r1\n')
    lock.write_text('fancontrol 7655e6d'+'a'*33+'\n')
    run('verify-fan-source.py',info,lock,proof)
    run('check.py','manifest',mf,root/'packages.txt',proof)
    info.write_text(info.read_text()+'Source-Makefile: package/other/Makefile\nPackage: luci-app-fancontrol\nVersion: 1.0-r1\n')
    run('verify-fan-source.py',info,lock,proof,ok=False)
    mf.write_text(mf.read_text().replace('luci-app-fancontrol - 1.0-r1','luci-app-fancontrol - 3.1.3-r1'))
    mf.write_text(mf.read_text().replace('4.7.1-r1','4.7.10-r1'))
    run('check.py','manifest',mf,root/'packages.txt',ok=False)
    mk=t/'Makefile'; mk.write_text('[ -f /etc/init.d/fancontrol ] && /etc/init.d/fancontrol enable\n[ -f /etc/init.d/fancontrol ] && /etc/init.d/fancontrol start\n')
    run('prepare-fan.py',t)
    assert 'leave fancontrol disabled' in mk.read_text()
print('Offline smoke tests passed (no actual upstream build).')
