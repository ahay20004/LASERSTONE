import base64
import io
import json
import unittest
from unittest.mock import patch
from g23_cloud import application

class CloudTests(unittest.TestCase):
    def call(self, password="", auth="", path="/", method="GET", payload=b""):
        statuses=[]
        env=dict(PATH_INFO=path, REQUEST_METHOD=method, HTTP_AUTHORIZATION=auth, CONTENT_LENGTH=str(len(payload)), CONTENT_TYPE="application/json")
        env["wsgi.input"]=io.BytesIO(payload)
        with patch.dict("os.environ", {"LASERSTONE_PASSWORD":password}):
            body=b"".join(application(env, lambda status, headers: statuses.append(status)))
        return statuses[0], body
    def test_fail_closed(self):
        self.assertTrue(self.call()[0].startswith("503"))
    def test_unauthorized(self):
        self.assertTrue(self.call("x"*32)[0].startswith("401"))
        self.assertTrue(self.call("x"*32,path="/analyze",method="POST")[0].startswith("401"))
    def test_authorized(self):
        password="x"*32
        auth="Basic "+base64.b64encode(("owner:"+password).encode()).decode()
        self.assertTrue(self.call(password,auth)[0].startswith("200"))
        raw=dict(photochemcad_id="synthetic",name="synthetic",source_url="https://example.org",lambda_abs_nm=476,lambda_em_nm=510)
        status,body=self.call(password,auth,"/analyze","POST",json.dumps(raw).encode())
        self.assertTrue(status.startswith("200"))
        self.assertEqual(json.loads(body)["validation_scope"],"SPECTRAL_EVIDENCE_ONLY")
