"""Build a destination-owned dashboard overlay, never copying a populated lookup."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parent
src = root.parent
static = src / 'appserver/static'
view = ET.parse(src/'default/data/ui/views/roadmap.xml').getroot()
js = (static/view.attrib['script']).read_text()
css = (static/view.attrib['stylesheet']).read_bytes()

def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Unexpected upstream schedule adapter; review before packaging')
    return source.replace(old, new)

# Scope both the fixed search and the optional editor to the owning app.
resolver = r'''function scheduleAppId() {
    const m = /\/app\/([A-Za-z0-9_][A-Za-z0-9_.-]*)\/[A-Za-z0-9_.-]+\/?$/.exec(window.location.pathname);
    if (!m) throw new Error('Open the schedule from its Splunk app dashboard route.');
    return m[1];
}
'''
js = replace_once(js, "app: 'cdp_roadmap', search: query", 'app: scheduleAppId(), search: query')
js = replace_once(js, "'?namespace=cdp_roadmap&lookup=cdp_roadmap.csv", "'?namespace=' + encodeURIComponent(scheduleAppId()) + '&lookup=program_schedule.csv")
assert js.count('cdp_roadmap.csv') == 2
js = resolver + js.replace('cdp_roadmap.csv', 'program_schedule.csv')
assert 'cdp_roadmap' not in js and '@license React' in js
view.set('script', 'program-schedule-portable-1.js'); view.set('stylesheet', 'program-schedule-portable-1.css')
view.set('hideAppBar', 'false')
ns = view.find('.//noscript'); assert ns is not None
ns.clear(); ns.text = 'Enable JavaScript to view the program schedule.'
files = {'default/data/ui/views/program_schedule.xml':ET.tostring(view, encoding='utf-8'),
         'appserver/static/'+view.attrib['script']:js.encode(), 'appserver/static/'+view.attrib['stylesheet']:css,
         'lookups/program_schedule.csv':b'id,project,project_category,workstream,milestone,timeline_label,start_date,end_date,status,owner,dependency_ids,acceptance_criteria\n',
         'README.md':(root/'README.md').read_bytes()}
out = root/'program-schedule-portable.zip'
with ZipFile(out, 'w') as z:
    for path,data in sorted(files.items()): z.writestr(ZipInfo(path), data, compress_type=ZIP_DEFLATED)
with ZipFile(out) as z:
    assert z.testzip() is None and len(z.namelist())==len(files) and all(z.read(k)==v for k,v in files.items())
print(out)
