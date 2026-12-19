// Phase 3: the card's Place row (place.js, PLACES_ENABLED). A new statement starts at "Not about one place", named
// or anonymous, whatever the account's country (John, 9 November 2026); a town needs a country; the place goes with
// the card as {country, area}.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {Element, setup} = require('./page_harness.js');

const PLACES = {not_one_place: 'Not about one place', choices: [['DE', 'Germany'], ['US', 'United States']], country: 'US'};
const NEEDS_COUNTRY = 'Please choose the country for this town or area.';

async function page(options = {}, places = PLACES) {
  const p = await setup(undefined, undefined, {member: 'Ada Tester', before: ['place.js'], ...options});
  if (options.editing) p.get('edit-post').textContent = JSON.stringify(options.editing);
  if (places) p.requests.find(r => r.url === '/api/place').resolve(places);
  await p.flush();
  const row = p.get('add-evidence').afterNodes?.[0];
  return {...p, row, country: row.children[1], area: row.children[3], note: row.children[4], problem: row.children[5]};
}

async function sent(p) {
  await p.type('The river floods every spring'); await p.get('stop').emit('click'); await p.runTimer(200);
  return JSON.parse(p.requests.filter(r => r.url === '/api/preview').at(-1).options.body);
}

test('the row sits under the card rows, with the list and the town field labelled', async () => {
  const p = await page();
  assert.equal(p.row.className, 'place-row');
  assert.equal(p.row.hidden, false);
  assert.equal(p.row.children[0].textContent, 'Place');
  assert.equal(p.row.children[2].textContent, 'Town or area, optional');
  assert.deepEqual(p.country.children.map(option => [option.value, option.text]),
    [['', 'Not about one place'], ['DE', 'Germany'], ['US', 'United States']]);
  assert.equal(p.area.maxLength, 80);
});

test('a named statement starts at "Not about one place", not the account country', async () => {
  const p = await page();
  assert.equal(p.country.value, '');
  assert.equal(p.note.hidden, true);
  assert.deepEqual((await sent(p)).place, {country: null, area: null});
  // A country the writer picks is sent.
  p.country.value = 'US'; await p.country.emit('change');
  assert.deepEqual((await sent(p)).place, {country: 'US', area: null});
});

test('an anonymous statement starts empty and says what a town can tell', async () => {
  const p = await page();
  p.get('anonymous').checked = true; await p.get('anonymous').emit('change');
  assert.equal(p.country.value, '');
  assert.equal(p.note.hidden, false);
  assert.equal(p.note.textContent, 'A town can tell others who wrote an anonymous statement. Add one only if you are happy with that.');
  assert.deepEqual((await sent(p)).place, {country: null, area: null});
  // Back to the name: still "Not about one place", as long as the writer has not chosen.
  p.get('anonymous').checked = false; await p.get('anonymous').emit('change');
  assert.equal(p.country.value, '');
});

test('the writer\'s own choice stays through a reading and the anonymous box', async () => {
  const p = await page();
  p.country.value = 'DE'; p.area.value = ' Hamburg '; await p.area.emit('input');
  p.get('anonymous').checked = true; await p.get('anonymous').emit('change');
  assert.equal(p.country.value, 'DE');
  assert.equal(p.note.hidden, false);
  assert.deepEqual((await sent(p)).place, {country: 'DE', area: 'Hamburg'});
});

test('a town with "Not about one place" asks for the country', async () => {
  const p = await page();
  p.country.value = ''; await p.country.emit('change');
  assert.equal(p.problem.textContent, '');
  p.area.value = 'Springfield'; await p.area.emit('input');
  assert.equal(p.problem.textContent, NEEDS_COUNTRY);
  p.country.value = 'US'; await p.country.emit('change');
  assert.equal(p.problem.textContent, '');
});

test('the edit page starts at the post\'s own place, whatever the account says', async () => {
  const editing = {id: 'post-1', text: 'Floods', anonymous: true, card: {issues: [], solutions: [], evidence: []},
    place: {country: 'DE', area: 'Hamburg'}};
  const p = await page({editing});
  assert.equal(p.country.value, 'DE');
  assert.equal(p.area.value, 'Hamburg');
  p.load('edit_post.js'); await p.flush();
  assert.equal(p.country.value, 'DE');
  const none = await page({editing: {...editing, place: {country: null, area: null}}});
  assert.equal(none.country.value, '');
});

