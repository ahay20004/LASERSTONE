from copy import deepcopy
from unittest import TestCase

from scientific_discovery import POLICY, fingerprint, validate


class DiscoveryContractTests(TestCase):
    def setUp(self):
        self.hashes={"plan.json":"a"*64,"results.json":"b"*64}
        self.plan={"new_settings":{"blue_nm":[440],"red_nm":[660],"fwhm_nm":[12]}}
        self.result={"source_manifest_sha256":"c"*64,"plan_sha256":"a"*64,"status":"PASS",
            "scope":"COMPUTATIONAL_ONLY","independent_physical_validation":False,"rank_agreements":4,
            "counts":{"blue":{"settings":1,"changed":1},"red":{"settings":1,"changed":0}},
            "outcomes":[{"band":"blue","center_nm":440,"fwhm_nm":12,
                         "first_choices":{"publisher":"B","substitution":"A"}},
                        {"band":"red","center_nm":660,"fwhm_nm":12,
                         "first_choices":{"publisher":"A","substitution":"A"}}]}
        receipts={f"cap-{i}":{"proof":i} for i in range(3)}
        self.state={"id":"project","run":{"source_manifest_sha256":"c"*64},
            "ssi":{"jobs":{key:{"status":"VERIFIED","receipt":value} for key,value in receipts.items()}},
            "sfi":{"signals":{"foresight":{"signal_id":"case-forecast","status":"ABSTAINED"}}}}
        nodes=[]

        def put(identifier,kind,links=(),**values):
            nodes.append(dict(id=identifier,kind=kind,statement="Reviewed case entry",links=list(links),**values))

        put("S1","source",url="https://example.org/source",review_status="PRIMARY_REVIEWED")
        put("F1","foundation",("S1",))
        put("G1","gap",("F1",),category="methodological",assessment="VERIFIED_WITHIN_CASE")
        for key,other in (("H1","H0"),("H0","H1")):
            hypothesis={k:"fixture" for k in ("title","original_equation","proposed_equation",
                                              "modification_rationale","author","version")}
            hypothesis.update({k:["fixture"] for k in ("assumptions","domain_of_validity","observables",
                                                        "falsifiable_predictions","source_references")})
            hypothesis["theory_id"]=key
            put(key,"hypothesis",("G1",),proposal=hypothesis,scope="Fixed settings",
                disconfirmation="Opposite observed outcome",competitors=[other])
        put("T1","test",("H0","H1"),status="EXECUTED",acceptance_criteria="All settings checked")
        put("R1","result",("T1",),scope="COMPUTATIONAL_ONLY",evidence_sha256="b"*64)
        decision={key:"Scoped and checked" for key in ("criterion","compatibility","tradeoff","uncertainty","verification")}
        put("P1","partial",("G1","R1"),**decision)
        put("I1","integrated",("P1",),**decision)
        put("V1","foresight",("I1",),future="PROBABLE",signal_id="case-forecast",
            assessment="ABSTAINED",condition="Require calibrated outcomes")
        claim={key:"scoped" for key in ("claim_id","claim_text","source_id","method","parameters",
                                         "conditions","result","limitations","manuscript_location")}
        claim.update(evidence_type="derived",source_sha256="b"*64)
        self.dossier={"project":"project","protocol":POLICY,"source_manifest_sha256":"c"*64,
           "ssi_receipts":{k:fingerprint(v) for k,v in receipts.items()},"nodes":nodes,
           "claims":[claim],"contradictions":[{"status":"OPEN","reason":"Unmeasured conditions"}]}

    def test_computational_evidence_remains_separate_from_acceptance(self):
        output=validate(self.dossier,self.state,self.plan,self.result,self.hashes)
        self.assertEqual(output["metrics"]["reproducibility"]["numerator"],4)
        self.assertEqual(output["metrics"]["gap_to_test_traceability"]["value"],1)
        self.assertFalse(output["independent_physical_validation"])
        self.assertFalse(output["release_authorized"])

    def test_plan_tampering_and_unsupported_probability_are_rejected(self):
        altered=deepcopy(self.result)
        altered["plan_sha256"]="d"*64
        with self.assertRaisesRegex(ValueError,"plan"):
            validate(self.dossier,self.state,self.plan,altered,self.hashes)
        altered=deepcopy(self.dossier)
        altered["nodes"][-1]["assessment"]="ISSUED"
        with self.assertRaisesRegex(ValueError,"Foresight"):
            validate(altered,self.state,self.plan,self.result,self.hashes)

    def test_incomplete_competition_or_changed_denominator_is_rejected(self):
        self.result["counts"]["blue"]["settings"]=2
        with self.assertRaisesRegex(ValueError,"denominators"):
            validate(self.dossier,self.state,self.plan,self.result,self.hashes)
        self.result["counts"]["blue"]["settings"]=1
        next(node for node in self.dossier["nodes"] if node["id"]=="H0")["competitors"]=[]
        with self.assertRaisesRegex(ValueError,"reciprocal"):
            validate(self.dossier,self.state,self.plan,self.result,self.hashes)
