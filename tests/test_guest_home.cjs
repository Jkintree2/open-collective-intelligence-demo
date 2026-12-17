// Guests on Home (GUEST_HOME_ENABLED, 17 December 2026), offline: on a guest's Home the form carries data-api, and
// every call the page's scripts make goes to a guest's own address (/api/guest/...), where nothing is posted. A
// member's page, with no data-api, calls the members' addresses as before (every other .cjs test).
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {setup} = require('./page_harness.js');

const QUESTION = 'how does homelessness relate to the UDHR';
const STATEMENT = 'Data centers raise electricity prices.';

async function guestHome() {
  const asked = [];
  const ociAsk = (box, text) => new Promise(resolve => asked.push({box, text, resolve}));
  const page = await setup(undefined, {issues: {}, solutions: {}, evidence: {}}, {member: 'A guest', home: true, ociAsk,
    after: ['home.js'], prepare: get => { get('compose').dataset.api = '/api/guest'; }});
  const urls = () => page.requests.map(request => request.url);
  const answer = async (url, data) => { page.requests.filter(request => request.url === url).at(-1).resolve(data); await page.flush(); };
  const send = async text => { await page.type(text); await page.get('compose').emit('submit', {}); await page.flush(); };
  return {...page, asked, urls, answer, send};
}

test('the names the form offers come from the guest address', async () => {
  const page = await guestHome();
  assert.deepEqual(page.urls(), ['/api/guest/candidates']);
});

test('a statement is read and previewed at the guest addresses, and nothing is posted', async () => {
  const page = await guestHome();
  await page.answer('/api/guest/candidates', {issues: {}, solutions: {}, evidence: {}, held: {}});
  await page.send(STATEMENT);
  await page.answer('/api/guest/kind', {kind: 'statement'});
  assert.ok(page.urls().includes('/api/guest/extract'));
  await page.answer('/api/guest/extract', {payload: {found: true, language_ok: true,
    issues: [{name: 'Electricity prices'}], solutions: [], evidence: []}, message: '', source: 'model'});
  assert.equal(page.get('card').hidden, false, 'the form opens, filled in');
  await page.runTimer(200);
  assert.ok(page.urls().includes('/api/guest/preview'));
  assert.equal(JSON.parse(page.requests.find(request => request.url === '/api/guest/preview').options.body).display_name, 'A guest');
  await page.answer('/api/guest/preview', {sentences: ['A guest claims Electricity prices'], valid: true, dropped: [], corrected: []});
  // The hidden Post and "my words only" buttons are wired to nothing on a guest's page.
  await page.get('post').click();
  await page.get('plain').click();
  await page.flush();
  assert.deepEqual(page.urls().filter(url => !url.startsWith('/api/guest/')), [], 'no call leaves the guest addresses');
  assert.ok(!page.urls().some(url => url.endsWith('/posts')), 'nothing is posted');
});

test('a question goes to ask, and the list is not fetched again', async () => {
  const page = await guestHome();
  await page.send(QUESTION);
  await page.answer('/api/guest/kind', {kind: 'question'});
  assert.equal(page.asked.length, 1);
  assert.equal(page.get('home-switch').textContent, 'Read it as a statement instead');
  page.asked[0].resolve({status: 'answered', question_id: null});
  await page.flush();
  assert.deepEqual(page.fragments, [], 'a guest adds nothing to the list, so it is not drawn again');
  assert.ok(!page.urls().includes('/api/home/kind'));
});
