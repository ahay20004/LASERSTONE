import unittest, threading, tempfile, io, zipfile, json, urllib.request, urllib.error
from http.server import HTTPServer
from .app import Handler
from docx import Document
class HTTPTests(unittest.TestCase):
 def setUp(self):
  self.server=HTTPServer(('127.0.0.1',0),Handler); self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.url='http://127.0.0.1:'+str(self.server.server_port)
  d=Document();d.add_paragraph('Original');b=io.BytesIO();d.save(b);self.doc=b.getvalue()
 def tearDown(self): self.server.shutdown();self.server.server_close();self.thread.join()
 def post(self,action,edits=None,origin=None):
  fields=[('source',self.doc),('reviewer',self.doc),('action',action.encode())]
  if edits is not None:fields.append(('edits',json.dumps(edits).encode()))
  body=b''.join(b'--LSBOUND\r\nContent-Disposition: form-data; name="'+k.encode()+b'"\r\n\r\n'+v+b'\r\n' for k,v in fields)+b'--LSBOUND--\r\n'
  headers={'Content-Type':'multipart/form-data; boundary=LSBOUND','Origin':self.url if origin is None else origin}
  return urllib.request.urlopen(urllib.request.Request(self.url,body,headers))
 def test_get(self): self.assertIn(b'Research Studio',urllib.request.urlopen(self.url).read())
 def test_audit(self): self.assertIn(b'REVIEW_REQUIRED',self.post('audit').read())
 def test_export(self):
  z=zipfile.ZipFile(io.BytesIO(self.post('export',[dict(index=0,original='Original',replacement='Revised',approved=True)]).read()));self.assertEqual(Document(io.BytesIO(z.read('manuscript.docx'))).paragraphs[0].text,'Revised')
 def test_unapproved(self):
  with self.assertRaises(urllib.error.HTTPError) as e:self.post('export',[dict(index=0,original='Original',replacement='Revised',approved=False)])
  self.assertEqual(e.exception.code,400)
 def test_cross_origin(self):
  with self.assertRaises(urllib.error.HTTPError) as e:self.post('audit',origin='https://example.com')
  self.assertEqual(e.exception.code,400)

 def test_private_response_headers(self):
  with urllib.request.urlopen(self.url) as response:
   self.assertEqual(response.headers['Cache-Control'], 'no-store')
   self.assertIn("frame-ancestors 'none'", response.headers['Content-Security-Policy'])

 def test_rejects_request_without_origin(self):
  request=urllib.request.Request(self.url, b'', method='POST')
  with self.assertRaises(urllib.error.HTTPError) as response:
   urllib.request.urlopen(request)
  self.assertEqual(response.exception.code, 400)
