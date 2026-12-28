import { readFileSync, writeFileSync } from 'node:fs';

const locales = JSON.parse(readFileSync(new URL('./locales.json', import.meta.url), 'utf8'));
const base = 'https://ziontechgroup.com/ai-readiness-assessment/';
const appDirectory = 'https://ziontechgroup.com/zion-app-network/';
const site = 'https://ziontechgroup.com';
const cloudEstimator = 'https://ziontechgroup.com/cloud-cost-estimator/';
const roiCalculator = site + '/roi-calculator/';
const relatedUrls = [
  'https://ziontechgroup.com/',
  'https://ziontechgroup.com/contract-clause-reviewer/',
  cloudEstimator,
  roiCalculator,
  'https://ziontechgroup.com/sql-query-explainer/',
  'https://ziontechgroup.com/changelog-writer/',
  'https://compliance.ziontechgroup.com/',
  'https://orchestrator.ziontechgroup.com/',
];
const escape = (s) => s.replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const file = (loc) => loc.suffix ? 'index-' + loc.suffix + '.html' : 'index.html';
const route = (loc) => loc.suffix ? file(loc) : '';
const css = "body{margin:0;background:#080b16;color:#f8fafc;font:16px/1.6 system-ui,sans-serif}a{color:#b9a4f7;text-decoration:none}.wrap{max-width:900px;margin:auto;padding:24px}.brand{font-size:20px;font-weight:850;background:linear-gradient(90deg,#a78bfa,#f0abfc);background-clip:text;color:transparent}h1{font-size:clamp(30px,5vw,46px);letter-spacing:-.03em}label{display:block;margin:16px 0 6px;font-size:15px}select{width:100%;padding:11px;border-radius:9px;border:1px solid #26324d;background:#0e1528;color:#fff;box-sizing:border-box}button{margin-top:22px;padding:12px 20px;border:0;border-radius:10px;background:#7c3aed;color:#fff;font-weight:750;cursor:pointer}.r{margin-top:22px;background:#0c1222;border:1px solid #26324d;border-radius:12px;padding:20px}.score{font-size:44px;font-weight:800;color:#f0abfc}.net{border-top:1px solid #26324d;margin-top:50px;padding-top:26px;color:#aab6d0}.net li{margin:6px 0}[hidden]{display:none!important}.lang-list{display:flex;gap:8px 16px;flex-wrap:wrap;list-style:none;padding:0;margin:0 0 8px}.lang-list [aria-current=page]{font-weight:750;text-decoration:underline}.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap;border:0}a:focus-visible,select:focus-visible,button:focus-visible{outline:3px solid #f0abfc;outline-offset:3px}.directory-return{text-decoration:underline}";

