from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
path = Path(r'D:\ai_sport_training_mediapipe\outputs\task2.docx')
with ZipFile(path) as z:
    xml = z.read('word/document.xml')
root = ET.fromstring(xml)
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
lines=[]
for p in root.findall('.//w:p', ns):
    texts=[t.text or '' for t in p.findall('.//w:t', ns)]
    line=''.join(texts).strip()
    if line:
        lines.append(line)
print('\n'.join(lines))
