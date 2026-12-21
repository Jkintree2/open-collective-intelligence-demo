// Phase 3: the card's Place row (04_interface.md, "A place on the card"). Loads before card.js, only with
// PLACES_ENABLED, and registers on the card hook. The place is the writer's choice: a country (or "Not about one
// place") and a town or area, sent with the post as {country, area}. Since 19 December 2026 (John, "Location") the
// row may be filled in for the writer when the place is already known (04_interface.md, "A place filled in for
// you"): from the statement itself (PLACE_READING_ENABLED, a request of its own), from earlier statements on the same evidence or issue
// (PLACE_PREFILL_ENABLED). The writer can always change it, and Post sends what the row shows.
(() => {
  function placeRow({find, request, node, text, state, changed}) {
    const AREA = 'Town or area, optional';
    const ANONYMOUS = 'A town can tell others who wrote an anonymous statement. Add one only if you are happy with that.';
    const NEEDS_COUNTRY = 'Please choose the country for this town or area.';
    // Draft copy for John (04_interface.md), one line under the row for the offer shown.
    const FROM = {statement: 'Read from your statement. Change it if it is wrong.',
      evidence: 'Filled in from earlier statements about this evidence. Change it if this statement is about somewhere else.',
      issue: 'Filled in from earlier statements about this issue. Change it if this statement is about somewhere else.'};
    const RANK = ['statement', 'evidence', 'issue'];  // highest first, below the writer's own choice
    const row = node('div', '', 'place-row');
    const country = node('select'), area = node('input');
    country.id = 'place-country'; area.id = 'place-area'; area.type = 'text'; area.maxLength = 80;
    const countryLabel = node('label', 'Place'), areaLabel = node('label', AREA);
    countryLabel.htmlFor = country.id; areaLabel.htmlFor = area.id;
    const note = node('p', ANONYMOUS, 'place-note'), problem = node('p', '', 'place-problem');
    problem.setAttribute('role', 'status');
    row.append(countryLabel, country, areaLabel, area, note, problem);
    row.hidden = true;
    find('add-evidence').after(row);

    const anonymous = () => Boolean(find('anonymous')?.checked);
    // The post being edited starts at its own place (Q24); a new one at "Not about one place", named or
    // anonymous (John, 9 November 2026: a global statement started at his account's country). The writer's
    // own choice stays.
    let chosen = null, settings = null, offers = {}, turn = 0, source = null;
    const from = node('p', '', 'place-note');  // added to the row only when a filling is switched on
    from.hidden = true;
    function editing() {
      try { return JSON.parse(find('edit-post')?.textContent || 'null')?.place || null; } catch { return null; }
    }
    const isEditing = () => Boolean(state.editing || find('edit-post')?.textContent);
    // The offer ranked highest is shown unless the writer has chosen; an anonymous statement gets the country only
    // (John, 19 December 2026). With no offer the row is at "Not about one place".
    function start() {
      if (chosen) return;
      source = RANK.find(name => offers[name]) || null;
      const place = source ? offers[source] : {};
      country.value = place.country || ''; area.value = (!anonymous() && place.area) || '';
      from.textContent = source ? FROM[source] : ''; from.hidden = !source;
    }
    function show() {
      note.hidden = !anonymous();
      problem.textContent = area.value.trim() && !country.value ? NEEDS_COUNTRY : '';
    }
    function offer(name, place) {
      if (chosen || !RANK.includes(name) || !place || typeof place.country !== 'string' || !place.country) return;
      if (![...country.children].some(option => option.value === place.country)) return;
      offers[name] = {country: place.country, area: typeof place.area === 'string' ? place.area : null};
      start(); show(); changed();
    }
    for (const name of ['input', 'change']) {
      for (const control of [country, area]) control.addEventListener(name, () => { chosen = {}; from.hidden = true; show(); changed(); });
    }
    find('anonymous')?.addEventListener('change', () => { start(); show(); });
    // Earlier statements on the issues and the evidence the form names (the evidence by its link too); the server
    // says which gave the place. A late or failed answer changes nothing.
    const values = (rows, field, most) => rows.map(item => item[field]?.value.trim()).filter(Boolean).slice(0, most);
    async function suggest() {
      if (!settings?.prefill || chosen || isEditing()) return;
      const pairs = [...values(state.groups.issues, 'name', 3).map(name => ['issue', name]),
        ...values(state.groups.evidence, 'name', 5).map(name => ['evidence', name]),
        ...values(state.groups.evidence, 'url', 5).map(url => ['link', url])];
      if (!pairs.length) return;
      const asked = turn, query = new URLSearchParams(pairs);
      try {
        const answer = await request(`/api/place/suggest?${query}`);
        if (asked === turn && answer?.place && answer.source) offer(answer.source, answer.place);
      } catch { /* nothing filled in: the row stays as it was */ }
    }

    const ready = (async () => {
      try {
        const places = await request('/api/place');
        country.replaceChildren(new Option(places.not_one_place, ''), ...places.choices.map(([code, name]) => new Option(name, code)));
        if (places.prefill || places.reading) { settings = places; row.append(from); }
        chosen ||= editing();
        if (chosen) { country.value = chosen.country || ''; area.value = chosen.area || ''; } else start();
        // Sent only once the row is there; without it an edit keeps the post's place and a new post has none.
        state.place = () => ({country: country.value || null, area: area.value.trim() || null});
        row.hidden = false; show(); changed();
      } catch { /* no Place row: the card works as before */ }
    })();
    // The place the statement itself names, asked for in a request of its own once a reading has answered, whether
    // or not it found anything for the form (John's Wichita statement, 20 December 2026: a reading that finds
    // nothing still leaves a statement with a place in it). Never for a form opened by hand, or when the language
    // model did not answer, which cost nothing. A late or failed answer changes nothing.
    async function read(meta) {
      const statement = text?.value.trim(), answered = meta?.source === 'model' || Boolean(meta?.model);
      if (!settings?.reading || chosen || isEditing() || !answered || !statement) return;
      const asked = turn;
      try {
        const answer = await request('/api/place/read', {text: statement});
        if (asked === turn && answer?.place) offer('statement', answer.place);
      } catch { /* nothing filled in: the row stays as it was */ }
    }
    // A new statement starts at "Not about one place", whatever the last one chose, unless a place is offered.
    return {
      opened(payload, meta) {
        turn += 1; offers = {}; start(); show();
        ready.then(() => { read(meta); suggest(); });
      },
      posted() { chosen = null; offers = {}; turn += 1; start(); show(); },
    };
  }
  // A page without what the row needs (such as the "+ add evidence" button) keeps a working card, with no row.
  (window.ociCardExtras ||= []).push(helpers => { try { return placeRow(helpers); } catch { return {}; } });
})();
