"""Pre-sign-off audit harness for the Mag Wheel Medic preview build.
Serves the site locally, maps CDN fonts/three.js to local copies (sandbox blocks those hosts),
then measures type, layout, a11y (axe-core), links, focus, states and resources."""
import asyncio, json, subprocess, sys, os
from playwright.async_api import async_playwright

SITE = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/mwm/site"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/home/claude/audit/baseline"
os.makedirs(OUT, exist_ok=True)
V = "/home/claude/mwm/viewer/node_modules/"
FONTS = {"archivo.woff2": V+"@fontsource-variable/archivo/files/archivo-latin-wdth-normal.woff2",
         "plex400.woff2": V+"@fontsource/ibm-plex-sans/files/ibm-plex-sans-latin-400-normal.woff2",
         "plex500.woff2": V+"@fontsource/ibm-plex-sans/files/ibm-plex-sans-latin-500-normal.woff2",
         "plex600.woff2": V+"@fontsource/ibm-plex-sans/files/ibm-plex-sans-latin-600-normal.woff2",
         "mono500.woff2": V+"@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-500-normal.woff2"}
AXE = open(V+"axe-core/axe.min.js").read()
PORT = 8771
VIEWS = {"desk1440": (1440, 900, False), "rhys1288": (1288, 652, False), "tab768": (768, 1024, True),
         "mob390": (390, 844, True), "mob360": (360, 740, True)}
TYPE_SEL = {"h1 kicker": ".hero h1 .kicker", "h1": ".hero h1", "hero p": ".hero p", "chip": ".hero .chip",
            "nav link": ".links a", "btn": ".hero .btn-spark", "outline": ".outline", "side h2": ".side-title h2",
            "side p": ".side-title p", "pchip": ".pchip", "top h2": ".top-head h2", "card h3": ".card h3", "card p": ".card p",
            "eyebrow": ".sec-head .eyebrow", "sec h2": "#procTitle", "step h3": ".step h3", "step p": ".step p",
            "num": ".num", "figcaption": ".compare figcaption", "tag": ".tag", "gal cap": ".gallery figcaption",
            "marquee": ".marquee span", "rev big": ".rev-score .big", "theme": ".themes li", "quote p": ".q p",
            "q meta": ".q footer span", "pq h2": "#pqTitle", "pq step b": ".pq-steps b", "pq step span": ".pq-steps span",
            "pq meta": ".pq-meta", "foot h3": ".foot-col h3", "foot link": ".foot-col a", "foot base": ".foot-base",
            "dock btn": ".dock .btn", "menu link": ".menu a"}

async def setup(ctx):
    async def three(r): await r.fulfill(path=V+"three/"+r.request.url.split("three@0.160.0/")[1], content_type="application/javascript")
    async def gcss(r): await r.fulfill(path="/home/claude/audit/fonts.css", content_type="text/css")
    async def font(r): await r.fulfill(path=FONTS[r.request.url.rsplit("/", 1)[1]], content_type="font/woff2")
    await ctx.route("**/cdn.jsdelivr.net/**", three)
    await ctx.route("**/fonts.googleapis.com/**", gcss)
    await ctx.route("**/__f/**", font)

async def page(b, w, h, mob, reduced=False, extra=None):
    ctx = await b.new_context(viewport={"width": w, "height": h}, is_mobile=mob, has_touch=mob,
                              reduced_motion="reduce" if reduced else "no-preference")
    await setup(ctx)
    pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror: "+str(e)))
    pg.on("console", lambda m: m.type == "error" and errs.append("console: "+m.text))
    await pg.goto(f"http://localhost:{PORT}/index.html", wait_until="load")
    await pg.wait_for_selector("#loader.done", state="attached", timeout=60000)
    await pg.evaluate("document.fonts.ready"); await pg.wait_for_timeout(1200)
    return ctx, pg, errs

async def scroll_to(pg, expr):
    y = await pg.evaluate(expr)
    for i in range(1, 9):  # step-scroll so scroll-driven code sees real scrolling
        await pg.evaluate(f"scrollTo(0,{y*i/8})"); await pg.wait_for_timeout(60)
    await pg.wait_for_timeout(900)

