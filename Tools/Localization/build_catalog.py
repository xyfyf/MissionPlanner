"""Build offline bilingual resources from upstream UI and parameter metadata.

Only public upstream English strings are sent to Google Translate. Existing
translations and terminology overrides take precedence. Generated translations
are candidates; coverage is measured separately from human language review.
"""
import argparse
import concurrent.futures
import copy
import json
import pathlib
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
OUT = ROOT / 'ExtLibs/Utilities/Localization'
LANGUAGES = {'zh-Hans': 'zh-CN', 'ru-RU': 'ru', 'uk': 'uk'}
COMMAND_IDS={e.tag for e in ET.parse(ROOT/'mavcmd.xml').iter() if len(e)==7}
FAILED=[]
OVERRIDES = {
    'Waypoint': '航点', 'Waypoints': '航点', 'Flight Plan': '航线规划',
    'Altitude reference': '高度参考系', 'Unknown': '未知', 'Tuning': '调参',
    'PLAN': '规划', 'DATA': '飞行数据', 'SETUP': '初始设置', 'CONFIG': '配置',
    'Flight Data': '飞行数据', 'Flight Planner': '航线规划', 'Status': '状态',
    'Actions': '操作', 'Quick': '快速查看', 'Messages': '消息', 'Arm/Disarm': '解锁/锁定',
    'Arm': '解锁', 'Disarm': '锁定', 'Armed': '已解锁', 'Disarmed': '已锁定',
    'Home': '返航点', 'Home Location': '返航点位置', 'Altitude': '高度',
    'Latitude': '纬度', 'Longitude': '经度', 'Command': '指令', 'Delay': '等待时间',
    'Takeoff': '起飞', 'Land': '降落', 'Return to Launch': '返回起飞点',
    'Loiter': '悬停', 'Yaw': '偏航', 'Pitch': '俯仰', 'Roll': '横滚',
    'Servo Output': '舵机输出', 'Secure': '安全设置', 'Initial Setup': '初始设置',
    'Mandatory Hardware': '必需硬件', 'Optional Hardware': '可选硬件',
    'Full Parameter List': '完整参数列表', 'Full Parameter Tree': '完整参数树',
    'Description': '说明', 'Value': '数值', 'Default': '默认值', 'Units': '单位',
    'Read WPs': '读取航点', 'Write WPs': '写入航点', 'Connect': '连接', 'Disconnect': '断开连接',
    'Flight Modes': '飞行模式', 'Radio Calibration': '遥控器校准', 'Compass': '罗盘',
    'FailSafe': '失控保护', 'Failsafe': '失控保护', 'Preflight': '飞行前检查',
    'Fence': '地理围栏', 'Rally Points': '集结点', 'Terrain': '地形',
    'OK': '确定', 'Cancel': '取消', 'Yes': '是', 'No': '否', 'Warning': '警告',
    'Error': '错误', 'Save': '保存', 'Load': '载入', 'Delete': '删除', 'Edit': '编辑',
    'Write Fast': '快速写入航点', 'Inject Custom Map': '导入自定义地图',
    'Set Home Here': '在此设置返航点', 'Point Camera Coords': '相机指向指定坐标',
    'Acc radius': '接受半径', 'Pass by dist': '通过距离', 'Frame': '高度参考系',
    'Absolute': '绝对高度', 'Relative': '相对高度', 'Alt': '高度', 'Long': '经度', 'Lat': '纬度',
    'ARMED': '已解锁', 'DISARMED': '已锁定', 'SAFE': '安全锁定', 'FAILSAFE': '失控保护',
    'AS ': '空速', 'GS ': '地速', 'Bat': '电池', 'Cell': '单体电压',
    'Not Ready to Arm': '尚未满足解锁条件', 'Ready to Arm': '可以解锁',
    'WAYPOINT': '航点', 'TAKEOFF': '起飞', 'LAND': '降落', 'RETURN_TO_LAUNCH': '返回起飞点',
    'LOITER_UNLIM': '无限时悬停', 'LOITER_TURNS': '盘旋圈数', 'LOITER_TIME': '定时悬停',
    'LOITER_TO_ALT': '盘旋至指定高度', 'DO_JUMP': '跳转航点', 'SPLINE_WAYPOINT': '样条航点',
    'DO_CHANGE_SPEED': '改变速度', 'VTOL_TAKEOFF': '垂直起飞', 'VTOL_LAND': '垂直降落',
}


