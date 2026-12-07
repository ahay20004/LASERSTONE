import unittest,tempfile
from pathlib import Path
from docx import Document
from .studio import audit,export
class StudioTests(unittest.TestCase):
 def test_cycle(self):
  with tempfile.TemporaryDirectory() as t:
   a=Path(t)/'a.docx';b=Path(t)/'b.docx';d=Document();d.add_paragraph('Original');d.add_table(rows=1,cols=1);d.save(a)
   before=audit(a);e={'index':0,'original':'Original','replacement':'Revised','approved':True};after=export(a,b,[e]);self.assertEqual(after['tables'],1);self.assertEqual(audit(a),before);self.assertEqual(Document(b).paragraphs[0].runs[0].font.color.rgb.__str__(),'008000')
   for bad in [dict(e,approved=False),dict(e,original='stale')]:
    with self.assertRaises(ValueError):export(a,b,[bad])
 def test_complex(self):
  with tempfile.TemporaryDirectory() as t:
   a=Path(t)/'a.docx';b=Path(t)/'b.docx';d=Document();p=d.add_paragraph('a');p.add_run('b');d.save(a)
   with self.assertRaises(ValueError):export(a,b,[{'index':0,'original':'ab','replacement':'c','approved':True}])
