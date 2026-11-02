const $ = document.querySelector.bind(document);
let session = '', offset = 0, media = [], playing = false, startClock = 0, startTime = 0;
const PAGE = 50, MS_PER_SECOND = 1000, SEEK_TOLERANCE = .15;
/** Command. Display an asynchronous operation error. @param {Error} error failure @returns {void} @example fail(new Error('Missing file')) // displays Missing file */
function fail(error) { $('#error').textContent = error.message; }
/** Query. Fetch local JSON, reporting HTTP errors. @param {string} url local endpoint @returns {Promise<object>} parsed response @example get('/api/sessions') // session array */
async function get(url) { const response = await fetch(url); if (!response.ok) throw new Error(await response.text()); return response.json(); }
/** Pure function. Encode each filename segment. @param {string} path relative file @returns {string} encoded path @example encoded('clients/a b/video.mp4') // 'clients/a%20b/video.mp4' */
function encoded(path) { return path.split('/').map(encodeURIComponent).join('/'); }
/** Pure function. Find the saved frame at or before session time. @param {object} item media descriptor @param {number} time session seconds @returns {?number} video seconds, or null if unaligned @example videoTime({timeline:[[0.1,0],[0.2,0.033]]},0.21) // 0.033 */
function videoTime(item, time) {
  if (!item.timeline.length) return item.start === null ? null : Math.max(0, time - item.start);
  let low = 0, high = item.timeline.length;
  while (low < high) { const mid = Math.floor((low + high) / 2); if (item.timeline[mid][0] <= time) low = mid + 1; else high = mid; }
  return item.timeline[Math.max(0, low - 1)][1];
}
/** Command. Seek all aligned videos to saved/estimated session time. @param {number} time seconds @returns {void} @example seek(2) // updates aligned video positions */
function seek(time) {
  $('#seek').value = time; $('#time').textContent = `${time.toFixed(2)} s`;
  for (const item of media) { const target = videoTime(item, time); if (target !== null && item.video.readyState && Math.abs(item.video.currentTime - target) > SEEK_TOLERANCE) item.video.currentTime = target; }
}
/** Command. Stop shared playback and pause videos. @returns {void} @example pause() // Play together button restored */
function pause() { playing = false; $('#play').textContent = 'Play together'; for (const item of media) item.video.pause(); }
/** Command. Animate shared playback against timestamp clock. @param {number} now monotonic browser milliseconds @returns {void} @example tick(performance.now()) // advances timeline */
function tick(now) { if (!playing) return; const time = Math.min(Number($('#seek').max), startTime + (now - startClock) / MS_PER_SECOND); seek(time); if (time >= Number($('#seek').max)) pause(); else requestAnimationFrame(tick); }
/** Command. Load a page of raw records. @returns {Promise<void>} @example raw() // renders first 50 source records */
async function raw() {
  if (!$('#sources').value) { $('#records').textContent = 'No JSONL files'; return; }
  const result = await get(`/api/sessions/${session}/records?file=${encodeURIComponent($('#sources').value)}&offset=${offset}`);
  $('#records').textContent = result.rows.map(row => JSON.stringify(row, null, 2)).join('\n');
  $('#page').textContent = ` Rows ${offset + 1}–${offset + result.rows.length}`;
  $('#previous').disabled = offset === 0; $('#next').disabled = !result.more;
}
/** Command. Render selected session and lazy browser-compatible media. @returns {Promise<void>} @example select() // shows selected saved session */
async function select() {
  pause(); session = $('#sessions').value; if (!session) return; $('#error').textContent = ''; offset = 0;
  const data = await get(`/api/sessions/${session}`), manifest = data.manifest;
  $('#manifest').textContent = JSON.stringify(manifest, null, 2);
  $('#status').textContent = `${manifest.active ? 'Recording' : manifest.stopping ? 'Saving' : 'Saved'} · ${manifest.written_records} records · ${manifest.dropped_records} dropped · ${manifest.errors.length} errors`;
  if (manifest.errors.length) $('#error').textContent = manifest.errors.join('\n');
  $('#seek').max = Math.max(.01, data.duration); $('#videos').replaceChildren(); media = [];
  for (const item of data.media) {
    const card = document.createElement('article'), heading = document.createElement('h2'), note = document.createElement('small'), video = document.createElement('video');
    heading.textContent = item.label; note.textContent = item.alignment; video.controls = true; video.playsInline = true; video.preload = 'metadata';
    video.src = `/api/sessions/${session}/preview/${encoded(item.file)}`;
    video.addEventListener('error', () => fail(new Error(`Cannot preview ${item.file}. If still saving, refresh when complete. Original file remains downloadable.`)));
    card.append(heading, video, note); $('#videos').append(card); media.push({...item, video});
  }
  $('#sources').replaceChildren(); $('#files').replaceChildren();
  for (const file of data.files) {
    const link = document.createElement('a'); link.textContent = `${file.path} (${file.bytes.toLocaleString()} bytes)`; link.href = `/api/sessions/${session}/file/${encoded(file.path)}`; $('#files').append(link);
    if (file.path.endsWith('.jsonl')) { const option = document.createElement('option'); option.value = file.path; option.textContent = file.path; $('#sources').append(option); }
  }
  $('#sources').value = data.files.some(file => file.path === 'records.jsonl') ? 'records.jsonl' : $('#sources').value;
  seek(0); await raw();
}
/** Command. Refresh session list and preserve selection. @returns {Promise<void>} @example refresh() // discovers newly saved recordings */
async function refresh() {
  const list = await get('/api/sessions'); $('#sessions').replaceChildren();
  for (const item of list) { const option = document.createElement('option'); option.value = item.session_id; option.textContent = item.session_id; $('#sessions').append(option); }
  if (list.some(item => item.session_id === session)) $('#sessions').value = session;
  if (!list.length) $('#status').textContent = 'No recordings yet'; else await select();
}
$('#refresh').onclick = () => refresh().catch(fail);
$('#sessions').onchange = () => select().catch(fail);
$('#sources').onchange = () => { offset = 0; raw().catch(fail); };
$('#previous').onclick = () => { offset = Math.max(0, offset - PAGE); raw().catch(fail); };
$('#next').onclick = () => { offset += PAGE; raw().catch(fail); };
$('#seek').oninput = () => { pause(); seek(Number($('#seek').value)); };
$('#play').onclick = async () => {
  if (playing) { pause(); return; }
  try {
    startTime = Number($('#seek').value); startClock = performance.now();
    for (const item of media) if (videoTime(item, startTime) !== null) await item.video.play();
    playing = true; $('#play').textContent = 'Pause'; requestAnimationFrame(tick);
  } catch (error) { pause(); fail(error); }
};
refresh().catch(fail);
