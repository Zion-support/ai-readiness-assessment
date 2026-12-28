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
    ("333311", 67, 1), ("333321", 75, 2), ("333133", 83, 2), ("333333", 100, 2),
]


BOUNDARY = {
    "en": [
        "Illustrative self-assessment across six AI readiness questions with one suggested next step.",
        "Six self-reported answers, one illustrative score and a suggested next step. Free tool by",
        "Review and deliberately choose all six answers; the initial selections are defaults, not verified facts. Each question has equal weight. For example, five highest answers and the lowest governance answer still give 83%; missing governance must be addressed before a pilot. A high score is not an audit, certification, compliance finding or implementation approval. Answers are scored locally in your browser and are not sent to Zion."
    ],
    "pt-BR": [
        "Autoavaliação ilustrativa em seis questões de prontidão para IA, com uma sugestão de próximo passo.",
        "Seis respostas autodeclaradas, uma pontuação ilustrativa e uma sugestão de próximo passo. Ferramenta gratuita da",
        "Revise e escolha deliberadamente as seis respostas; as seleções iniciais são padrões, não fatos verificados. Cada questão tem o mesmo peso. Por exemplo, cinco respostas de maior pontuação e a resposta de menor pontuação em governança ainda resultam em 83%; a falta de governança deve ser tratada antes de um piloto. Uma pontuação alta não é auditoria, certificação, constatação de conformidade nem aprovação para implementação. As respostas são pontuadas localmente no navegador e não são enviadas à Zion."
    ],
    "es": [
        "Autoevaluación orientativa mediante seis preguntas de preparación para la IA, con una sugerencia de siguiente paso.",
        "Seis respuestas autodeclaradas, una puntuación orientativa y una sugerencia de siguiente paso. Herramienta gratuita de",
        "Revise y elija deliberadamente las seis respuestas; las selecciones iniciales son valores predeterminados, no hechos verificados. Cada pregunta tiene el mismo peso. Por ejemplo, cinco respuestas de máxima puntuación y la de mínima puntuación en gobernanza todavía dan un 83%; la falta de gobernanza debe abordarse antes de un piloto. Una puntuación alta no es una auditoría, certificación, constatación de cumplimiento ni aprobación de implementación. Las respuestas se puntúan localmente en el navegador y no se envían a Zion."
    ],
    "fr": [
        "Autoévaluation indicative en six questions sur la maturité en IA, avec une suggestion de prochaine étape.",
        "Six réponses autodéclarées, un score indicatif et une proposition de prochaine étape. Un outil gratuit de",
        "Relisez et choisissez délibérément les six réponses : les sélections initiales sont des valeurs par défaut, pas des faits vérifiés. Chaque question a le même poids. Par exemple, cinq réponses au niveau maximal et celle au niveau minimal pour la gouvernance donnent encore 83 % ; l’absence de gouvernance doit être traitée avant un pilote. Un score élevé ne constitue ni un audit, ni une certification, ni un constat de conformité, ni une autorisation de mise en œuvre. Les réponses sont notées localement dans votre navigateur et ne sont pas envoyées à Zion."
    ],
    "de": [
        "Beispielhafte Selbstbewertung anhand von sechs Fragen zur KI-Reife mit einem vorgeschlagenen nächsten Schritt.",
        "Sechs selbst angegebene Antworten, ein beispielhafter Wert und ein vorgeschlagener nächster Schritt. Ein kostenloses Werkzeug von",
        "Prüfen und wählen Sie alle sechs Antworten bewusst aus; die anfänglichen Auswahlen sind Standardwerte, keine geprüften Tatsachen. Jede Frage hat dasselbe Gewicht. Beispielsweise ergeben fünf Höchstbewertungen und die niedrigste Governance-Bewertung immer noch 83 %; fehlende Governance muss vor einem Pilotprojekt geklärt werden. Ein hoher Wert ist weder ein Audit noch eine Zertifizierung, eine Feststellung der Konformität oder eine Umsetzungsfreigabe. Die Antworten werden lokal im Browser ausgewertet und nicht an Zion übermittelt."
    ]
}