def eligible(text):
    return bool(text and re.search('[A-Za-z]', text) and not re.match(r'^https?://\S+$|^[\w.+-]+@', text)
                and not re.fullmatch(r'[\d\W]+', text) and len(text) < 12000)


def ui_nodes(path):
    for node in ET.parse(path).findall('data'):
        key = node.get('name', '')
        if node.get('type') or node.get('mimetype'):
            continue
        if path.stem in ('Strings','LogStrings') or (path.stem == 'HUDT' and key not in ('Font','N','NE','NW','E','W','S','SW','SE')) or re.search(r'\.(Text|ToolTip|ToolTipText|HeaderText|Items\d*)$', key):
            value = node.findtext('value') or ''
            if eligible(value):
                yield key, value


def sources():
    # Only first-party UI projects; exclude third-party libraries and generated files.
    bases = []
    for path in ROOT.rglob('*.resx'):
        rel = path.relative_to(ROOT)
        if '.' in path.stem or any(p in rel.parts for p in ('bin','obj','obj3','.git','mono','packages')):
            continue
        if rel.parts[0] == 'ExtLibs' and rel.parts[1] not in ('Controls','Strings','ArduPilot','OSDConfigurator'):
            continue
        if list(ui_nodes(path)):
            bases.append(path)
    ui = {value for path in bases for _, value in ui_nodes(path)}
    dynamic = set(OVERRIDES)
    # Display attributes and literal presentation strings, never protocol values.
    sourcefiles = [p for p in ROOT.rglob('*.cs') if not any(x in p.relative_to(ROOT).parts for x in ('ExtLibs','bin','obj','obj2','obj3','.git','packages','MissionPlannerTests'))]
    sourcefiles += list((ROOT/'ExtLibs/Controls').glob('*.cs')) + [ROOT/'ExtLibs/ArduPilot/CurrentState.cs']
    for path in sourcefiles:
        src = path.read_text(encoding='utf-8-sig', errors='replace')
        patterns = [r'\[DisplayText\("((?:[^"\\]|\\.)*)"',
                    r'\bText\s*=\s*"((?:[^"\\]|\\.)*)"',
                    r'\bHeaderText\s*=\s*"((?:[^"\\]|\\.)*)"',
                    r'(?:Alt)?InputBox\.Show\(\s*"((?:[^"\\]|\\.)*)"',
                    r'(?:Alt)?InputBox\.Show\(\s*"(?:[^"\\]|\\.)*"\s*,\s*"((?:[^"\\]|\\.)*)"',
                    r'new ToolStripMenuItem\(\s*"((?:[^"\\]|\\.)*)"',
                    r'\.Items\.Add\(\s*"((?:[^"\\]|\\.)*)"',
                    r'CustomMessageBox\.Show\(\s*"((?:[^"\\]|\\.)*)"',
                    r'AddBackstageViewPage\(typeof\([^)]*\),\s*"((?:[^"\\]|\\.)*)"']
        for pattern in patterns:
            for text in re.findall(pattern, src):
                try:
                    text = json.loads('"'+text+'"')
                except ValueError:
                    continue
                if eligible(text):
                    dynamic.add(text)
    status = (ROOT/'ExtLibs/ArduPilot/CurrentState.cs').read_text('utf-8-sig')
    dynamic.update(re.findall(r'public\s+(?:float|double|int|uint|bool|string|ushort|long)\s+(\w+)\s*\{',status))
    mavcmd = ROOT/'mavcmd.xml'
    if mavcmd.exists():
        for element in ET.parse(mavcmd).iter():
            if eligible(element.text) and len(element.text.strip())<120:
                dynamic.add(element.text.strip())
            if len(element) == 7:
                dynamic.add(element.tag)
    for path in (ROOT/'ExtLibs/Utilities/Resources').glob('strings_*.txt'):
        for line in path.read_text('utf-8-sig').splitlines():
            if '=' in line and not line.startswith('#'):
                dynamic.add(line.split('=',1)[0])
    params = set()
    for path in [ROOT/'ParameterMetaDataBackup.xml'] + list((HERE/'metadata').glob('*.xml')):
        for e in ET.parse(path).iter():
            if e.tag in ('Description', 'DisplayName') and eligible(e.text):
                params.add(e.text)
            if e.tag == 'param':
                for key in ('humanName','documentation'):
                    if eligible(e.get(key)):
                        params.add(e.get(key))
            if e.tag == 'value' and eligible(e.text):
                params.add(e.text)
    return bases, ui, dynamic, params


