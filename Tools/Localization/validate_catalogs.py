"""Fail on missing catalog entries, broken format tokens, or missing resource keys."""
import json
import pathlib
import re
import xml.etree.ElementTree as ET
from build_catalog import ROOT,HERE,OUT,sources,ui_nodes,placeholders

bases,ui,dynamic,parameters=sources()
report={}
errors=[]
for language in ('zh-Hans','ru-RU','uk'):
    catalog=json.loads((OUT/(language+'.json')).read_text('utf-8'))
    missing=(ui|dynamic|parameters)-catalog.keys()
    if missing: errors.append(f'{language}: {len(missing)} missing catalog entries')
    for english,local in catalog.items():
        if not local.strip(): errors.append(f'{language}: empty translation: {english[:60]}')
        if placeholders(english) != placeholders(local):
            errors.append(f'{language}: broken format tokens: {english[:60]}')
    keys=0
    for base in bases:
        path=base.with_name(base.stem+'.'+language+'.resx')
        resource={n.get('name'):n.findtext('value') for n in ET.parse(path).findall('data')}
        for key,english in ui_nodes(base):
            keys+=1
            value=resource.get(key,'')
            if not value or (catalog.get(english)!=english and not value.endswith(english)):
                errors.append(f'{language}: missing English suffix: {base.name}/{key}')
    report[language]={'catalog_entries':len(catalog),'ui_resource_files':len(bases),
                      'ui_resource_strings':keys,'unique_ui_strings':len(ui),
                      'dynamic_strings':len(dynamic),'parameter_strings':len(parameters),'missing':len(missing)}
result={'languages':report,'errors':errors,'human_review':'Terminology overrides and priority pages reviewed; generated long prose has not been exhaustively reviewed.'}
(HERE/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
raise SystemExit(bool(errors))