POS = {"01-hero": "0", "02-beat2": "(document.getElementById('stage').offsetHeight-innerHeight)*.53",
       "03-services": "(document.getElementById('stage').offsetHeight-innerHeight)*.93",
       "04-process": "document.getElementById('process').offsetTop+(document.getElementById('process').offsetHeight-innerHeight)*.5",
       "05-work": "document.getElementById('work').offsetTop", "06-work2": "document.getElementById('work').offsetTop+innerHeight",
       "07-reviews": "document.getElementById('reviews').offsetTop-70", "08-quote": "document.getElementById('quote').offsetTop-70",
       "09-footer": "document.documentElement.scrollHeight"}

async def main():
    srv = subprocess.Popen(["python3", "-m", "http.server", str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    R = {"views": {}}
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path="/usr/bin/google-chrome",
                                        args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
            for name, (w, h, mob) in VIEWS.items():
                ctx, pg, errs = await page(b, w, h, mob)
                V_ = {}
                V_["fontsLoaded"] = await pg.evaluate("[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+' '+f.weight)")
                V_["type"] = await pg.evaluate("""(sel)=>{const o={};for(const [k,s] of Object.entries(sel)){const e=document.querySelector(s);if(!e){o[k]=null;continue}
                  const c=getComputedStyle(e),r=e.getBoundingClientRect(),fs=parseFloat(c.fontSize);
                  o[k]={family:c.fontFamily.split(',')[0].replace(/"/g,''),size:+fs.toFixed(1),lh:c.lineHeight,weight:c.fontWeight,stretch:c.fontStretch,ls:c.letterSpacing,
                        w:Math.round(r.width),cpl:Math.round(r.width/(fs*0.5)),color:c.color}};return o}""", TYPE_SEL)
                for k, pos in POS.items():
                    await scroll_to(pg, pos)
                    if name in ("desk1440", "rhys1288", "mob390", "mob360") or k in ("01-hero", "09-footer"):
                        await pg.screenshot(path=f"{OUT}/{name}_{k}.png")
                await pg.evaluate("scrollTo(0,0)"); await pg.wait_for_timeout(600)
                V_["overflow"] = await pg.evaluate("""()=>{const W=document.documentElement.clientWidth;return {scrollWidth:document.documentElement.scrollWidth,
                   offenders:[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();const c=getComputedStyle(e);return r.width>0&&r.right>W+1&&c.position!=='fixed'&&!e.closest('.gallery,.marquee,.track,.outline,.foot-mark,.sticky,.quotes')}).slice(0,8).map(e=>e.tagName+'.'+e.className)}}""")
                V_["smallTargets"] = await pg.evaluate("""()=>[...document.querySelectorAll('a,button,input')].filter(e=>{const r=e.getBoundingClientRect();const c=getComputedStyle(e);return r.width>0&&c.visibility!=='hidden'&&c.display!=='none'&&(r.width<44||r.height<44)&&!e.closest('.panel')}).map(e=>`${e.tagName} "${(e.innerText||e.getAttribute('aria-label')||e.className).trim().slice(0,28)}" ${Math.round(e.getBoundingClientRect().width)}x${Math.round(e.getBoundingClientRect().height)}`)""")
                V_["pageHeight"] = await pg.evaluate("({total:document.documentElement.scrollHeight,vh:innerHeight,stage:document.getElementById('stage').offsetHeight,process:document.getElementById('process').offsetHeight,servicesY:document.getElementById('services').getBoundingClientRect().top+scrollY,workY:document.getElementById('work').offsetTop,quoteY:document.getElementById('quote').offsetTop})")
                if mob:
                    await pg.click("#burger"); await pg.wait_for_timeout(400)
                    await pg.screenshot(path=f"{OUT}/{name}_menu-open.png")
                    V_["menuOpen"] = await pg.evaluate("({exp:document.getElementById('burger').getAttribute('aria-expanded'),focus:document.activeElement.className})")
                    await pg.keyboard.press("Escape"); await pg.wait_for_timeout(300)
                    V_["menuAfterEsc"] = await pg.evaluate("document.getElementById('menu').classList.contains('open')")
                V_["errors"] = errs
                R["views"][name] = V_
                await ctx.close()

            # desktop deep checks
            ctx, pg, errs = await page(b, 1440, 900, False)
            await pg.add_script_tag(content=AXE)
            ax = await pg.evaluate("axe.run(document,{resultTypes:['violations']}).then(r=>r.violations.map(v=>({id:v.id,impact:v.impact,help:v.help,n:v.nodes.length,targets:v.nodes.slice(0,4).map(n=>n.target.join(' '))})))")
            R["axe"] = ax
            R["head"] = await pg.evaluate("""()=>({title:document.title,titleLen:document.title.length,desc:document.querySelector('meta[name=description]')?.content,
                descLen:(document.querySelector('meta[name=description]')?.content||'').length,lang:document.documentElement.lang,canonical:!!document.querySelector('link[rel=canonical]'),
                og:[...document.querySelectorAll('meta[property^="og:"]')].map(m=>m.getAttribute('property')),twitter:!!document.querySelector('meta[name^="twitter:"]'),
                jsonld:[...document.querySelectorAll('script[type="application/ld+json"]')].length,robotsMeta:document.querySelector('meta[name=robots]')?.content||null,
                icons:[...document.querySelectorAll('link[rel*=icon]')].map(l=>l.getAttribute('href')),
                headings:[...document.querySelectorAll('h1,h2,h3')].map(h=>h.tagName+': '+h.textContent.replace(/\\s+/g,' ').trim().slice(0,60)),
                imgs:[...document.querySelectorAll('img')].map(i=>({src:i.getAttribute('src').split('/').pop(),alt:i.getAttribute('alt'),w:i.getAttribute('width'),h:i.getAttribute('height'),lazy:i.loading})),
                links:[...document.querySelectorAll('a[href]')].map(a=>({t:(a.innerText||a.getAttribute('aria-label')||'').trim().slice(0,30),h:a.getAttribute('href'),tg:a.target,rel:a.rel})),
                wordCount:document.body.innerText.split(/\\s+/).length})""")
            # keyboard focus walk
            fw = []
            for i in range(40):
                await pg.keyboard.press("Tab"); await pg.wait_for_timeout(40)
                fw.append(await pg.evaluate("""()=>{const e=document.activeElement;if(!e||e===document.body)return null;const c=getComputedStyle(e);let op=1,n=e;while(n&&n!==document.body){op*=+getComputedStyle(n).opacity;n=n.parentElement}
                   const r=e.getBoundingClientRect();return {el:e.tagName+' '+(e.innerText||e.getAttribute('aria-label')||e.className).trim().slice(0,30),outline:c.outlineStyle+' '+c.outlineWidth,visibleOpacity:+op.toFixed(2),inView:r.bottom>0&&r.top<innerHeight}}"""))
            R["focusWalk"] = fw
            await pg.screenshot(path=f"{OUT}/desk1440_focus-after-tabs.png")
            # compare slider keyboard
            await scroll_to(pg, "document.getElementById('work').offsetTop")
            inp = pg.locator(".compare input").first
            await inp.focus(); await pg.keyboard.press("ArrowRight"); await pg.keyboard.press("ArrowRight")
            R["sliderKeyboard"] = await pg.evaluate("document.querySelector('.compare').style.getPropertyValue('--x')")
            await inp.fill("15") if False else None
            await pg.screenshot(path=f"{OUT}/desk1440_slider-focus.png")
            # resources
            R["resources"] = await pg.evaluate("""()=>{const e=performance.getEntriesByType('resource');const by={};let tot=0;
               for(const r of e){const t=r.initiatorType;const sz=r.encodedBodySize||r.transferSize||0;by[t]=(by[t]||0)+sz;tot+=sz}
               const big=e.map(r=>({n:r.name.split('/').slice(-2).join('/').slice(0,60),kb:Math.round((r.encodedBodySize||0)/1024)})).sort((a,b)=>b.kb-a.kb).slice(0,10);
               const nav=performance.getEntriesByType('navigation')[0];return {count:e.length,totalKB:Math.round(tot/1024),byTypeKB:Object.fromEntries(Object.entries(by).map(([k,v])=>[k,Math.round(v/1024)])),largest:big,docKB:Math.round((nav.encodedBodySize||0)/1024)}}""")
            R["cls"] = await pg.evaluate("new Promise(r=>{let v=0;new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)v+=e.value}).observe({type:'layout-shift',buffered:true});setTimeout(()=>r(+v.toFixed(4)),300)})")
            R["lcp"] = await pg.evaluate("new Promise(r=>{new PerformanceObserver(l=>{const e=l.getEntries().pop();r({ms:Math.round(e.startTime),el:e.element?e.element.tagName+'.'+e.element.className:null})}).observe({type:'largest-contentful-paint',buffered:true});setTimeout(()=>r(null),800)})")
            R["deskErrors"] = errs
            await ctx.close()


            # journeys: nav anchors land on their sections
            ctx, pg, errs = await page(b, 1440, 900, False)
            J={}
            for lab,target in [("Services","#services"),("Process","#process"),("Work","#work"),("Reviews","#reviews"),("Quote","#quote")]:
                await pg.evaluate("scrollTo(0,0)"); await pg.wait_for_timeout(300)
                await pg.click(f".links a[href='{target}']"); await pg.wait_for_timeout(1400)
                J[lab]=await pg.evaluate("""(t)=>{if(t==='#services'){const o=document.getElementById('pTop').style.opacity;return 'pTop opacity '+o}
                     const r=document.querySelector(t).getBoundingClientRect();return 'top '+Math.round(r.top)+' (in view: '+(r.top<innerHeight&&r.bottom>0)+')'}""", target)
            await pg.screenshot(path=f"{OUT}/desk1440_journey-quote.png")
            R["journeys"]=J
            # render loop pauses off-screen
            await pg.evaluate("scrollTo(0,document.getElementById('reviews').offsetTop)"); await pg.wait_for_timeout(800)
            R["renderOffscreen"]=await pg.evaluate("window.__mwm.state()")
            await pg.evaluate("scrollTo(0,0)"); await pg.wait_for_timeout(800)
            R["renderBack"]=await pg.evaluate("window.__mwm.state()")
            # FAQ via keyboard
            await pg.evaluate("document.querySelectorAll('#faq summary')[1].focus()"); await pg.keyboard.press("Enter"); await pg.wait_for_timeout(200)
            R["faqKeyboard"]=await pg.evaluate("document.querySelectorAll('#faq details')[1].open")
            await ctx.close()
            # slow network (~1.6 Mbps, 150 ms): loader must not wait for the model
            ctx = await b.new_context(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True); await setup(ctx)
            pg = await ctx.new_page(); cdp = await ctx.new_cdp_session(pg)
            await cdp.send("Network.enable"); await cdp.send("Network.emulateNetworkConditions",{"offline":False,"latency":150,"downloadThroughput":200000,"uploadThroughput":90000})
            t0=asyncio.get_event_loop().time()
            await pg.goto(f"http://localhost:{PORT}/index.html", wait_until="domcontentloaded")
            await pg.wait_for_selector("#loader.done", state="attached", timeout=60000); t1=asyncio.get_event_loop().time()
            await pg.screenshot(path=f"{OUT}/mob390_slow-network-after-loader.png")
            try:
                await pg.wait_for_function("window.__mwm && window.__mwm.state().ready", timeout=120000); t2=asyncio.get_event_loop().time()
            except Exception: t2=None
            R["slowNetwork"]={"loaderDone_s":round(t1-t0,1),"model3dReady_s":round(t2-t0,1) if t2 else "timeout>120s"}
            await ctx.close()
            # reduced motion
            ctx, pg, errs = await page(b, 1440, 900, False, reduced=True)
            R["reducedMotion"] = await pg.evaluate("({marquee:getComputedStyle(document.querySelector('.marquee div')).animationName,lathe:getComputedStyle(document.querySelector('.lathe .spin')).animationName,cue:getComputedStyle(document.querySelector('.cue i')).animationName})")
            await pg.screenshot(path=f"{OUT}/desk1440_reduced-motion.png"); await ctx.close()
            await b.close()

            # no WebGL fallback
            b2 = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--disable-webgl", "--disable-3d-apis"])
            ctx, pg, errs = await page(b2, 1440, 900, False)
            R["noWebGL"] = {"no3dClass": await pg.evaluate("document.querySelector('.sticky').classList.contains('no3d')"),
                            "canvas": await pg.evaluate("!!document.getElementById('gl')"), "loaderDone": await pg.evaluate("document.getElementById('loader').classList.contains('done')"), "errors": errs}
            await pg.screenshot(path=f"{OUT}/desk1440_no-webgl.png"); await ctx.close(); await b2.close()
    finally:
        srv.terminate()
    json.dump(R, open(f"{OUT}/report.json", "w"), indent=1)
    print("saved", OUT)

asyncio.run(main())