function render(lang, loc) {
  // The legacy configurator is a meta-refresh to Portuguese Plans, not a proposal tool.
  const discovery = site + '/' + loc.dir + '/discovery/#dq';
  const exercise = site + '/knowledge-base-copilot/' + route(loc) + '#snippet-check';
  const governance = site + '/ai-compliance-auditor/' + (lang === 'en' ? '' : loc.dir + '/') + '#review';
  const plans = site + (lang === 'pt-BR' ? '/plans/' : '/en/plans/');
  const plansLang = lang === 'pt-BR' ? 'pt-BR' : 'en';
  const alternate = Object.entries(locales).map(([code, sibling]) =>
    '<link rel="alternate" hreflang="' + code + '" href="' + base + route(sibling) + '">').join('\n');
  const navigation = Object.entries(locales).map(([code, sibling]) =>
    '<li><a href="./' + route(sibling) + '" lang="' + code + '" hreflang="' + code + '"' +
    (code === lang ? ' aria-current="page"' : '') + '>' + escape(sibling.name) + '</a></li>').join('\n');
  const questions = loc.q.map(([label, ...options], i) =>
    '<label for="q' + i + '">' + (i + 1) + '. ' + escape(label) + '</label>\n' +
    '<select id="q' + i + '">' + options.map((option, n) =>
      '<option value="' + (n + 1) + '">' + escape(option) + '</option>').join('') + '</select>').join('\n');
  const links = relatedUrls.map((href, i) => {
    const localizedEstimator = href === cloudEstimator && loc.suffix;
    const localizedRoi = href === roiCalculator && loc.suffix;
    const target = localizedEstimator ? href + route(loc) + '#estimator-title' : localizedRoi ? href + loc.dir + '/' : href;
    const targetLanguage = localizedEstimator || localizedRoi ? ' hreflang="' + lang + '"' : '';
    return '<li><a href="' + target + '"' + targetLanguage + '>' + escape(loc.related[i]) + '</a></li>';
  }).join('\n');
  const stages = loc.stages.map((stage, i) =>
    '<span data-tier="' + i + '" data-stage="' + escape(stage) + '">' +
    escape(loc.tips[i]) + '</span>').join('\n');
  return [
    '<!doctype html>',
    '<html lang="' + lang + '">',
    '<head>',
    '<meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width,initial-scale=1">',
    '<title>' + escape(loc.title) + ' | Zion Tech Group</title>',
    '<meta name="description" content="' + escape(loc.desc) + '">',
    '<link rel="canonical" href="' + base + route(loc) + '">',
    alternate,
    '<link rel="alternate" hreflang="x-default" href="' + base + '">',
    '<style>' + css + '</style>',
    '<script src="./score.js" defer></script>',
    '</head>',
    '<body>',
    '<main class="wrap">',
    '<a class="brand" href="https://ziontechgroup.com">Zion Tech Group</a>',
    '<h1>🧭 ' + escape(loc.title) + '</h1>',
    '<p style="color:#aab6d0">' + escape(loc.intro) + ' <a href="https://ziontechgroup.com">Zion Tech Group</a>.</p>',
    '<nav aria-label="' + escape(loc.language) + '" aria-describedby="locale-reset">',
    '<ul class="lang-list">',
    navigation,
    '</ul>',
    '<p id="locale-reset" style="color:#aab6d0">' + escape(loc.reset) + '</p>',
    '</nav>',
    '<p id="assessment-boundary">' + escape(loc.boundary) + '</p>',
    '<div id="qs">',
    questions,
    '</div>',
    '<button type="button" id="score-button" aria-controls="r" aria-describedby="assessment-boundary">' + escape(loc.button) + '</button>',
    '<p id="score-status" class="sr-only" role="status" aria-atomic="true" data-label="' + escape(loc.score) + '" data-next="' + escape(loc.next) + '"></p>',
    '<div class="r" id="r" hidden>',
    '<p>' + escape(loc.score) + ': <span class="score" id="percent"></span> — <b id="stage"></b></p>',
    '<p style="color:#aab6d0">' + escape(loc.next) + ': <span id="recommendation"></span></p>',
    '<p><a href="' + discovery + '" hreflang="' + lang + '">' + escape(loc.roadmap) + '</a></p>',
    '</div>',
    '<template id="recommendations">',
    stages,
    '</template>',
    '<p><a id="governance-evidence-link" href="' + governance + '" hreflang="' + lang + '">' + escape(loc.governanceGuide) + '</a></p>',
    '<p><a id="fictional-exercise-link" href="' + exercise + '" lang="' + lang + '" hreflang="' + lang + '" aria-describedby="fictional-exercise-note">' + escape(loc.exerciseLabel) + '</a></p>',
    '<p id="fictional-exercise-note">' + escape(loc.exerciseNote) + '</p>',
    '<div class="net">',
    '<h2>' + escape(loc.network) + '</h2>',
    '<p><a class="directory-return" href="' + appDirectory + 'directory-' + loc.dir + '.html" hreflang="' + lang + '">' + escape(loc.ret) + '</a></p>',
    '<ul>',
    links,
    '</ul>',
    '<p>' + escape(loc.guided) + ' <a href="' + plans + '" hreflang="' + plansLang + '">' + escape(loc.proposal) + '</a></p>',
    '</div>',
    '<p style="color:#8793ac;margin-top:30px">© 2026 Zion Tech Group</p>',
    '</main>',
    '</body>',
    '</html>',
    '',
  ].join('\n');
}

for (const [lang, loc] of Object.entries(locales)) {
  const path = new URL('../' + file(loc), import.meta.url);
  const expected = render(lang, loc);
  if (process.argv.includes('--check')) {
    if (readFileSync(path, 'utf8') !== expected) throw new Error('Stale generated HTML: ' + file(loc));
  } else {
    writeFileSync(path, expected);
  }
}
