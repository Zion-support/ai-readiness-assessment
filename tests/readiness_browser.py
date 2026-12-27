"""Drive generated Pages files at their deployed subpath with fictional inputs."""
import contextlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import re
from pathlib import Path
import tempfile
import threading
import unittest

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
APP = "/ai-readiness-assessment/"
PUBLIC = "https://ziontechgroup.com"
LOCALES = json.loads((ROOT / "scripts" / "locales.json").read_text())
CASES = [
    ("111111", 0, 0), ("331111", 33, 0), ("332111", 42, 1),
    ("333311", 67, 1), ("333321", 75, 2), ("333333", 100, 2),
]


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


@contextlib.contextmanager
def serve():
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / APP.strip("/")).symlink_to(ROOT, target_is_directory=True)
        def handler(*args):
            return Handler(*args, directory=tmp)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                yield f"http://127.0.0.1:{server.server_port}{APP}"
            finally:
                server.shutdown()
                thread.join()


def path(locale):
    return f"index-{locale['suffix']}.html" if locale["suffix"] else ""


class ReadinessTests(unittest.TestCase):
    def test_configurator_language_disclosure(self):
        labels = {"en": ["Get a tailored roadmap from Zion →", "Build your proposal →"],"pt-BR": ["Solicitar um plano de adoção personalizado à Zion (em inglês) →", "Montar sua proposta (em inglês) →"],"es": ["Solicitar una hoja de ruta personalizada a Zion (en inglés) →", "Preparar su propuesta (en inglés) →"],"fr": ["Demander une feuille de route personnalisée à Zion (en anglais) →", "Préparer votre proposition (en anglais) →"],"de": ["Einen individuellen Fahrplan bei Zion anfragen (auf Englisch) →", "Ihr Angebot vorbereiten (auf Englisch) →"]}
        for lang, loc in LOCALES.items():
            with self.subTest(lang=lang):
                html = (ROOT / (path(loc) or "index.html")).read_text()
                links = re.findall(r'<a href="https://ziontechgroup\.com/configurator/"([^>]*)>([^<]+)</a>', html)
                attrs = '' if lang == 'en' else ' hreflang="en"'
                self.assertEqual(links, [(attrs, label) for label in labels[lang]])
                self.assertEqual([loc["roadmap"], loc["proposal"]], labels[lang])

    def test_locales_score_locally_and_keep_keyboard_paths(self):
        with serve() as base, sync_playwright() as pw:
            browser = pw.chromium.launch()
            for width in (390, 1366):
                for lang, loc in LOCALES.items():
                    with self.subTest(width=width, lang=lang):
                        context = browser.new_context(viewport={"width": width, "height": 740})
                        page = context.new_page()
                        requests, errors = [], []
                        page.on("request", lambda r: requests.append((r.method, r.url)))
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
                        response = page.goto(base + path(loc), wait_until="networkidle")
                        self.assertEqual(response.status, 200)
                        self.assertEqual(page.locator("html").get_attribute("lang"), lang)
                        self.assertEqual(page.locator("form").count(), 0)
                        self.assertEqual(page.locator("nav [aria-current=page]").get_attribute("lang"), lang)
                        self.assertEqual(page.locator("link[rel=canonical]").get_attribute("href"), PUBLIC + APP + path(loc))
                        self.assertEqual(page.locator("main").evaluate("e => e.scrollWidth <= document.documentElement.clientWidth"), True)
                        ret = page.get_by_role("link", name=loc["ret"])
                        destination = PUBLIC + "/zion-app-network/directory-" + loc["dir"] + ".html"
                        self.assertEqual(ret.get_attribute("href"), destination)
                        self.assertEqual(ret.get_attribute("hreflang"), lang)
                        self.assertEqual(page.locator("#r").is_visible(), False)
                        status = page.get_by_role("status")
                        self.assertEqual(status.count(), 1)
                        self.assertFalse(status.evaluate("e => !!e.closest('[hidden]')"))
                        self.assertEqual(status.text_content(), "")
                        before_scoring = list(requests)
                        for values, total, tier in CASES:
                            for index, value in enumerate(map(int, values)):
                                select = page.get_by_role("combobox", name=f"{index+1}. {loc['q'][index][0]}", exact=True)
                                self.assertEqual(select.locator("option").all_text_contents(), loc["q"][index][1:])
                                if index == 0:
                                    select.focus()
                                self.assertTrue(select.evaluate("e => e === document.activeElement"))
                                select.press("Home")
                                for _ in range(value - 1):
                                    select.press("ArrowDown")
                                self.assertEqual(select.input_value(), str(value))
                                select.press("Tab")
                            button = page.get_by_role("button", name=loc["button"], exact=True)
                            self.assertTrue(button.evaluate("e => e === document.activeElement"))
                            button.press("Enter")
                            self.assertTrue(page.locator("#r").is_visible())
                            self.assertEqual(page.locator("#percent").inner_text(), f"{total}%")
                            self.assertEqual(page.locator("#stage").inner_text(), loc["stages"][tier])
                            self.assertEqual(page.locator("#recommendation").inner_text(), loc["tips"][tier])
                            self.assertTrue(button.evaluate("e => e === document.activeElement"))
                            self.assertEqual(status.text_content(), f"{loc['score']}: {total}% — {loc['stages'][tier]}. {loc['next']}: {loc['tips'][tier]}")
                        self.assertEqual(requests, before_scoring)
                        self.assertTrue(all(m == "GET" and u.startswith(base) for m, u in requests), requests)
                        self.assertEqual(context.storage_state()["origins"], [])
                        self.assertEqual(context.cookies(), [])
                        page.keyboard.press("Tab")
                        self.assertTrue(page.get_by_role("link", name=loc["roadmap"]).evaluate("e => e === document.activeElement"))
                        configurator = PUBLIC + "/configurator/"
                        for link in (page.locator("#r a"), page.locator(".net a[href='" + configurator + "']")):
                            self.assertEqual(link.get_attribute("href"), configurator)
                            self.assertEqual(link.get_attribute("hreflang"), None if lang == "en" else "en")
                        page.keyboard.press("Tab")
                        self.assertTrue(ret.evaluate("e => e === document.activeElement"))
                        page.route(destination, lambda route: route.fulfill(status=200, content_type="text/plain", body="Directory destination fixture"))
                        ret.press("Enter")
                        page.wait_for_url(destination)
                        page.go_back(wait_until="networkidle")
                        estimator = PUBLIC + "/cloud-cost-estimator/" + path(loc)
                        target_url = estimator + ("#estimator-title" if loc["suffix"] else "")
                        previous = page.get_by_role("link", name=loc["related"][1], exact=True)
                        tool = page.get_by_role("link", name=loc["related"][2], exact=True)
                        self.assertEqual(tool.get_attribute("href"), target_url)
                        self.assertEqual(tool.get_attribute("hreflang"), lang if loc["suffix"] else None)
                        page.route(estimator, lambda route: route.fulfill(
                            status=200, content_type="text/html",
                            body=f'<!doctype html><html lang="{lang}"><h1 id="estimator-title" tabindex="-1">Estimator fixture</h1></html>',
                        ))
                        previous.press("Tab")
                        self.assertTrue(tool.evaluate("e => e === document.activeElement"))
                        page.keyboard.press("Enter")
                        page.wait_for_url(target_url)
                        page.get_by_role("heading", name="Estimator fixture").wait_for()
                        self.assertEqual(page.locator("html").get_attribute("lang"), lang)
                        if loc["suffix"]:
                            page.wait_for_function("document.activeElement?.id === 'estimator-title'")
                        page.go_back(wait_until="networkidle")
                        print(f"{lang} {width}px: fictional scoring unchanged; estimator link Tab/Enter OK")
                        page.route(configurator, lambda route: route.fulfill(
                            status=200, content_type="text/html",
                            body='<!doctype html><html lang="en"><title>Configurator fixture</title><h1>Configurator</h1></html>',
                        ))
                        page.get_by_role("button", name=loc["button"], exact=True).press("Enter")
                        page.keyboard.press("Tab")
                        roadmap = page.get_by_role("link", name=loc["roadmap"], exact=True)
                        self.assertTrue(roadmap.evaluate("e => e === document.activeElement"))
                        page.keyboard.press("Enter")
                        page.wait_for_url(configurator)
                        self.assertEqual(page.locator("html").get_attribute("lang"), "en")
                        page.go_back(wait_until="networkidle")
                        proposal = page.get_by_role("link", name=loc["proposal"], exact=True)
                        proposal.press("Enter")
                        page.wait_for_url(configurator)
                        self.assertEqual(page.locator("html").get_attribute("lang"), "en")
                        page.go_back(wait_until="networkidle")
                        self.assertTrue(all(m == "GET" and (u.startswith(base) or u in (destination, estimator, configurator)) for m, u in requests), requests)
                        print(f"{lang} {width}px: both Configurator CTAs activate the disclosed English destination")
                        for lang2, loc2 in LOCALES.items():
                            link = page.locator(f'nav a[hreflang="{lang2}"]')
                            self.assertEqual(link.evaluate("e => e.href"), base + path(loc2))
                        lang2 = list(LOCALES)[(list(LOCALES).index(lang) + 1) % len(LOCALES)]
                        loc2 = LOCALES[lang2]
                        page.locator(f'nav a[hreflang="{lang2}"]').press("Enter")
                        page.wait_for_url(base + path(loc2))
                        self.assertEqual(page.locator("html").get_attribute("lang"), lang2)
                        self.assertEqual(page.locator('#q0').input_value(), '1')
                        self.assertFalse(page.locator('#r').is_visible())
                        self.assertEqual(errors, [])
                        context.close()
            browser.close()


if __name__ == "__main__":
    unittest.main()