test('without the list there is no row and the card sends no place', async () => {
  const p = await page({}, null);
  p.requests.find(r => r.url === '/api/place').fail(404, {message: 'Not found'});
  await p.flush();
  assert.equal(p.row.hidden, true);
  assert.equal('place' in await sent(p), false);
});

test('without place.js the card sends no place', async () => {
  const p = await setup(undefined, undefined, {member: 'Ada Tester'});
  assert.equal(p.requests.some(r => r.url === '/api/place'), false);
  await p.type('The river floods every spring'); await p.get('stop').emit('click'); await p.runTimer(200);
  assert.equal('place' in JSON.parse(p.requests.filter(r => r.url === '/api/preview').at(-1).options.body), false);
});

test('after a post the next statement starts afresh at "Not about one place"', async () => {
  const p = await page();
  await p.type('The river floods every spring'); await p.get('stop').emit('click');
  const row = p.get('issue-rows').children.at(-1);
  row.children[1].value = 'River flooding'; await row.emit('input');
  p.country.value = 'DE'; p.area.value = 'Hamburg'; await p.area.emit('input');
  await p.runTimer(200);
  p.requests.at(-1).resolve({sentences: ['x'], valid: true, dropped: [], corrected: []}); await p.flush();
  const clicking = p.get('post').emit('click'); await p.flush();
  const posted = p.requests.at(-1);
  assert.equal(posted.url, '/api/posts');
  assert.deepEqual(JSON.parse(posted.options.body).place, {country: 'DE', area: 'Hamburg'});
  posted.resolve({id: 'p1'}); await clicking; await p.flush();
  assert.deepEqual([p.country.value, p.area.value], ['', '']);
  p.get('anonymous').checked = true; await p.get('anonymous').emit('change');
  await p.type('A second statement'); await p.get('stop').emit('click');
  assert.deepEqual([p.country.value, p.area.value], ['', '']);
});

test('a page where the row cannot be placed keeps a working card, with no row and no place', async () => {
  const after = Element.prototype.after;
  Element.prototype.after = function () { throw new TypeError('no place for the row'); };  // as when the button is missing
  try {
    const p = await setup(undefined, undefined, {member: 'Ada Tester', before: ['place.js']});
    assert.equal(p.requests.some(r => r.url === '/api/place'), false);
    await p.type('The river floods every spring'); await p.get('stop').emit('click');
    assert.equal(p.get('card').hidden, false);
    assert.equal(p.get('issue-rows').children.length, 1);
    await p.runTimer(200);
    const body = JSON.parse(p.requests.filter(r => r.url === '/api/preview').at(-1).options.body);
    assert.equal('place' in body, false);
  } finally { Element.prototype.after = after; }
});

// The Place row filled in for the writer (John, 19 December 2026, "Location"), phase A: from earlier statements
// on the same issue (PLACE_PREFILL_ENABLED). The writer's choice always wins; an anonymous statement gets the country
// only; an edited post keeps its own place.
const PREFILL = {...PLACES, prefill: true};
const FROM_ISSUE = 'Filled in from earlier statements about this issue. Change it if this statement is about somewhere else.';
const BLU = {place: {country: 'US', area: 'St. Louis'}, source: 'issue'};
const suggestions = p => p.requests.filter(r => r.url.startsWith('/api/place/suggest'));

async function read(p, issues = [{name: 'Blu City Condominiums'}], extra = {}) {
  await p.type('The lifts at Blu City are broken again'); await p.get('compose').emit('submit');
  p.requests.filter(r => r.url === '/api/extract').at(-1).resolve({payload: {found: true, language_ok: true,
    issues, solutions: [], evidence: [], ...extra}, source: 'model', extraction_raw: '{}', model: 'reader', latency_ms: 5});
  await p.flush();
}
const line = p => p.row.children[6];
// What the card would send now, without opening it again (sent() reopens the form, which starts it afresh).
async function shown(p) {
  await p.runTimer(200);
  return JSON.parse(p.requests.filter(r => r.url === '/api/preview').at(-1).options.body);
}

test('with the filling off no suggestion is asked for, the row starts empty and has no extra line', async () => {
  const p = await page();
  await read(p);
  assert.equal(suggestions(p).length, 0);
  assert.equal(p.country.value, '');
  assert.equal(p.row.children.length, 6);
});

