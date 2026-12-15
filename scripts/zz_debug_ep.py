"""Temporary probe: what does EP Multimedia search return today?"""
import asyncio, json
import sys, os
sys.path.insert(0, os.getcwd())
from playwright.async_api import async_playwright
from playwright_stealth import Stealth
import photo_library_monitor as plm

B = "https://multimedia.europarl.europa.eu/en/search?tab=photos&orderBy=newest&page=1"
VARIANTS = {
    "monitor (person+photoType=25)": B + "&person=14399&photoType=25&q=",
    "person only":                  B + "&person=14399&q=",
    "q=sejourne":                   B + "&q=sejourne",
    "q=Séjourné":                   B + "&q=S%C3%A9journ%C3%A9",
    "newest unfiltered":            B + "&q=",
}

async def grab(page, url):
    hold = {}
    async def on(r):
        if "_next/data" in r.url and "search.json" in r.url:
            try: hold["d"] = await r.json()
            except Exception: pass
    page.on("response", on)
    await page.goto(url, timeout=30000, wait_until="domcontentloaded")
    await asyncio.sleep(7)
    page.remove_listener("response", on)
    d = hold.get("d")
    if not d:
        try:
            d = await page.evaluate("() => { const e=document.getElementById('__NEXT_DATA__'); return e ? JSON.parse(e.textContent).props : null }")
        except Exception:
            d = None
    return d

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=False)   # same setup as run_checks()
        ctx = await b.new_context(user_agent=plm.UA, locale="fr-FR",
            extra_http_headers={"Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8"},
            viewport={"width": 1280, "height": 900})
        page = await ctx.new_page()
        await Stealth().apply_stealth_async(page)
        import logging; logging.basicConfig(level=logging.INFO)
        res = await plm.scrape_ep_multimedia(page, 14399)
        for it in res[:5]:
            print("   ", it["date"], it["id"], it["title"][:90], it["url"])
        for it in res[:2]:
            r = await page.goto(it["url"], timeout=30000, wait_until="domcontentloaded")
            await asyncio.sleep(3)
            print("OPEN", r.status if r else None, page.url, "|", await page.title())
        await b.close()

asyncio.run(main())
