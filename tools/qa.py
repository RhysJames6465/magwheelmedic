import sys,asyncio,subprocess,os
from playwright.async_api import async_playwright
NM="/home/claude/mwm/viewer/node_modules/three/"
async def main(out, ps):
    srv=subprocess.Popen(["python3","-m","http.server","8766"],cwd="/home/claude/mwm/site",stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    try:
      async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",proxy={"server":os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy"),"bypass":"localhost,127.0.0.1"},args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for name,(w,h,mob) in {"rhys":(1288,652,False),"wide":(1920,1080,False),"desk":(1440,900,False),"mob":(375,812,True)}.items():
          for pv in ps:
            ctx=await b.new_context(viewport={"width":w,"height":h},is_mobile=mob,has_touch=mob,ignore_https_errors=True)
            async def route(r):
                u=r.request.url; rel=u.split("three@0.160.0/")[1]
                await r.fulfill(path=NM+rel, content_type="application/javascript")
            await ctx.route("**/cdn.jsdelivr.net/**",route)
            pg=await ctx.new_page(); errs=[]
            pg.on("pageerror",lambda e:errs.append(str(e))); pg.on("console",lambda m: m.type=="error" and errs.append(m.text))
            await pg.goto(f"http://localhost:8766/index.html?p={pv}",wait_until="load",timeout=60000)
            await pg.wait_for_selector("#loader.done",state="attached",timeout=60000)
            await pg.wait_for_timeout(3500)
            await pg.screenshot(path=f"{out}_{name}_p{pv}.png")
            sw=await pg.evaluate("document.documentElement.scrollWidth")
            n3=await pg.evaluate("document.querySelector('.sticky').classList.contains('no3d')"); fam=await pg.evaluate("document.fonts.check('800 40px Archivo')"); print(name,pv,"sw",sw,"no3d",n3,"archivo",fam,"err",errs[:3]); await ctx.close()
        await b.close()
    finally: srv.terminate()
asyncio.run(main(sys.argv[1], sys.argv[2].split(",")))