test('an issue whose earlier statements agree fills in the row, says so, and Post sends it', async () => {
  const p = await page({}, PREFILL);
  await read(p);
  const asked = suggestions(p);
  assert.equal(asked.length, 1);
  assert.equal(asked[0].url, '/api/place/suggest?issue=Blu+City+Condominiums');
  assert.equal(line(p).hidden, true);
  asked[0].resolve(BLU); await p.flush();
  assert.deepEqual([p.country.value, p.area.value], ['US', 'St. Louis']);
  assert.equal(line(p).hidden, false);
  assert.equal(line(p).textContent, FROM_ISSUE);
  assert.equal(line(p).className, 'place-note');
  assert.deepEqual((await shown(p)).place, {country: 'US', area: 'St. Louis'});
});

test('the writer picking a place before the answer arrives keeps it, with no line', async () => {
  const p = await page({}, PREFILL);
  await read(p);
  p.country.value = 'DE'; await p.country.emit('change');
  suggestions(p)[0].resolve(BLU); await p.flush();
  assert.deepEqual([p.country.value, p.area.value], ['DE', '']);
  assert.equal(line(p).hidden, true);
});

test('changing a filled in place removes the line and keeps the change', async () => {
  const p = await page({}, PREFILL);
  await read(p); suggestions(p)[0].resolve(BLU); await p.flush();
  p.area.value = 'Clayton'; await p.area.emit('input');
  assert.equal(line(p).hidden, true);
  assert.deepEqual((await shown(p)).place, {country: 'US', area: 'Clayton'});
});

test('an anonymous statement gets the country only, and the town comes back with the name', async () => {
  const p = await page({}, PREFILL);
  p.get('anonymous').checked = true; await p.get('anonymous').emit('change');
  await read(p); suggestions(p)[0].resolve(BLU); await p.flush();
  assert.deepEqual([p.country.value, p.area.value], ['US', '']);
  assert.equal(p.note.hidden, false);
  p.get('anonymous').checked = false; await p.get('anonymous').emit('change');
  assert.deepEqual([p.country.value, p.area.value], ['US', 'St. Louis']);
  // Ticked after the town was filled in: the town goes, the country stays.
  p.get('anonymous').checked = true; await p.get('anonymous').emit('change');
  assert.deepEqual([p.country.value, p.area.value], ['US', '']);
  assert.deepEqual((await shown(p)).place, {country: 'US', area: null});
});

test('an edited post keeps its own place and asks for no suggestion', async () => {
  const editing = {id: 'post-1', text: 'Lifts', anonymous: false, card: {issues: [{name: 'Blu City Condominiums'}],
    solutions: [], evidence: []}, place: {country: 'DE', area: 'Hamburg'}};
  const p = await page({editing}, PREFILL);
  p.load('edit_post.js'); await p.flush(); await p.runTimer(50);
  assert.equal(p.get('issue-rows').children.length, 1);
  assert.equal(suggestions(p).length, 0);
  assert.deepEqual([p.country.value, p.area.value], ['DE', 'Hamburg']);
  const none = await page({editing: {...editing, place: {country: null, area: null}}}, PREFILL);
  none.load('edit_post.js'); await none.flush(); await none.runTimer(50);
  assert.equal(suggestions(none).length, 0);
  assert.equal(none.country.value, '');
});

test('after a post the next statement starts empty', async () => {
  const p = await page({}, PREFILL);
  await read(p); suggestions(p)[0].resolve(BLU); await p.flush();
  await p.runTimer(200);
  p.requests.filter(r => r.url === '/api/preview').at(-1).resolve({sentences: ['x'], valid: true, dropped: [], corrected: []});
  await p.flush();
  const clicking = p.get('post').emit('click'); await p.flush();
  const posted = p.requests.at(-1);
  assert.deepEqual(JSON.parse(posted.options.body).place, {country: 'US', area: 'St. Louis'});
  posted.resolve({id: 'p1'}); await clicking; await p.flush();
  assert.deepEqual([p.country.value, p.area.value], ['', '']);
  assert.equal(line(p).hidden, true);
  // A card opened by hand with no issue named asks for nothing.
  await p.type('A second statement'); await p.get('stop').emit('click'); await p.flush();
  assert.equal(suggestions(p).length, 1);
  assert.deepEqual([p.country.value, p.area.value], ['', '']);
});

