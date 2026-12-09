"""Snapshot public upstream parameter prose for reproducible offline catalogs."""
import concurrent.futures, gzip, hashlib, json, pathlib, urllib.request
import xml.etree.ElementTree as ET
HERE=pathlib.Path(__file__).resolve().parent
DEST=HERE/'metadata'
DEST.mkdir(exist_ok=True)
def fetch(vehicle):
    url=f'https://autotest.ardupilot.org/Parameters/{vehicle}/apm.pdef.xml.gz'
    data=gzip.decompress(urllib.request.urlopen(url,timeout=60).read())
    ET.fromstring(data)
    (DEST/(vehicle+'.xml')).write_bytes(data)
    return {'vehicle':vehicle,'url':url,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    result=list(pool.map(fetch,['ArduCopter','ArduPlane','Rover','ArduSub','AntennaTracker']))
(HERE/'metadata-sources.json').write_text(json.dumps(result,indent=2)+'\n','utf-8')
print(json.dumps(result,indent=2))
