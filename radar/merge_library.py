"""Finish a library commit that conflicts with main: JSON indexes are merged (union, our new entries win), binaries keep ours.

Used by library-grow.yml when `git pull --rebase` stops on a conflict, so a long run never loses what it fetched.
"""
import json, subprocess, sys


def show(stage, path):
    r = subprocess.run(['git', 'show', f':{stage}:{path}'], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def union(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        out = dict(a)
        for k, v in b.items():
            out[k] = union(a[k], v) if k in a else v
        return out
    if isinstance(a, list) and isinstance(b, list):
        key = next((k for k in ('id', 'name', 'path') if all(isinstance(x, dict) and k in x for x in a + b)), None)
        if key:
            seen = {x[key]: x for x in a}
            for x in b:
                seen[x[key]] = x
            return list(seen.values())
        return a + [x for x in b if x not in a]
    return b


files = subprocess.run(['git', 'diff', '--name-only', '--diff-filter=U'], capture_output=True, text=True).stdout.split()
for f in files:
    upstream, mine = show(2, f), show(3, f)  # during a rebase, stage 2 = main, stage 3 = the commit being replayed
    if f.endswith('.json') and upstream and mine:
        data = union(json.loads(upstream), json.loads(mine))
        with open(f, 'w') as fh:
            json.dump(data, fh, indent=1, ensure_ascii=False)
    elif mine is not None:
        open(f, 'wb').write(mine)
    elif upstream is not None:
        open(f, 'wb').write(upstream)
    subprocess.run(['git', 'add', f], check=True)
    print('merged', f)
sys.exit(0)
