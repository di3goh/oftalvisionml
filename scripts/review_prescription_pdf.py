import os
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from types import SimpleNamespace
from datetime import date
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from clinic.clinical_documents import build_pdf
import pdfplumber
import pypdfium2 as pdfium
out=Path('outputs/prescription-review'); out.mkdir(parents=True,exist_ok=True)
patient=SimpleNamespace(full_name='Paciente de ejemplo',dni='00000000',age_on=lambda day:40)
row={'composition':'PARACETAMOL 1 G','presentation':'TABLETA','dose':'1 tableta','frequency':'Cada 8 horas','duration':'3 dias','route':'Oral','instructions':''}
for label,count in [('short',1),('four',4),('five',5),('six',6),('long',24)]:
 medications = [dict(row) for i in range(count)]
 if label == 'short':
  medications += [{'brand':'Gotas de ejemplo','composition':'COMPONENTE DE EJEMPLO 0.4 %','quantity':'10 ML','presentation':'GOTA','dose':'1 gota','route':'Oftalmica'}, {'composition':'PARACETAMOL 500 MG','presentation':'TABLETA'}]
 if label in ('four', 'five', 'six'):
  medications[-2:] = [
   {'brand':'Gotas de ejemplo','composition':'COMPONENTE DE EJEMPLO 0.4 %','quantity':'10 ML','presentation':'GOTA','dose':'1 gota','route':'Oftalmica'},
   {'brand':'Ungüento de ejemplo','composition':'COMPONENTE A 0.5 G + COMPONENTE B 1 000 000 UI','presentation':'UNGÜENTO','quantity':'6 GR','route':'Oftalmica'},
  ]
 payload={'medications':medications,'professional_name':'Profesional de ejemplo',
          'diagnosis':'Diagnóstico de ejemplo','instructions':'Indicaciones de ejemplo'}
 document=SimpleNamespace(payload=payload,clinical_date=date(2026,11,5),patient=patient,document_type='medications',created_by=None,document_number='MUESTRA-001')
 path=out/f'{label}.pdf'; path.write_bytes(build_pdf(document))
 with pdfplumber.open(path) as pdf:
  assert all(text in pdf.pages[0].extract_text() for text in ['Dosis','Frecuencia','Duraci'])
  signature=[(i,w) for i,page in enumerate(pdf.pages) for w in page.extract_words() if w['text']=='Firma']
  assert len(pdf.pages) == (1 if label != 'long' else 2)
  assert len(signature)==1 and signature[0][0]==0
  assert signature[0][1]['top'] < 180 and signature[0][1]['x0'] > pdf.pages[0].width / 2
  assert 'Sin registrar' not in '\n'.join(p.extract_text() for p in pdf.pages)
  print(label,'pages:',len(pdf.pages),'signature:',round(signature[0][1]['top']))
 with pdfium.PdfDocument(str(path)) as pdf:
  for i,page in enumerate(pdf):
   bitmap = page.render(scale=1.2)
   bitmap.to_pil().save(out/f'{label}-{i+1}.png')
   page.close()
