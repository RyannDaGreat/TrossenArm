<script>
  import { onMount } from 'svelte';
  import { createCapture, identity, request } from './recording.js';
  import './recording.css';
  const POLL_MS = 1000;
  let status = $state(null), error = $state(''), busy = $state(false), name = $state('');
  let video = $state(false), audio = $state(false), enabled = $state(false), sensorEnabled = $state(false), vr = $state(false);
  let pendingClients = $derived(Object.values(status?.clients || {}).filter(client => !client.complete && !client.error).length);
  let capture, clientId, mounted = true, timer;
  /** Command. Display capture errors without claiming successful saves. @param {Error} failure Failure details. @returns {void} @example report(new Error('Denied')) // shows error */
  function report(failure) { error = String(failure); console.error(failure); }
  /** Command. Save this browser's readable label. @returns {void} @example saveName() // persists name */
  function saveName() { localStorage.setItem('trossen-recording-name', name); }
  /** Command. Read recording state and join/finish this browser as needed. @returns {Promise<void>} @example poll() // refreshes recording state */
  async function poll() {
    try {
      status = await request('/api/recording/status');
      vr = capture.vrActive;
      if (!busy) {
        if (status.active && !status.stopping && capture.sessionId !== status.session_id) await capture.join(status.session_id, name);
        if ((!status.active || status.stopping) && capture.sessionId) { await capture.finish(); enabled = false; vr = false; }
      }
    } catch (failure) { report(failure); }
    finally { if (mounted) timer = setTimeout(poll, POLL_MS); }
  }
  /** Command. Start the shared recording session or stop and drain this participant. @returns {Promise<void>} @example toggle() // starts raw recording */
  async function toggle() {
    busy = true; error = '';
    try {
      if (status?.active) { status = await request('/api/recording/stop', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }); await capture.finish(); enabled = false; vr = false; }
      else { status = await request('/api/recording/start', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }); await capture.join(status.session_id, name); }
    } catch (failure) { report(failure); }
    finally { busy = false; }
  }
  /** Command. Attach permitted local camera/microphone to the current or next session. @returns {Promise<void>} @example enableMedia() // permission dialog */
  async function enableMedia() {
    busy = true; error = '';
    try {
      await capture.prepare(video, audio); enabled = true;
      if (status?.active) await capture.join(status.session_id, name);
    } catch (failure) { report(failure); }
    finally { busy = false; }
  }
  /** Command. Enable optional motion sensors with explicit browser permission. @returns {Promise<void>} @example enableSensors() // sensors enabled */
  async function enableSensors() { try { await capture.sensors(); sensorEnabled = true; } catch (failure) { report(failure); } }
  /** Command. Enter immersive VR after a user gesture. @returns {Promise<void>} @example enterVR() // opens VR */
  async function enterVR() { try { await capture.startVR(); vr = true; } catch (failure) { report(failure); } }
  onMount(() => {
    try { clientId = identity(); name = localStorage.getItem('trossen-recording-name') || `${navigator.platform || 'Browser'} ${clientId.slice(0, 6)}`; capture = createCapture(clientId, report); poll(); }
    catch (failure) { report(failure); }
    return () => { mounted = false; clearTimeout(timer); capture?.dispose(); };
  });
</script>

<section class="recording-panel" aria-label="Recording sessions">
  <div class="recording-heading">
    <h2>Raw recording session</h2>
    <strong class:recording-active={status?.active} aria-live="polite">{busy ? 'Saving / connecting…' : status?.active ? '● RECORDING' : status?.stopping ? 'SAVING…' : 'STOPPED'}</strong>
    <button class="recording-toggle" disabled={busy || !status || status?.stopping} onclick={toggle}>{status?.active ? 'Stop recording session' : 'Start recording session'}</button>
  </div>
  <p class="notice">Robot readings and four camera videos save in data/recordings. All open browsers contribute device metadata. Enable camera and microphone on each device to include them.</p>
  <div class="recording-devices">
    <label>Device name <input aria-label="Recording device name" bind:value={name} onchange={saveName} disabled={status?.active} /></label>
    <label><input type="checkbox" bind:checked={video} disabled={enabled || busy} /> This browser's camera</label>
    <label><input type="checkbox" bind:checked={audio} disabled={enabled || busy} /> Microphone</label>
    <button disabled={busy || enabled || (!video && !audio)} onclick={enableMedia}>{enabled ? 'Device capture enabled' : 'Enable selected devices'}</button>
    <button disabled={sensorEnabled || busy} onclick={enableSensors}>{sensorEnabled ? 'Motion sensors enabled' : 'Enable motion sensors'}</button>
    <button disabled={!status?.active || vr || busy} onclick={enterVR}>{vr ? 'VR active' : 'Enter VR / record pose'}</button>
  </div>
  <p class="notice">Keep this page open until uploads finish. Remote camera, microphone, and VR access require HTTPS. VR saves headset pose and eye matrices where supported; these are not physical stereo camera images.</p>
  {#if !status?.active && pendingClients}<p class="notice" aria-live="polite">Waiting for {pendingClients} browser uploads to finish. Keep their pages open. Starting another session closes uploads for this session.</p>{/if}
  {#if status?.dropped_records}<p class="error-banner" role="alert">Dropped recording records: {status.dropped_records}. This session is incomplete.</p>{/if}
  {#if status?.session_id}<p class="recording-session">Session: {status.session_id}</p>{/if}
  {#if status?.errors?.length}<p class="error-banner" role="alert">{status.errors.join('; ')}</p>{/if}
  {#if status?.error}<p class="error-banner" role="alert">{status.error}</p>{/if}
  {#if error}<p class="error-banner" role="alert">{error}</p>{/if}
</section>
