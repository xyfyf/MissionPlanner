"""Package the same verified binaries with three explicit language launchers."""
import argparse,hashlib,json,pathlib,subprocess,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser()
p.add_argument('--bin',required=True)
p.add_argument('--output',required=True)
a=p.parse_args()
binary=pathlib.Path(a.bin).resolve()
dest=pathlib.Path(a.output).resolve()
dest.mkdir(parents=True,exist_ok=True)
if not (binary/'MissionPlanner.exe').is_file(): raise SystemExit('MissionPlanner.exe missing')
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
excluded={'logs','gmapcache','test-results','TestResults','obj','obj2','obj3'}
files=[f for f in binary.rglob('*') if f.is_file() and not any(x in f.relative_to(binary).parts for x in excluded)
       and f.suffix.lower() not in ('.pdb','.log','.tlog','.rlog','.binlog','.db','.new')
       and f.name not in ('config.xml','localization-language.txt') and not f.name.startswith('ui-test')]
checks=[]
validation=ROOT/'Tools/Localization/validation.json'
for language in ('zh-Hans','ru-RU','uk'):
    name=f'MissionPlanner-{language}-en-Windows-portable.zip'
    target=dest/name
    prefix=f'MissionPlanner-{language}-en/'
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in files: z.write(f,prefix+f.relative_to(binary).as_posix())
        z.write(ROOT/'COPYING.txt',prefix+'COPYING.txt')
        z.write(ROOT/'README.bilingual.md',prefix+'README.bilingual.md')
        z.writestr(prefix+'localization-language.txt',language+'\n')
        z.writestr(prefix+f'Launch-{language}.cmd',f'@echo off\r\ncd /d "%~dp0"\r\nstart "" "%~dp0MissionPlanner.exe" --language={language} %*\r\n')
        z.writestr(prefix+'SOURCE.json',json.dumps({'repository':'https://github.com/xyfyf/MissionPlanner',
                    'commit':commit,'source':'https://github.com/xyfyf/MissionPlanner/tree/'+commit,
                    'language':language,'upstream':'ArduPilot/MissionPlanner','license':'GPL-3.0'},indent=2)+'\n')
        if validation.exists(): z.write(validation,prefix+'localization-validation.json')
    digest=hashlib.sha256(target.read_bytes()).hexdigest()
    checks.append(digest+'  '+name)
    print(name,target.stat().st_size,digest,flush=True)
(dest/'SHA256SUMS.txt').write_text('\n'.join(checks)+'\n','utf-8')
