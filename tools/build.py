"""Builds a hosting-agnostic production folder (dist/) from the preview source (site/).
Swaps preview-only workarounds for production assets: binary meshopt GLB, self-hosted minified three.js, self-hosted fonts."""
import os, re, shutil
# Paths resolve from this package (tools/ next to site/ and model/); override with MWM_DIST / MWM_NODE_MODULES.
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC=os.path.join(ROOT,"site"); DST=os.environ.get("MWM_DIST",os.path.join(ROOT,"dist"))
NM=os.environ.get("MWM_NODE_MODULES",os.path.join(ROOT,"node_modules")).rstrip("/")+"/"
for need in (SRC, NM+"three/build/three.module.min.js", os.path.join(ROOT,"model","wheel-meshopt.glb")):
    if not os.path.exists(need): raise SystemExit(f"build.py: missing {need} (npm i the packages listed in README.txt, or set MWM_NODE_MODULES)")
DOMAIN="https://www.magwheelmedic.com.au/"
shutil.rmtree(DST,ignore_errors=True)
shutil.copytree(SRC,DST,ignore=shutil.ignore_patterns(".git",".gitignore","wheel.glb.b64.txt"))
shutil.copy(os.path.join(ROOT,"model","wheel-meshopt.glb"),DST+"/assets/wheel.glb")          # 1.1 MB meshopt + webp
for rel in ["build/three.module.min.js","examples/jsm/loaders/GLTFLoader.js","examples/jsm/utils/BufferGeometryUtils.js",
            "examples/jsm/environments/RoomEnvironment.js","examples/jsm/libs/meshopt_decoder.module.js"]:
    os.makedirs(os.path.dirname(f"{DST}/vendor/three/{rel}"),exist_ok=True); shutil.copy(NM+"three/"+rel,f"{DST}/vendor/three/{rel}")
shutil.copy(NM+"three/LICENSE",f"{DST}/vendor/three/LICENSE")
F={"archivo.woff2":"@fontsource-variable/archivo/files/archivo-latin-wdth-normal.woff2","plex400.woff2":"@fontsource/ibm-plex-sans/files/ibm-plex-sans-latin-400-normal.woff2",
   "plex500.woff2":"@fontsource/ibm-plex-sans/files/ibm-plex-sans-latin-500-normal.woff2","plex600.woff2":"@fontsource/ibm-plex-sans/files/ibm-plex-sans-latin-600-normal.woff2",
   "mono500.woff2":"@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-500-normal.woff2"}
os.makedirs(DST+"/assets/fonts",exist_ok=True)
for k,v in F.items(): shutil.copy(NM+v,f"{DST}/assets/fonts/{k}")
s=open(DST+"/index.html").read()
fontcss='''<link rel="preload" href="assets/fonts/archivo.woff2" as="font" type="font/woff2" crossorigin>
<style>
@font-face{font-family:"Archivo";src:url(assets/fonts/archivo.woff2) format("woff2");font-weight:100 900;font-stretch:62% 125%;font-display:swap}
@font-face{font-family:"IBM Plex Sans";src:url(assets/fonts/plex400.woff2) format("woff2");font-weight:400;font-display:swap}
@font-face{font-family:"IBM Plex Sans";src:url(assets/fonts/plex500.woff2) format("woff2");font-weight:500;font-display:swap}
@font-face{font-family:"IBM Plex Sans";src:url(assets/fonts/plex600.woff2) format("woff2");font-weight:600;font-display:swap}
@font-face{font-family:"IBM Plex Mono";src:url(assets/fonts/mono500.woff2) format("woff2");font-weight:500;font-display:swap}
</style>'''
s=re.sub(r'<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n<link href="https://fonts.googleapis.com/css2[^>]+>',fontcss,s)
assert "fonts.googleapis" not in s
s=s.replace('{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}',
            '{"imports":{"three":"./vendor/three/build/three.module.min.js","three/addons/":"./vendor/three/examples/jsm/"}}')
s=s.replace("const MODEL={url:'assets/wheel.glb.b64.txt',b64:true};","const MODEL={url:'assets/wheel.glb',b64:false};")
assert "jsdelivr" not in s and "b64:false" in s
# build stamp: lets QA confirm which build a host is serving (view-source / curl)
import hashlib
s=s.replace('<meta charset="utf-8">','<meta charset="utf-8">\n<meta name="mwm-build" content="'+hashlib.sha256(s.encode()).hexdigest()[:12]+'">',1)
open(DST+"/index.html","w").write(s)
open(DST+"/robots.txt","w").write(f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}sitemap.xml\n")
open(DST+"/sitemap.xml","w").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  <url><loc>{DOMAIN}</loc><lastmod>2026-11-28</lastmod></url>\n</urlset>\n')
tot=sum(os.path.getsize(os.path.join(r,f)) for r,_,fs in os.walk(DST) for f in fs)
print("dist built", round(tot/1024),"KB")
