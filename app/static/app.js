// The write form: the statement box, the reading, and the buttons. The card is in card.js and
// speech input in dictation.js; both load before this file.
(() => {
  const find = id => document.getElementById(id);
  const form = find('compose'), text = find('text'), dictate = find('dictate');
  if (!form) return;
  const unavailable = 'The language model is not answering right now. You can fill in the form by hand, or try again in a minute.';
  const tooLong = 'That is longer than this demo can read at once. Please shorten it to a few paragraphs.';
  // v0.3 Home with asking (data-home-ask): home.js sends the box, as a statement through read() or as a question.
  const home = form.dataset?.homeAsk !== undefined;
  // Guests on Home (GUEST_HOME_ENABLED): the form calls a guest's own addresses (/api/guest/...), which post nothing.
  const api = form.dataset?.api;
  const readLabel = home ? 'Read my statement or question' : 'Read my statement';
  let readController, slowTimer, abandonTimer;
  async function request(url, body, signal) {
    const response = await fetch(api ? url.replace(/^\/api/, api) : url, {method: body ? 'POST' : 'GET', signal,
      headers: body ? {'Content-Type': 'application/json'} : {}, body: body ? JSON.stringify(body) : undefined});
    let data = null;
    try { data = await response.json(); } catch (parseError) { data = null; }
    if (response.ok && data) return data;
    // A reply that is not ours, such as a gateway page while the site restarts, reads as offline.
    const failure = new Error(data ? (data.message || 'Please check the form and try again.') : unavailable);
    failure.offline = !data;
    failure.status = response.status;
    if (response.status === 401 && data && data.redirect) location.href = data.redirect;
    throw failure;
  }
  // After a post or an answer the server draws the feed again.
  async function fragment(url) {
    const response = await fetch(url);
    if (!response.ok || response.redirected) throw new Error(url);
    return response.text();
  }
  async function refreshLists() {
    if (api) return;  // a guest adds nothing to the list
    find('feed').innerHTML = await fragment('/feed');
  }
  const card = window.ociCard({find, request, unavailable, stopDictation: () => dictation.stop(), stopReading, updateText,
    refreshLists});
  const {state} = card;
  const dictation = window.ociDictation({find, tooLong, updateText, busy: () => state.reading || state.posting,
    // Spoken words are the writer's own, as typed ones are; the reading they follow still goes with them.
    heard: () => { state.metadata = {...state.metadata, source: 'manual'}; updateText(); card.changed(); }});
  function stopReading() {
    readController?.abort(); readController = null;
    clearTimeout(slowTimer); clearTimeout(abandonTimer);
    state.reading = false; text.readOnly = false;
    find('read').textContent = readLabel; find('stop').hidden = true;
    updateText();
  }
  async function read() {
    dictation.stop();
    if (!text.value.trim() || [...text.value].length > 4000 || state.posting) return;
    stopReading(); find('card').hidden = true; state.reading = true; state.readTried = true; text.readOnly = true;
    dictate.disabled = true;
    find('read').textContent = 'Reading…'; find('read').disabled = true; find('stop').hidden = false;
    find('retry').hidden = true;
    const controller = new AbortController(); readController = controller;
    slowTimer = setTimeout(() => { find('compose-message').textContent = 'Still reading. This can take up to half a minute.'; }, 8000);
    abandonTimer = setTimeout(() => card.openCard({}, unavailable), 25000);
    const params = new URLSearchParams(location.search), issue = params.get('issue');
    // GitHub issue 55: written from a solution's or a piece of evidence's page, the reading attaches to it.
    const from = issue ? {} : params.get('solution') ? {solution: params.get('solution')}
      : params.get('evidence') ? {evidence: params.get('evidence')} : {};
    try {
      const result = await request('/api/extract', {text: text.value, ...card.identity(), issue, ...from}, controller.signal);
      if (readController !== controller) return;
      if (result.payload.language_ok === false) {
        stopReading(); find('compose-message').textContent = result.message; return;
      }
      card.openCard(result.payload, result.message, {source: result.source, extraction_raw: result.extraction_raw,
        model: result.model, latency_ms: result.latency_ms});
      if (result.shortened) card.noteShortened();
    } catch (error) {
      if (readController !== controller) return;
      card.openCard({}, error.name === 'TypeError' || error.offline ? unavailable : error.message);
    }
  }
  function updateText() {
    const size = [...text.value].length;
    dictate.disabled = state.reading || state.posting || (!dictation.listening && size >= 4000);
    find('read').disabled = !text.value.trim() || size > 4000 || state.reading || state.posting;
    find('counter').hidden = size < 3500; find('counter').textContent = `${size} / 4000`;
    card.grow(text);
  }
  form.addEventListener('submit', event => { event.preventDefault(); if (!home) read(); });
  text.addEventListener('input', () => { state.metadata = {...state.metadata, source: 'manual'}; updateText(); card.changed(); });
  text.addEventListener('paste', event => {
    const paste = event.clipboardData.getData('text');
    const next = text.value.slice(0, text.selectionStart) + paste + text.value.slice(text.selectionEnd);
    if ([...next].length > 4000) { event.preventDefault(); find('compose-message').textContent = tooLong; }
  });
  find('anonymous').addEventListener('change', card.changed);
  find('display_name')?.addEventListener('input', card.changed);
  find('stop').addEventListener('click', () => card.openCard());
  find('retry').addEventListener('click', read);
  find('add-issue').addEventListener('click', () => card.addRow('issues'));
  find('add-solution').addEventListener('click', () => card.addRow('solutions'));
  find('add-evidence').addEventListener('click', () => card.addRow('evidence', card.handEvidence()));
  if (!api) find('plain').addEventListener('click', card.openPlain);  // a guest's page has neither button to press
  find('discard').addEventListener('click', () => { dictation.stop(); stopReading(); find('card').hidden = true; card.changed(); text.focus(); });
  if (!api) find('post').addEventListener('click', card.post);
  // Enter in a field on the card would submit the form, reading the statement again and putting away what the writer
  // added (review, 11 November 2026); a name box takes Enter itself, and the card's own buttons post it.
  find('card').addEventListener('keydown', event => { if (event.key === 'Enter' && event.target?.tagName === 'INPUT') event.preventDefault(); });
  // The summary above the form (about_issue.js) chooses positions through this.
  window.oci = {setPositionOnExisting: card.setPositionOnExisting, card, refreshLists};
  window.ociStartReading = read;  // what Read my statement does; Home starts a statement with it
  find('read').textContent = readLabel; updateText(); card.loadCandidates();
})();
