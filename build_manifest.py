#!/usr/bin/env python3
from __future__ import annotations
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
EXCLUDE_DIRS={'_renders','_report_render','__pycache__','.git'}
EXCLUDE_SUFFIX={'.pyc','.aux','.log','.out','.toc','.zip','.gz'}
EXCLUDE_NAMES={'PACKAGE_MANIFEST.json','source_and_results_manifest.json'}

def included(p:Path)->bool:
    rel=p.relative_to(ROOT)
    if any(part in EXCLUDE_DIRS for part in rel.parts): return False
    if p.name in EXCLUDE_NAMES: return False
    if p.suffix in EXCLUDE_SUFFIX: return False
    return p.is_file()

def digest(p:Path)->str:
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

files={str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob('*')) if included(p)}
package={'package':'BeliefRecords_QuantV2','version':'2.2.0','hash_algorithm':'sha256','n_files':len(files),'files':files}
(ROOT/'PACKAGE_MANIFEST.json').write_text(json.dumps(package,indent=2))
sections={
 'source':{k:v for k,v in files.items() if k.startswith(('src/','experiments/','tests/')) or k in {'run_all.py','build_manifest.py','pyproject.toml','requirements.txt','requirements-lock.txt','Makefile','Dockerfile'}},
 'configs':{k:v for k,v in files.items() if k.startswith('configs/')},
 'results':{k:v for k,v in files.items() if k.startswith(('results/','paper/'))},
 'documentation':{k:v for k,v in files.items() if k.startswith('docs/') or k in {'README.md','STATUS.md','run_environment.txt','CITATION.cff','LICENSE'}}}
(ROOT/'source_and_results_manifest.json').write_text(json.dumps({'version':'2.2.0','hash_algorithm':'sha256','sections':sections},indent=2))
print(json.dumps({'n_files':len(files),'source':len(sections['source']),'configs':len(sections['configs']),'results':len(sections['results']),'documentation':len(sections['documentation'])},indent=2))
