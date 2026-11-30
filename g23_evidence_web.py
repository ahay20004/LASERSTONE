"""Local-only responsive evidence preview; not a public deployment."""
import json
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from html import escape
from g23_spectral_evidence_hub import analyze_record

BRANDING_ASSETS = {'/mobile/branding/favicon.ico': 'image/x-icon', '/mobile/branding/laserstone-180.png': 'image/png', '/mobile/branding/laserstone-192.png': 'image/png', '/mobile/branding/laserstone-512.png': 'image/png'}

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>LASERSTONE Spectral Evidence</title>
<link rel="icon" href="/mobile/branding/favicon.ico"><link rel="apple-touch-icon" href="/mobile/branding/laserstone-180.png"><link rel="manifest" href="/mobile/manifest.webmanifest"><meta name="theme-color" content="#10253b">
<style>body{font:16px system-ui;margin:1rem auto;padding:0 1rem;max-width:760px;background:#f5f7fa;color:#172638}textarea,button{box-sizing:border-box;width:100%;font:inherit;padding:12px}textarea{height:240px}button{background:#17634c;color:white;border:0;border-radius:8px;margin-top:12px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:white;padding:16px}h1{font-size:1.5rem}</style>
<h1>LASERSTONE™</h1><h2>Spectral Evidence / الأدلة الطيفية</h2>
<p>Local preview. Spectral evidence does not establish laser gain.</p>
<section style="background:white;padding:16px;border-radius:12px;margin-bottom:16px">
<h2>Welcome / مرحباً بكم</h2>
<label for="role">Researcher / الباحث</label>
<select id="role"><option>Researcher / باحث</option><option>Student / طالب</option><option>Faculty / عضو هيئة تدريس</option></select>
<h3>Scientific inputs / المدخلات العلمية</h3>
<label>PhotochemCAD ID <input id="pid"></label><br>
<label>Compound / المادة <input id="compound"></label><br>
<label>Source URL <input id="source" type="url"></label><br>
<label>Absorption (nm) <input id="abs" type="number" min="0" step="any"></label><br>
<label>Emission (nm) <input id="em" type="number" min="0" step="any"></label><br>
<label>Extinction (M⁻¹ cm⁻¹) <input id="eps" type="number" min="0" step="any"></label><br>
<label>Quantum yield (0–1) <input id="phi" type="number" min="0" max="1" step="any"></label>
<button id="prepare" type="button">Prepare evidence / تجهيز البيانات</button>
<p>Only enter values supported by the cited source. / أدخل القيم المدعومة بالمصدر فقط.</p>
</section>
<label for="raw">Evidence JSON — advanced / متقدم</label><textarea id="raw" placeholder="Paste sourced JSON"></textarea>
<button id="run">Analyze / تحليل</button><section id="summary" aria-live="polite" style="background:white;padding:16px;margin-top:16px;border-radius:12px" hidden></section><details><summary>Audit report / تقرير التدقيق</summary><pre id="result" aria-live="polite"></pre></details>
<script>document.getElementById('prepare').onclick=()=>{const v=id=>document.getElementById(id).value.trim();const raw={photochemcad_id:v('pid'),name:v('compound'),source_url:v('source')};for(const [id,key] of [['abs','lambda_abs_nm'],['em','lambda_em_nm'],['eps','epsilon_M_cm'],['phi','phi_f']]){if(v(id)!=='')raw[key]=Number(v(id));}document.getElementById('raw').value=JSON.stringify(raw,null,2);};document.getElementById('run').onclick=async()=>{const out=document.getElementById('result');try{const r=await fetch('/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:document.getElementById('raw').value});const data=await r.json();out.textContent=JSON.stringify(data,null,2);const panel=document.getElementById('summary');panel.replaceChildren();panel.hidden=false;const add=(tag,value)=>{const node=document.createElement(tag);node.textContent=value;panel.appendChild(node)};if(!r.ok||!data.trace||!data.output){add('p','Analysis unavailable / تعذر التحليل');return;}const p=data.evidence.physical_analysis;const fmt=(v,u)=>typeof v==='number'&&Number.isFinite(v)?Number(v.toPrecision(7))+' '+u:'Not available / غير متاح';add('h2','Scientific results / النتائج العلمية');for(const [label,value,unit] of [['Absorption / الامتصاص',p.lambda_abs_nm,'nm'],['Emission / الانبعاث',p.lambda_em_nm,'nm'],['Stokes shift / إزاحة ستوكس',p.stokes_shift_nm,'nm'],['Photon energy / طاقة الفوتون',data.output.derived_photon_energy_ev,'eV'],['Evidence completeness / اكتمال الأدلة',p.evidence_completeness_score,'%']])add('p',label+': '+fmt(value,unit));add('p','Ready classification / تصنيف الجاهزية: '+data.compatibility.ready_engines.length);add('p','Blocked / محجوب: '+data.compatibility.blocked_engines.length);add('h3','Spectral peak positions / مواقع القمم الطيفية');const peaks=[['Absorption',p.lambda_abs_nm,'#2563eb'],['Emission',p.lambda_em_nm,'#15803d']].filter(x=>typeof x[1]==='number'&&Number.isFinite(x[1])&&x[1]>0);if(peaks.length){const lo=Math.min(...peaks.map(x=>x[1])),hi=Math.max(...peaks.map(x=>x[1]));const pad=Math.max((hi-lo)*0.2,10);const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 320 120');svg.setAttribute('width','100%');svg.setAttribute('role','img');svg.setAttribute('aria-label','Spectral peak positions, not measured spectra');const draw=(tag,attrs,label)=>{const n=document.createElementNS(svg.namespaceURI,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);if(label)n.textContent=label;svg.appendChild(n)};draw('line',{x1:20,y1:90,x2:300,y2:90,stroke:'#334155'});peaks.forEach(([label,value,color],i)=>{const x=20+280*(value-lo+pad)/(hi-lo+2*pad);draw('line',{x1:x,x2:x,y1:35+i*20,y2:90,stroke:color,'stroke-width':3});draw('text',{x:160,y:15+i*20,'text-anchor':'middle',fill:color,'font-size':11},label+' '+value+' nm')});draw('text',{x:160,y:110,'text-anchor':'middle','font-size':11},'Wavelength (nm)');panel.appendChild(svg);add('p','Peak markers only; not measured spectra / مواقع القمم فقط، وليست أطيافاً مقاسة');}const save=document.createElement('button');save.textContent='Export audit JSON / تصدير التقرير';save.onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='LASERSTONE-evidence-report.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};panel.appendChild(save);add('h3','Scientific governance / الحوكمة العلمية');for(const line of data.interpretation)add('p',line);add('p','Spectral evidence only / الأدلة الطيفية فقط')}catch(e){document.getElementById('summary').hidden=true;out.textContent='Analysis unavailable'}};</script></html>"""

def analyze_payload(payload):
    return json.dumps(analyze_record(json.loads(payload)), ensure_ascii=False, allow_nan=False)

class Handler(BaseHTTPRequestHandler):
    def respond(self, status, body, content_type):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.respond(200, PAGE, "text/html")
        elif self.path in BRANDING_ASSETS:
            asset = Path(__file__).resolve().parent / self.path.lstrip("/")
            self.respond(200, asset.read_bytes(), BRANDING_ASSETS[self.path])
        elif self.path in ("/mobile/manifest.webmanifest", "/mobile/icon.svg"):
            asset = Path(__file__).resolve().parent / self.path.lstrip("/")
            self.respond(200, asset.read_text(encoding="utf-8"), "application/manifest+json" if asset.suffix == ".webmanifest" else "image/svg+xml")
        else:
            self.respond(404, "Not found", "text/plain")

    def do_POST(self):
        if self.path != "/analyze":
            self.respond(404, "Not found", "text/plain")
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 65536 or self.headers.get_content_type() != "application/json":
                raise ValueError("Expected JSON up to 64 KiB")
            result = analyze_payload(self.rfile.read(size))
            self.respond(200, result, "application/json")
        except (ValueError, TypeError, OverflowError):
            self.respond(400, '{"error":"Invalid evidence record"}', "application/json")

if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