def placeholders(text):
    if text.strip() in COMMAND_IDS or re.fullmatch(r'[A-Z][A-Z0-9_]+',text.strip()): return []
    return sorted(value.rstrip('.,;)。；，）') if value.startswith(('https://','http://')) else value
                  for value in re.findall(r'\{\d+(?:[^{}]*)\}|\((?:dist|speed|alt)\)|https?://[^\s<>]+|(?<![A-Za-z0-9_])[A-Z][A-Z0-9]*_[A-Z0-9_]+(?![A-Za-z0-9_])', text))


def translate_batch(texts, language):
    protected={}
    def protect(match):
        key='ZXQ%05dQXZ'%len(protected)
        protected[key]=match.group(0)
        return key
    safe=[text.replace('_',' ') if text in COMMAND_IDS or re.fullmatch(r'[A-Z][A-Z0-9_]+',text) else re.sub(r'\{\d+(?:[^{}]*)\}|\((?:dist|speed|alt)\)|https?://[^\s<>]+|\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b',protect,text) for text in texts]
    query = '\n'.join('[%04d]\n%s' % (i, text) for i,text in enumerate(safe))
    url = 'https://translate.googleapis.com/translate_a/single?' + urllib.parse.urlencode(
        dict(client='gtx', sl='en', tl=language, dt='t', q=query))
    for attempt in range(4):
        try:
            request = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
            data = json.loads(urllib.request.urlopen(request, timeout=50).read())
            translated = ''.join(p[0] or '' for p in data[0])
            for key,original in protected.items():
                translated=re.sub(key,lambda m:original,translated,flags=re.I)
            parts = re.split(r'\[\s*(\d{4})\s*\]\s*', translated)
            result = {int(parts[i]): parts[i+1].strip() for i in range(1,len(parts)-1,2)}
            if set(result) != set(range(len(texts))):
                raise ValueError('Translation batch boundaries changed')
            answers = {}
            for i, original in enumerate(texts):
                value = result[i]
                # Preserve technical units and .NET formatting placeholders exactly.
                value = re.sub(r'\{\s*(\d+)\s*\}', r'{\1}', value)
                if placeholders(original) != placeholders(value):
                    raise ValueError('Formatting or technical token changed')
                answers[original] = value
            return answers
        except ValueError as error:
            if len(texts)>1:
                mid=len(texts)//2
                return {**translate_batch(texts[:mid],language),**translate_batch(texts[mid:],language)}
            FAILED.append({'language':language,'english':texts[0],'candidate':locals().get('value',''),'reason':str(error)})
            return {}
        except Exception:
            if attempt == 3:
                if len(texts) > 1:
                    mid = len(texts)//2
                    return {**translate_batch(texts[:mid],language),**translate_batch(texts[mid:],language)}
                raise
            time.sleep(1+attempt*2)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--generate', action='store_true')
    parser.add_argument('--languages', nargs='+', default=list(LANGUAGES))
    args=parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    bases,ui,dynamic,params=sources()
    print(json.dumps(dict(ui=len(ui),dynamic=len(dynamic),params=len(params),resource_forms=len(bases))),flush=True)
    for culture in args.languages:
        cache=OUT/(culture+'.json')
        catalog=json.loads(cache.read_text('utf-8')) if cache.exists() else {}
        catalog={english:local for english,local in catalog.items() if placeholders(english)==placeholders(local)}
        catalog={english:local for english,local in catalog.items() if not (english in COMMAND_IDS and english==local and '_' in english)}
        if culture=='zh-Hans':
            # Seed only usable Chinese strings from existing translations.
            for base in bases:
                localized=base.with_name(base.stem+'.zh-Hans.resx')
                if localized.exists():
                    old=dict(ui_nodes(localized))
                    # ui_nodes filters only English-bearing strings; inspect Chinese too.
                    old={n.get('name'):n.findtext('value') for n in ET.parse(localized).findall('data')}
                    for key,english in ui_nodes(base):
                        value=old.get(key)
                        if value and re.search('[\u4e00-\u9fff]',value) and '\n'+english not in value and ' / '+english not in value:
                            if sorted(re.findall(r'\{\d+(?:[^{}]*)\}',english))==sorted(re.findall(r'\{\d+(?:[^{}]*)\}',value)):
                                catalog.setdefault(english,value.strip())
            catalog.update(OVERRIDES)
            for line in (ROOT/'ExtLibs/Utilities/Resources/strings_zhHans.txt').read_text('utf-8-sig').splitlines():
                if '=' in line and not line.startswith('#'):
                    english,local=line.split('=',1)
                    if english and local and placeholders(english)==placeholders(local):
                        catalog[english]=local
        overrides=HERE/'reviewed-overrides.json'
        if overrides.exists(): catalog.update(json.loads(overrides.read_text('utf-8')).get(culture,{}))
        for name in ('Maestro','ArduTracker','ArduPilot','Mission Planner','MAVLink','MAVFTP','GPS','RTK','EKF','COM'):
            if name in catalog: catalog[name]=name
        todo=sorted((ui|dynamic|params)-catalog.keys())
        batches=[]; batch=[]; length=0
        for text in todo:
            if batch and length+len(text)>2300:
                batches.append(batch); batch=[]; length=0
            batch.append(text); length+=len(text)+12
        if batch: batches.append(batch)
        print(culture,'pending',len(todo),'batches',len(batches),flush=True)
        errors=[]
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            pending={pool.submit(translate_batch,b,LANGUAGES[culture]):b for b in batches}
            for i,future in enumerate(concurrent.futures.as_completed(pending)):
                try: catalog.update(future.result())
                except Exception as e: errors.append(str(e))
                if i%10==0 or i==len(batches)-1:
                    cache.write_text(json.dumps(catalog,ensure_ascii=False,indent=2,sort_keys=True)+'\n','utf-8')
                    print(culture,i+1,'/',len(batches),'entries',len(catalog),'errors',len(errors),flush=True)
        cache.write_text(json.dumps(catalog,ensure_ascii=False,indent=2,sort_keys=True)+'\n','utf-8')
        if args.generate:
            for base in bases:
                destination=base.with_name(base.stem+'.'+culture+'.resx')
                # Keep base geometry. Localized geometry often assumes shorter monolingual labels.
                tree=ET.parse(base)
                wanted=dict(ui_nodes(base))
                for node in list(tree.getroot()):
                    if node.tag!='data' or node.get('name') not in wanted:
                        if node.tag!='resheader': tree.getroot().remove(node)
                        continue
                    english=wanted[node.get('name')]
                    value=catalog.get(english,english)
                    if value!=english:
                        node.find('value').text=value+' / '+english if '\n' not in english and len(english)<85 else value+'\n\n'+english
                ET.indent(tree,space='  ')
                tree.write(destination,encoding='utf-8',xml_declaration=True)
        report={'ui':len(ui),'dynamic':len(dynamic),'parameters':len(params),'catalog':len(catalog),
                'missing_ui':sorted(ui-catalog.keys()),'missing_dynamic':sorted(dynamic-catalog.keys()),
                'missing_parameters':sorted(params-catalog.keys()),'machine_translation_errors':errors,
                'rejected_translations':[f for f in FAILED if f['language']==LANGUAGES[culture]]}
        (HERE/('coverage.'+culture+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
        print(culture,'COMPLETE',len(catalog),'missing',len((ui|dynamic|params)-catalog.keys()),flush=True)

if __name__=='__main__': main()