EXERCISE = {
    "en": [
        "Start with training and a local exercise using fictional or public snippets. Do not enter real emails, meeting recordings, or client or employee data. Before a real pilot, confirm permitted data, access and a named human reviewer.",
        "Try a local fictional excerpt exercise",
        "This separate lookup matches text literally, does not generate answers or validate citations, and receives none of your assessment answers."
    ],
    "pt-BR": [
        "Comece com capacitação e um exercício local usando trechos fictícios ou públicos. Não insira e-mails reais, gravações de reuniões nem dados de clientes ou funcionários. Antes de um piloto real, confirme os dados permitidos, o acesso e a pessoa responsável pela revisão.",
        "Experimente um exercício local com trechos fictícios",
        "Esta busca separada faz correspondência literal, não gera respostas nem valida citações, e não recebe suas respostas da avaliação."
    ],
    "es": [
        "Empiece con formación y un ejercicio local con fragmentos ficticios o públicos. No introduzca correos reales, grabaciones de reuniones ni datos de clientes o empleados. Antes de un piloto real, confirme los datos permitidos, el acceso y la persona responsable de la revisión.",
        "Pruebe un ejercicio local con fragmentos ficticios",
        "Esta búsqueda independiente hace coincidencias literales, no genera respuestas ni valida citas, y no recibe sus respuestas de la evaluación."
    ],
    "fr": [
        "Commencez par une formation et un exercice local avec des extraits fictifs ou publics. Ne saisissez pas de vrais e-mails, d’enregistrements de réunion ni de données de clients ou de salariés. Avant tout pilote réel, confirmez les données autorisées, l’accès et la personne chargée de la revue.",
        "Essayez un exercice local avec des extraits fictifs",
        "Cette recherche distincte fait des correspondances littérales, ne génère pas de réponses, ne valide pas de citations et ne reçoit aucune de vos réponses à l’évaluation."
    ],
    "de": [
        "Beginnen Sie mit Schulungen und einer lokalen Übung mit fiktiven oder öffentlichen Auszügen. Geben Sie keine echten E-Mails, Besprechungsaufzeichnungen oder Kunden- oder Beschäftigtendaten ein. Bestätigen Sie vor einem realen Pilotprojekt zulässige Daten, Zugriffsrechte und eine benannte prüfende Person.",
        "Lokale Übung mit fiktiven Textauszügen ausprobieren",
        "Diese separate Suche findet wörtliche Treffer, erzeugt keine Antworten, prüft keine Quellenangaben und erhält keine Antworten aus Ihrer Selbsteinschätzung."
    ]
}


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
    def test_self_assessment_boundary_static_contract(self):
        for lang, loc in LOCALES.items():
            with self.subTest(lang=lang):
                desc, intro, note = BOUNDARY[lang]
                html = (ROOT / (path(loc) or "index.html")).read_text()
                self.assertEqual((loc["desc"], loc["intro"], loc["boundary"]), (desc, intro, note))
                self.assertEqual(html.count(f'<p id="assessment-boundary">{note}</p>'), 1)
                self.assertIn(f'<meta name="description" content="{desc}">', html)
                self.assertIn(f'{intro} <a href="https://ziontechgroup.com">', html)
                self.assertIn('id="score-button" aria-controls="r" aria-describedby="assessment-boundary"', html)

    def test_direct_discovery_and_plans_language_contract(self):
        labels = {"en":["Explore free online Discovery →","View plans and pricing →"],"pt-BR":["Explorar o Discovery online gratuito →","Ver planos e preços →"],"es":["Explorar el Discovery gratuito en línea →","Ver planes y precios (en inglés) →"],"fr":["Découvrir le Discovery gratuit en ligne →","Voir les offres et tarifs (en anglais) →"],"de":["Kostenloses Online-Discovery erkunden →","Tarife und Preise ansehen (auf Englisch) →"]}
        discoveries = {"en":"/en/discovery/","pt-BR":"/pt/discovery/","es":"/es/discovery/","fr":"/fr/discovery/","de":"/de/discovery/"}
        for lang, loc in LOCALES.items():
            with self.subTest(lang=lang):
                html = (ROOT / (path(loc) or "index.html")).read_text()
                self.assertNotIn(PUBLIC + "/configurator/", html)
                hrefs = [PUBLIC + discoveries[lang] + "#dq",
                         PUBLIC + ("/plans/" if lang == "pt-BR" else "/en/plans/")]
                langs = [lang, "pt-BR" if lang == "pt-BR" else "en"]
                for href, language, label in zip(hrefs, langs, labels[lang]):
                    self.assertEqual(html.count(f'<a href="{href}" hreflang="{language}">{label}</a>'), 1)
                self.assertEqual([loc["roadmap"], loc["proposal"]], labels[lang])

    def test_readme_describes_native_free_discovery_and_scope(self):
        readme = (ROOT / "README.md").read_text()
        self.assertNotIn("Discovery call:", readme)
        self.assertNotIn("go to Zion\'s configurator", readme)
        self.assertIn("illustrative self-assessment", readme)
        for loc in LOCALES.values():
            self.assertIn(PUBLIC + "/" + loc["dir"] + "/discovery/#dq", readme)

    def test_related_roi_link_keeps_native_locale(self):
        root = PUBLIC + "/roi-calculator/"
        expected = {"en":"", "pt-BR":"pt/", "es":"es/", "fr":"fr/", "de":"de/"}
        for lang, loc in LOCALES.items():
            with self.subTest(lang=lang):
                html = (ROOT / (path(loc) or "index.html")).read_text()
                attrs = "" if lang == "en" else f' hreflang="{lang}"'
                links = re.findall(r'<a href="(https://ziontechgroup\.com/roi-calculator/[^"]*)"([^>]*)>([^<]+)</a>', html)
                self.assertEqual(links, [(root + expected[lang], attrs, loc["related"][3])])

    def test_governance_guide_native_static_contract(self):
        labels = {"en":"For the governance question, review evidence needed before an AI pilot (not approval or certification).","pt-BR":"Para a questão de governança, revise as evidências necessárias antes de um piloto de IA (sem aprovação ou certificação).","es":"Para la pregunta sobre gobernanza, revisa las evidencias necesarias antes de un piloto de IA (no equivale a aprobación ni certificación).","fr":"Pour la question de gouvernance, examinez les éléments de preuve nécessaires avant un pilote IA (sans approbation ni certification).","de":"Zur Governance-Frage: Prüfen Sie die erforderlichen Nachweise vor einem KI-Pilotprojekt (keine Freigabe oder Zertifizierung)."}
        routes = {"en":"", "pt-BR":"pt/", "es":"es/", "fr":"fr/", "de":"de/"}
        for lang, loc in LOCALES.items():
            with self.subTest(lang=lang):
                html = (ROOT / (path(loc) or "index.html")).read_text()
                target = PUBLIC + "/ai-compliance-auditor/" + routes[lang] + "#review"
                link = f'<a id="governance-evidence-link" href="{target}" hreflang="{lang}">{labels[lang]}</a>'
                self.assertEqual(html.count(link), 1)
                self.assertEqual(html.count('id="governance-evidence-link"'), 1)
                self.assertIn(f'</template>\n<p>{link}</p>\n<p><a id="fictional-exercise-link"', html)
                self.assertLess(html.index('id="fictional-exercise-link"'), html.index('<div class="net">'))

    def test_fictional_exercise_and_explorer_contract(self):
        readme = (ROOT / "README.md").read_text()
        for lang, loc in LOCALES.items():
            with self.subTest(lang=lang):
                html = (ROOT / (path(loc) or "index.html")).read_text()
                target = PUBLIC + "/knowledge-base-copilot/" + path(loc) + "#snippet-check"
                tip, label, note = EXERCISE[lang]
                self.assertEqual(loc["tips"][0], tip)
                self.assertEqual((loc["exerciseLabel"], loc["exerciseNote"]), (label, note))
                self.assertIn(f'<span data-tier="0" data-stage="{loc["stages"][0]}">{tip}</span>', html)
                self.assertEqual(html.count(f'<a id="fictional-exercise-link" href="{target}" lang="{lang}" hreflang="{lang}" aria-describedby="fictional-exercise-note">{label}</a>'), 1)
                self.assertEqual(html.count(f'<p id="fictional-exercise-note">{note}</p>'), 1)
                self.assertIn(target, readme)
                self.assertEqual(len(re.findall(r"<a\b", html)), 20)

    def test_governance_guide_keyboard_without_scoring(self):
        routes = {"en":"", "pt-BR":"pt/", "es":"es/", "fr":"fr/", "de":"de/"}
        with serve() as base, sync_playwright() as pw:
            browser = pw.chromium.launch()
            for width in (390, 1366):
                for lang, loc in LOCALES.items():
                    with self.subTest(width=width, lang=lang):
                        context = browser.new_context(viewport={"width": width, "height": 740})
                        page = context.new_page()
                        requests = []
                        page.on("request", lambda request: requests.append((request.method, request.url)))
                        destination = PUBLIC + "/ai-compliance-auditor/" + routes[lang]
                        exercise = PUBLIC + "/knowledge-base-copilot/" + path(loc)
                        def handle(route):
                            if route.request.method != "GET":
                                return route.abort()
                            if route.request.url.startswith(base):
                                return route.continue_()
                            if route.request.url == destination:
                                # Match the independently observed focusable form and unchecked checklist defaults.
                                checkboxes = '<input type="checkbox">' * 4
                                return route.fulfill(status=200, content_type="text/html",
                                    body=f'<!doctype html><html lang="{lang}"><head><link rel="canonical" href="{destination}"></head><main><h1>AI pilot evidence fixture</h1><form id="review" method="dialog" tabindex="-1">{checkboxes}</form></main></html>')
                            if route.request.url == exercise:
                                return route.fulfill(status=200, content_type="text/html",
                                    body=f'<!doctype html><html lang="{lang}"><head><link rel="canonical" href="{exercise}"></head><main><h2 id="snippet-check" tabindex="-1">Fictional excerpts fixture</h2><textarea id="kb"></textarea><input id="q"><div id="out" role="status"></div></main></html>')
                            return route.abort()
                        page.route("**/*", handle)
                        self.assertEqual(page.goto(base + path(loc), wait_until="networkidle").status, 200)
                        self.assertEqual(page.locator("#assessment-boundary").inner_text(), BOUNDARY[lang][2])
                        self.assertEqual(page.locator("#score-button").get_attribute("aria-describedby"), "assessment-boundary")
                        values = lambda: page.locator("#qs select").evaluate_all("els => els.map(e => e.value)")
                        self.assertEqual(values(), ["1"] * 6)
                        self.assertFalse(page.locator("#r").is_visible())
                        page.locator("#score-button").press("Tab")
                        link = page.locator("#governance-evidence-link:focus")
                        self.assertEqual(link.count(), 1)
                        self.assertEqual(link.get_attribute("href"), destination + "#review")
                        self.assertEqual(link.get_attribute("hreflang"), lang)
                        self.assertEqual(values(), ["1"] * 6)
                        self.assertFalse(page.locator("#r").is_visible())
                        page.keyboard.press("Enter")
                        page.wait_for_url(destination + "#review")
                        page.wait_for_function("document.activeElement?.id === 'review'")
                        self.assertEqual(page.locator("html").get_attribute("lang"), lang)
                        self.assertEqual(page.locator('link[rel=canonical]').get_attribute("href"), destination)
                        self.assertEqual(page.locator("#review input[type=checkbox]").count(), 4)
                        self.assertEqual(page.locator("#review input:checked").count(), 0)
                        page.go_back(wait_until="networkidle")
                        self.assertEqual(values(), ["1"] * 6)
                        self.assertFalse(page.locator("#r").is_visible())
                        page.locator("#governance-evidence-link").press("Tab")
                        exercise_link = page.locator("#fictional-exercise-link:focus")
                        self.assertEqual(exercise_link.count(), 1)
                        self.assertEqual(exercise_link.get_attribute("href"), exercise + "#snippet-check")
                        self.assertEqual(exercise_link.get_attribute("hreflang"), lang)
                        self.assertEqual(exercise_link.get_attribute("aria-describedby"), "fictional-exercise-note")
                        self.assertEqual(exercise_link.evaluate("a => getComputedStyle(a).outlineStyle"), "solid")
                        page.keyboard.press("Enter")
                        page.wait_for_url(exercise + "#snippet-check")
                        page.wait_for_function("document.activeElement?.id === 'snippet-check'")
                        self.assertEqual(page.locator("html").get_attribute("lang"), lang)
                        self.assertEqual(page.locator('link[rel=canonical]').get_attribute("href"), exercise)
                        self.assertEqual(page.locator("#kb").input_value(), "")
                        self.assertEqual(page.locator("#q").input_value(), "")
                        self.assertEqual(page.locator("#out").inner_text(), "")
                        self.assertEqual(page.locator("form").count(), 0)
                        page.go_back(wait_until="networkidle")
                        self.assertEqual(values(), ["1"] * 6)
                        self.assertFalse(page.locator("#r").is_visible())
                        self.assertTrue(all(m == "GET" and (u.startswith(base) or u in (destination, exercise)) for m, u in requests), requests)
                        print(f"{lang} {width}px: fictional exercise native GET/Tab/Enter/Back, no transfer or scoring")
                        self.assertEqual(context.storage_state()["origins"], [])
                        self.assertEqual(context.cookies(), [])
                        print(f"{lang} {width}px: native governance evidence keyboard, defaults and approval boundary preserved")
                        context.close()
            browser.close()

    def test_legacy_configurator_refresh_is_not_a_proposal(self):
        # This is a regression fixture of the observed public shell, not a live delivery test.
        shell = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Configurator · Zion Tech Group</title>
  <link rel="canonical" href="https://ziontechgroup.com/plans/">
  <meta http-equiv="refresh" content="0; url=/plans/">
  <style>body{font-family:system-ui;background:#0b1220;color:#e6f0ff;max-width:720px;margin:0 auto;padding:48px 24px}a{color:#a78bfa}</style>
</head>
<body>
  <p>No proposal widget. Live prices: <a href="/plans/">/plans/</a></p>
</body>
</html>
"""
        old, target = PUBLIC + "/configurator/", PUBLIC + "/plans/"
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            requests = []
            def legacy_route(route):
                requests.append((route.request.method, route.request.url))
                if route.request.method != "GET":
                    return route.abort()
                if route.request.url == old:
                    return route.fulfill(status=200, content_type="text/html", body=shell)
                if route.request.url == target:
                    return route.fulfill(status=200, content_type="text/html", body='<!doctype html><html lang="pt-BR"><h1>Planos</h1></html>')
                return route.abort()
            page.route("**/*", legacy_route)
            page.goto(old)
            page.wait_for_url(target)
            self.assertEqual(page.locator("html").get_attribute("lang"), "pt-BR")
            self.assertEqual(requests, [("GET", old), ("GET", target)])
            browser.close()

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
                            self.assertEqual(page.locator("#assessment-boundary").inner_text(), BOUNDARY[lang][2])
                            self.assertEqual(page.locator("#percent").inner_text(), f"{total}%")
                            self.assertEqual(page.locator("#stage").inner_text(), loc["stages"][tier])
                            self.assertEqual(page.locator("#recommendation").inner_text(), loc["tips"][tier])
                            if tier == 0:
                                self.assertEqual(page.locator("#recommendation").inner_text(), EXERCISE[lang][0])
                            self.assertTrue(button.evaluate("e => e === document.activeElement"))
                            self.assertEqual(status.text_content(), f"{loc['score']}: {total}% — {loc['stages'][tier]}. {loc['next']}: {loc['tips'][tier]}")
                        self.assertEqual(requests, before_scoring)
                        self.assertTrue(all(m == "GET" and u.startswith(base) for m, u in requests), requests)
                        self.assertEqual(context.storage_state()["origins"], [])
                        self.assertEqual(context.cookies(), [])
                        page.keyboard.press("Tab")
                        self.assertTrue(page.get_by_role("link", name=loc["roadmap"]).evaluate("e => e === document.activeElement"))
                        discovery = PUBLIC + "/" + loc["dir"] + "/discovery/"
                        plans = PUBLIC + ("/plans/" if lang == "pt-BR" else "/en/plans/")
                        plans_lang = "pt-BR" if lang == "pt-BR" else "en"
                        self.assertEqual(page.locator("#r a").get_attribute("href"), discovery + "#dq")
                        self.assertEqual(page.locator("#r a").get_attribute("hreflang"), lang)
                        plans_link = page.locator(".net a[href='" + plans + "']")
                        self.assertEqual(plans_link.get_attribute("hreflang"), plans_lang)
                        self.assertEqual(page.locator("a[href='" + PUBLIC + "/configurator/']").count(), 0)
                        page.keyboard.press("Tab")
                        self.assertEqual(page.locator("#governance-evidence-link:focus").count(), 1)
                        page.keyboard.press("Tab")
                        self.assertEqual(page.locator("#fictional-exercise-link:focus").count(), 1)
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
                        roi = PUBLIC + "/roi-calculator/" + (loc["dir"] + "/" if loc["suffix"] else "")
                        roi_link = page.get_by_role("link", name=loc["related"][3], exact=True)
                        self.assertEqual(roi_link.get_attribute("href"), roi)
                        self.assertEqual(roi_link.get_attribute("hreflang"), lang if loc["suffix"] else None)
                        page.route(roi, lambda route: route.fulfill(
                            status=200, content_type="text/html",
                            body=f'<!doctype html><html lang="{lang}"><head><link rel="canonical" href="{roi}"></head><main><h1>ROI fixture</h1></main></html>',
                        ))
                        tool.press("Tab")
                        self.assertTrue(roi_link.evaluate("e => e === document.activeElement"))
                        page.keyboard.press("Enter")
                        page.wait_for_url(roi)
                        self.assertEqual(page.locator("html").get_attribute("lang"), lang)
                        self.assertEqual(page.locator("link[rel=canonical]").get_attribute("href"), roi)
                        page.go_back(wait_until="networkidle")
                        print(f"{lang} {width}px: native ROI link via Tab/Enter")
                        # Stub only the independently verified direct destinations; no form or input.
                        page.route(discovery, lambda route: route.fulfill(
                            status=200, content_type="text/html",
                            body=f'<!doctype html><html lang="{lang}"><head><link rel="canonical" href="{discovery}"></head><main><h1>Discovery fixture</h1><section id="dq"><h2>Discovery priorities</h2></section></main></html>',
                        ))
                        page.route(plans, lambda route: route.fulfill(
                            status=200, content_type="text/html",
                            body=f'<!doctype html><html lang="{plans_lang}"><head><link rel="canonical" href="{plans}"></head><main><h1>Plans fixture</h1></main></html>',
                        ))
                        page.get_by_role("button", name=loc["button"], exact=True).press("Enter")
                        page.keyboard.press("Tab")
                        roadmap = page.get_by_role("link", name=loc["roadmap"], exact=True)
                        self.assertTrue(roadmap.evaluate("e => e === document.activeElement"))
                        page.keyboard.press("Enter")
                        page.wait_for_url(discovery + "#dq")
                        self.assertEqual(page.locator("html").get_attribute("lang"), lang)
                        self.assertEqual(page.locator("link[rel=canonical]").get_attribute("href"), discovery)
                        self.assertEqual(page.locator("#dq").count(), 1)
                        page.go_back(wait_until="networkidle")
                        proposal = page.get_by_role("link", name=loc["proposal"], exact=True)
                        proposal.press("Enter")
                        page.wait_for_url(plans)
                        self.assertEqual(page.locator("html").get_attribute("lang"), plans_lang)
                        self.assertEqual(page.locator("link[rel=canonical]").get_attribute("href"), plans)
                        page.go_back(wait_until="networkidle")
                        self.assertTrue(all(m == "GET" and (u.startswith(base) or u in (destination, estimator, roi, discovery, plans)) for m, u in requests), requests)
                        self.assertFalse(any(u == PUBLIC + "/configurator/" for _, u in requests))
                        print(f"{lang} {width}px: Discovery native #dq, Plans destination language, no legacy redirect")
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
