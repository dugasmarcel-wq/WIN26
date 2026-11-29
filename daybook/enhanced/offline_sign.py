"""Offline signing for the Enhanced permanent package; never exports secrets.
Usage: python3 offline_sign.py inputs_dir keystore password_file run_id version_code version_name output_dir
Only the resulting public offline-release.json is committed, never the keystore or password.
"""
import base64, difflib, hashlib, json, os, pathlib, re, struct, subprocess, sys, zlib
P = pathlib.Path
inputs, key, password, run, code, name, output = sys.argv[1:]
inputs, key, password, output = map(P, (inputs, key, password, output))
output.mkdir(parents=True, exist_ok=True)
cert = "2f47b69cbbd2b5f24dcac7b330c630136fc2c1d48430de824c6a86019c7c381c"
env = dict(os.environ, DAYBOOK_OFFLINE_PASS=password.read_text().strip())
def sha(b): return hashlib.sha256(b).hexdigest()
def delta(old, new):
    ops = []
    for tag, i, j, x, y in difflib.SequenceMatcher(None, old, new, autojunk=True).get_opcodes():
        if tag == 'equal': ops.append([i, j])
        elif x != y: ops.append(base64.b64encode(new[x:y]).decode())
    assert b''.join(old[o[0]:o[1]] if isinstance(o,list) else base64.b64decode(o) for o in ops) == new
    return {'inputSha256':sha(old),'signedSha256':sha(new),
            'delta':base64.b64encode(zlib.compress(json.dumps(ops,separators=(',',':')).encode(),9)).decode()}
meta = {'runId':int(run),'versionCode':int(code),'versionName':name,'files':{}}
for label in ('app','test','predecessor'):
    src = inputs / (label+'.apk')
    dst = output / (label+'.apk')
    cmd=['java','-jar',str(inputs/'apksigner.jar')]
    subprocess.run(cmd+['sign','--ks',str(key),'--ks-key-alias','daybook-enhanced',
        '--ks-pass','env:DAYBOOK_OFFLINE_PASS','--key-pass','env:DAYBOOK_OFFLINE_PASS',
        '--min-sdk-version','28','--v1-signing-enabled','false','--v2-signing-enabled','true',
        '--v3-signing-enabled','true','--v4-signing-enabled','false','--out',str(dst),str(src)],
        env=env,check=True)
    report=subprocess.check_output(cmd+['verify','--min-sdk-version','28','--verbose','--print-certs',str(dst)],text=True)
    assert re.findall(r'certificate SHA-256 digest: ([0-9a-f]{64})',report)==[cert]
    meta['files'][label]=delta(src.read_bytes(),dst.read_bytes())
(output/'offline-release.json').write_text(json.dumps(meta,indent=2)+'\n')
