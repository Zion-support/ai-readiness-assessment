// All answers stay in this page. No form submission, storage, or network calls.
document.getElementById('score-button').addEventListener('click', () => {
  let s = 0;
  for (let i = 0; i < 6; i++) s += +document.getElementById('q' + i).value;
  const pct = Math.round((s - 6) / 12 * 100);
  const tier = pct < 35 ? 0 : pct < 70 ? 1 : 2;
  const copy = document.getElementById('recommendations').content.querySelector('[data-tier="' + tier + '"]');
  document.getElementById('percent').textContent = pct + '%';
  document.getElementById('stage').textContent = copy.dataset.stage;
  document.getElementById('recommendation').textContent = copy.textContent;
  document.getElementById('r').hidden = false;
  const status = document.getElementById('score-status');
  status.textContent = `${status.dataset.label}: ${pct}% — ${copy.dataset.stage}. ${status.dataset.next}: ${copy.textContent}`;
});
