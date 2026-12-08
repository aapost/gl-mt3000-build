"""Keep the source package available but opt-in at first boot.
The init script is still manually enableable from LuCI or the shell.
"""
from pathlib import Path
import sys
p = Path(sys.argv[1]) / 'Makefile'
s = p.read_text()
old = '''[ -f /etc/init.d/fancontrol ] && /etc/init.d/fancontrol enable
[ -f /etc/init.d/fancontrol ] && /etc/init.d/fancontrol start'''
assert s.count(old) == 1, 'Fancontrol postinst changed; inspect manually'
p.write_text(s.replace(old, '# Custom image: leave fancontrol disabled until user checks cooling.'))
# OpenWrt's offline package postinst may still auto-enable init scripts;
# uci-defaults disables it on the first boot before START=99.
