import unittest,tempfile
from pathlib import Path
from docx import Document
from .research_audit import audit_details
class ResearchAuditTests(unittest.TestCase):
 def check(self,rows,refs=()):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'x.docx';d=Document()
   for a,b in rows:
    c=d.add_table(rows=1,cols=2).rows[0].cells;c[0].text=a;c[1].text=b
   if refs:
    d.add_paragraph('References')
    for r in refs:d.add_paragraph(r)
   d.save(p);return audit_details(p)
 def test_table_equations(self):
  r=self.check([('x = y','(1)'),('a > b','(2)')]);self.assertEqual(len(r['table_equation_candidates']),2);self.assertTrue(r['numbering_contiguous_in_tables'])
 def test_gap(self):self.assertFalse(self.check([('x = y','(2)')])['numbering_contiguous_in_tables'])
 def test_non_equation(self):self.assertEqual(self.check([('Sample','(1)')])['table_equation_candidates'],[])
 def test_doi(self):
  r=self.check([],['Author. https://doi.org/10.1234/example.']);self.assertEqual(r['doi_candidates'],['10.1234/example']);self.assertEqual(r['reference_accuracy'],'NOT_VERIFIED')
 def test_placeholder(self):self.assertEqual(len(self.check([],['NIST [insert version]'])['reference_placeholders']),1)
