import asyncio,subprocess,sys
from playwright.async_api import async_playwright
NM="/home/claude/mwm/viewer/node_modules/three/"
async def main(out):
    srv=subprocess.Popen(["python3","-m","http.server","8768"],cwd="/home/claude/mwm/site",stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    try:
      async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for name,(w,h,mob) in {"rhys":(1288,652,False),"mob":(375,812,True)}.items():
          ctx=await b.new_context(viewport={"width":w,"height":h},is_mobile=mob,has_touch=mob)
          async def route(r): await r.fulfill(path=NM+r.request.url.split("three@0.160.0/")[1],content_type="application/javascript")
          await ctx.route("**/cdn.jsdelivr.net/**",route)
          pg=await ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
          await pg.goto("http://localhost:8768/index.html",wait_until="load")
          await pg.wait_for_selector("#loader.done",state="attached",timeout=60000)
          shots=sys.argv[2].split("|")
          for i,expr in enumerate(shots):
            y=await pg.evaluate(expr)
            await pg.evaluate(f"scrollTo(0,{y})"); await pg.wait_for_timeout(900)
            await pg.screenshot(path=f"{out}_{name}_{i}.png")
          sw=await pg.evaluate("document.documentElement.scrollWidth")
          print(name,"sw",sw,"err",errs[:3]); await ctx.close()
        await b.close()
    finally: srv.terminate()
asyncio.run(main(sys.argv[1]))