test('a failed or late answer changes nothing', async () => {
  const p = await page({}, PREFILL);
  await read(p);
  suggestions(p)[0].fail(500, {message: 'Something went wrong'}); await p.flush();
  assert.deepEqual([p.country.value, p.area.value], ['', '']);
  assert.equal(line(p).hidden, true);
  // An answer for a form opened before this one is not applied.
  await read(p, [{name: 'Hamburg harbour'}]);
  const late = suggestions(p)[1];
  await read(p, [{name: 'Climate change'}]);
  late.resolve({place: {country: 'DE', area: 'Hamburg'}, source: 'issue'}); await p.flush();
  assert.deepEqual([p.country.value, p.area.value], ['', '']);
  // A country the list does not hold, or an answer with no place, fills nothing in.
  suggestions(p)[2].resolve({place: {country: 'XX', area: 'Nowhere'}, source: 'issue'}); await p.flush();
  assert.deepEqual([p.country.value, p.area.value], ['', '']);
});

// Phase B (PLACE_READING_ENABLED): the place the reading found in the statement, offered as payload.place_suggested.
const BOTH = {...PLACES, prefill: true, reading: true};
const FROM_STATEMENT = 'Read from your statement. Change it if it is wrong.';
const AUSTIN = {place_suggested: {country: 'US', area: 'Austin'}};

test('a place read from the statement beats the issue\'s, and the writer\'s choice beats both', async () => {
  const p = await page({}, BOTH);
  await read(p, [{name: 'Blu City Condominiums'}], AUSTIN);
  assert.deepEqual([p.country.value, p.area.value], ['US', 'Austin']);
  assert.equal(line(p).textContent, FROM_STATEMENT);
  suggestions(p)[0].resolve(BLU); await p.flush();
  assert.deepEqual([p.country.value, p.area.value], ['US', 'Austin']);
  assert.equal(line(p).textContent, FROM_STATEMENT);
  assert.deepEqual((await shown(p)).place, {country: 'US', area: 'Austin'});
  // The reading's place is never sent as anything but the row.
  assert.equal('place_suggested' in await shown(p), false);
  p.country.value = 'DE'; await p.country.emit('change');
  assert.equal(line(p).hidden, true);
  assert.deepEqual((await shown(p)).place, {country: 'DE', area: 'Austin'});
});

test('the issue\'s place shows when the statement names none', async () => {
  const p = await page({}, BOTH);
  await read(p);
  suggestions(p)[0].resolve(BLU); await p.flush();
  assert.deepEqual([p.country.value, p.area.value], ['US', 'St. Louis']);
  assert.equal(line(p).textContent, FROM_ISSUE);
});

test('with the reading switch off a suggested place is ignored', async () => {
  const p = await page({}, PREFILL);
  await read(p, [{name: 'Blu City Condominiums'}], AUSTIN);
  assert.deepEqual([p.country.value, p.area.value], ['', '']);
  const only = await page({}, {...PLACES, reading: true});
  await read(only, [{name: 'Blu City Condominiums'}], AUSTIN);
  assert.equal(suggestions(only).length, 0);
  assert.deepEqual([only.country.value, only.area.value], ['US', 'Austin']);
  // Anonymous: the country only.
  only.get('anonymous').checked = true; await only.get('anonymous').emit('change');
  assert.deepEqual([only.country.value, only.area.value], ['US', '']);
});

// Phase C: earlier statements about the same evidence, asked for with the issues; the server says which gave it.
test('the evidence rows\' names and links go with the issue names, and the evidence\'s place shows', async () => {
  const p = await page({}, PREFILL);
  await read(p, [{name: 'Climate change'}], {evidence: [{name: 'Hail storm in Wichita', url: 'https://example.org/hail',
    stance: 'supports', about: 'Climate change'}]});
  const asked = suggestions(p);
  assert.equal(asked.length, 1);
  assert.equal(asked[0].url, '/api/place/suggest?issue=Climate+change&evidence=Hail+storm+in+Wichita&link=https%3A%2F%2Fexample.org%2Fhail');
  asked[0].resolve({place: {country: 'US', area: 'Wichita'}, source: 'evidence'}); await p.flush();
  assert.deepEqual([p.country.value, p.area.value], ['US', 'Wichita']);
  assert.equal(line(p).textContent, 'Filled in from earlier statements about this evidence. Change it if this statement is about somewhere else.');
});

test('the statement\'s own place beats the evidence\'s', async () => {
  const p = await page({}, BOTH);
  await read(p, [{name: 'Climate change'}], {...AUSTIN, evidence: [{name: 'Hail storm in Wichita', url: null,
    stance: 'supports', about: 'Climate change'}]});
  suggestions(p)[0].resolve({place: {country: 'US', area: 'Wichita'}, source: 'evidence'}); await p.flush();
  assert.deepEqual([p.country.value, p.area.value], ['US', 'Austin']);
  assert.equal(line(p).textContent, FROM_STATEMENT);
});
