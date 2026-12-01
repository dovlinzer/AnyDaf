// Saves the author's verdicts to the page's db (collection "reviews", one document per diagram).
(async () => {
  const forms = [...document.querySelectorAll('form.rv')];
  const say = (f, t) => { f.querySelector('.st').textContent = t; };
  forms.forEach((f) => f.addEventListener('submit', (e) => e.preventDefault()));
  const db = await claude.use('db');
  if (!db) { forms.forEach((f) => { say(f, 'Saving is not available in this view.'); f.querySelector('button').disabled = true; }); return; }
  const col = db.collection('reviews');
  try {
    const snap = await col.get();
    const byId = Object.fromEntries(snap.docs.map((d) => [d.id, d.data()]));
    forms.forEach((f) => {
      const r = byId[f.dataset.id]; if (!r) return;
      const opt = [...f.querySelectorAll('input[name=v]')].find((x) => x.value === r.verdict); if (opt) opt.checked = true;
      f.note.value = r.note || ''; say(f, 'Saved');
    });
  } catch (e) { /* empty store or offline: forms start blank */ }
  forms.forEach((f) => f.addEventListener('submit', async () => {
    const v = f.querySelector('input[name=v]:checked');
    say(f, 'Saving…');
    try {
      await col.doc(f.dataset.id).set({ verdict: v ? v.value : '', note: f.note.value, at: new Date().toISOString() });
      say(f, 'Saved');
    } catch (e) { say(f, 'Not saved: ' + (e.code || e.message || 'error') + '. Try again.'); }
  }));
})();
