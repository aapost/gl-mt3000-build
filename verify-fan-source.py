"""Verify the selected package recipe and pinned source before compiling."""
import json
import re
import sys
from pathlib import Path

metadata, lock, output = map(Path, sys.argv[1:])
source = None
package = None
matches = []
for line in metadata.read_text().splitlines():
    if line.startswith('Source-Makefile:'):
        source = line.split(':', 1)[1].strip()
        package = None
    elif line.startswith('Package:'):
        package = line.split(':', 1)[1].strip()
        if package == 'luci-app-fancontrol':
            matches.append({'recipe': source, 'version': None})
    elif line.startswith('Version:') and package == 'luci-app-fancontrol':
        matches[-1]['version'] = line.split(':', 1)[1].strip()
print('Fancontrol package candidates:', json.dumps(matches))
expected = 'package/custom/luci-app-fancontrol/Makefile'
if len(matches) != 1 or not matches[0]['recipe']:
    sys.exit('Fancontrol: expected exactly one package recipe; inspect candidates above')
if Path(matches[0]['recipe']).resolve() != Path(expected).resolve():
    sys.exit('Fancontrol: wrong recipe selected; inspect candidates above')
if matches[0]['version'] not in ('1.0-r1', '3.1.3-r1', '3.1.3'):
    sys.exit('Fancontrol: unexpected package version before compilation')
commits = [line.split()[1] for line in lock.read_text().splitlines() if line.startswith('fancontrol ')]
if len(commits) != 1 or not re.fullmatch(r'7655e6d[0-9a-f]{33}', commits[0]):
    sys.exit('Fancontrol: source commit does not match published v3.1.3 release')
output.write_text(json.dumps({'source': expected, 'version': matches[0]['version'], 'commit': commits[0]}, indent=2) + '\n')
print('Fancontrol: pinned v3.1.3 recipe verified before compilation')
