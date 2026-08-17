#!/usr/bin/env python3
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'PACKAGE_MANIFEST.json').read_text())
fail=[]
for rel,expected in manifest['files'].items():
    p=ROOT/rel
    if not p.exists(): fail.append((rel,'missing')); continue
    h=hashlib.sha256(p.read_bytes()).hexdigest()
    if h!=expected: fail.append((rel,f'hash {h} != {expected}'))
if fail:
    print(json.dumps(fail,indent=2));sys.exit(1)
print(f"MANIFEST PASS: {len(manifest['files'])} files")
