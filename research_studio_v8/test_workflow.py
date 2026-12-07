import unittest,tempfile,io,zipfile,json
from pathlib import Path
from docx import Document
from .workflow import inspect, package, screening
class WorkflowTests(unittest.TestCase):
 def test_screening_recognizes_both_numbered_reference_styles(self):
  with tempfile.TemporaryDirectory() as temp:
   path = Path(temp) / 'source.docx'
   document = Document()
   for line in ('Synthetic examples [1, 2].', 'References', '[1] First example', '2. Second example'):
    document.add_paragraph(line)
   document.save(path)
   self.assertEqual(screening(path)['citations']['missing'], [])

 def test_integrated(self):
  with tempfile.TemporaryDirectory() as t:
   a=Path(t)/'a.docx';b=Path(t)/'b.docx';d=Document();d.add_paragraph('Original');d.save(a)
   ev={'X':{'peel':['>8'],'pulp':['2']}}
   r=inspect(a,a,ev);self.assertEqual(r['spectral']['X']['DAC']['Q']['bound'],'4.00');self.assertEqual(r['decision'],'REVIEW_REQUIRED')
   z=zipfile.ZipFile(io.BytesIO(package(a,b,[{'index':0,'original':'Original','replacement':'Revised','approved':True}],a,ev)))
   self.assertEqual(Document(io.BytesIO(z.read('manuscript.docx'))).paragraphs[0].text,'Revised');self.assertFalse(json.loads(z.read('audit.json'))['spectral']['X']['physical_claim_allowed'])
 def test_no_overwrite(self):
  with tempfile.TemporaryDirectory() as t:
   a=Path(t)/'a.docx';Document().save(a)
   with self.assertRaises(ValueError):package(a,a,[])
