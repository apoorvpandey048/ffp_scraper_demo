from playwright.sync_api import sync_playwright

BASE = "https://ffp.nl/vind-een-planner/?gespecialiseerd_vermogensopbouw=vermogensopbouw"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(BASE)
    page.wait_for_load_state("networkidle")
    # Try accept cookies
    for txt in ("Alles toestaan","Accepteren","Toestaan","Akkoord","OK"):
        try:
            btn = page.locator(f"button:has-text(\"{txt}\")")
            if btn.count()>0:
                btn.first.click()
        except Exception:
            pass

    # find elements that contain CFP or 'CFP®'
    loc = page.locator("text=CFP")
    print('CFP matches:', loc.count())
    seen = set()
    for i in range(min(200, loc.count())):
        el = loc.nth(i)
        # find closest ancestor anchor
        try:
            a = el.evaluate('(el)=>{let p=el; while(p && p.tagName!="A") p=p.parentElement; return p? p.href : null}')
        except Exception:
            a = None
        text = el.inner_text()
        print(i+1, text.strip()[:120], '->', a)
        seen.add(a)

    # print some of the page's result container HTML snippet
    try:
        container = page.locator('main')
        print('\nMAIN outerHTML (truncated):\n')
        s = container.first.inner_html()
        # print a larger sample to inspect listing structure
        print(s[:20000])
    except Exception as e:
        print('Failed to fetch main outerHTML', e)

    browser.close()
