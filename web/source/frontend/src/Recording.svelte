<script>
  import { onMount } from 'svelte';
  import { createCapture, identity, request } from './recording.js';
  import './recording.css';
  const POLL_MS = 1000;
  const secure = window.isSecureContext;
  let status = $state(null), error = $state(''), busy = $state(false), name = $state('');
  let enabled = $state(false), vr = $state(false), micLevel = $state(0), meterFrame;
  let pendingClients = $derived(Object.values(status?.clients || {}).filter(client => !client.complete && !client.error).length);
  let capture, clientId, mounted = true, timer;
  let deviceType = $state('browser'), xrSupported = $state(false), xrFrames = $state(0), preview = $state(null), previewElement = $state(null);
  let elapsed = $derived(Math.max(0, Math.floor(((status?.stopped?.server_time_ns || status?.server_time_ns || 0) - (status?.started?.server_time_ns || 0)) / 1e9)));
  let cameraCount = $derived(Object.keys(status?.camera_frames || {}).length);
  let videoSeconds = $derived(Math.floor(Object.values(status?.camera_frames || {}).reduce((sum, n) => sum + n, 0) / 30));
  let uploadedBytes = $derived(Object.values(status?.clients || {}).reduce((sum, c) => sum + (c.bytes || 0), 0));
  $effect(() => { if (previewElement) previewElement.srcObject = preview; });
  /** Command. Persist explicit device identity and record changes. @returns {void} @example saveType() // saves selected headset */
  function saveType() { localStorage.setItem('trossen-recording-type', deviceType); if (/^(Browser|Apple Vision Pro|Other headset)$/.test(name)) name = deviceType === 'vision_pro' ? 'Apple Vision Pro' : deviceType === 'headset' ? 'Other headset' : 'Browser'; saveName(); }

  /** Command. Display capture errors without claiming successful saves. @param {Error} failure Failure details. @returns {void} @example report(new Error('Denied')) // shows error */
  function report(failure) { error = String(failure); console.error(failure); }
  /** Command. Save this browser's readable label. @returns {void} @example saveName() // persists name */
  function saveName() { localStorage.setItem('trossen-recording-name', name); capture?.event('device_identity', {name, device_type: deviceType, device_type_source: 'user_selected'}); }
  /** Command. Read recording state and join/finish this browser as needed. @returns {Promise<void>} @example poll() // refreshes recording state */
  async function poll() {
    try {
      status = await request('/api/recording/status');
      vr = capture.vrActive; xrFrames = capture.xrFrames; preview = capture.stream;
      if (!busy) {
        if (status.active && !status.stopping && capture.sessionId !== status.session_id) await capture.join(status.session_id, name);
        if ((!status.active || status.stopping) && capture.sessionId) { await capture.finish(); }
      }
    } catch (failure) { report(failure); }
    finally { if (mounted) timer = setTimeout(poll, POLL_MS); }
  }
  /** Command. Start the shared recording session or stop and drain this participant. @returns {Promise<void>} @example toggle() // starts raw recording */
  async function toggle() {
    busy = true; error = '';
    if (secure) { capture.resumeAudio().catch(report); capture.sensors().catch(report); }
    try {
      if (status?.active) { status = await request('/api/recording/stop', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }); await capture.finish(); }
      else { status = await request('/api/recording/start', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }); await capture.join(status.session_id, name); }
    } catch (failure) { report(failure); }
    finally { busy = false; }
  }
  /** Command. Attach permitted local camera/microphone to the current or next session. @returns {Promise<void>} @example enableMedia() // permission dialog */
  async function enableMedia(gesture = true) {
    busy = true; error = '';
    try {
      const operations = [capture.prepare(), capture.sensors()];
      if (gesture) operations.push(capture.resumeAudio());
      const results = await Promise.allSettled(operations);
      results.filter(result => result.status === 'rejected').forEach(result => report(result.reason));
      preview = capture.stream; enabled = !!preview?.getTracks().length;
      if (status?.active) await capture.join(status.session_id, name);
    } catch (failure) { report(failure); }
    finally { busy = false; }
  }
  /** Command. Enter immersive VR after a user gesture. @returns {Promise<void>} @example enterVR() // opens VR */
  async function enterVR() { capture.resumeAudio().catch(report); capture.sensors().catch(report); try { await capture.startVR(); vr = true; } catch (failure) { report(failure); } }
  onMount(() => {
    try { clientId = identity(); name = localStorage.getItem('trossen-recording-name') || 'Browser'; if (/^(MacIntel|MacPPC|Win32|Linux.*|Browser) [a-f0-9]{6}$/i.test(name)) name = 'Browser'; deviceType = localStorage.getItem('trossen-recording-type') || 'browser'; capture = createCapture(clientId, report); if (secure && navigator.xr) navigator.xr.isSessionSupported('immersive-vr').then(value => xrSupported = value).catch(report); poll(); if (secure) enableMedia(false);
      /** Command. Refresh live microphone amplitude independently of recording. @returns {void} @example meter() // updates the meter */
      function meter() { micLevel = capture.level(); meterFrame = requestAnimationFrame(meter); }
      meter(); }
    catch (failure) { report(failure); }
    return () => { mounted = false; cancelAnimationFrame(meterFrame); clearTimeout(timer); capture?.dispose(); };
  });
</script>

<section class="recording-panel" aria-label="Recording sessions">
  <div class="recording-heading">
    <h2>Raw recording session</h2>
    <strong class:recording-active={status?.active} aria-live="polite">{busy ? 'Saving / connecting…' : status?.active ? '● RECORDING' : status?.stopping ? 'SAVING…' : 'STOPPED'}</strong>
    <button class="recording-toggle" disabled={busy || !status || status?.stopping} onclick={toggle}>{status?.active ? 'Stop recording session' : 'Start recording session'}</button>
  </div>
  <div class="recording-devices">
    <label><svg class="headset-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16l2 11h-6l-4-4-4 4H2Z" fill="none" stroke="currentColor" /></svg><select aria-label="Device type" bind:value={deviceType} onchange={saveType}><option value="browser">Browser</option><option value="vision_pro">Apple Vision Pro</option><option value="headset">Other headset</option></select></label>
    <label>Device name <input aria-label="Recording device name" bind:value={name} onchange={saveName} /></label>
    {#if !secure}<span>Camera, microphone and motion sensors need HTTPS</span>{/if}
    {#if secure}
    <button disabled={busy} onclick={() => enableMedia()}>{enabled ? 'Check devices / enable audio' : 'Enable devices'}</button>
    {#if preview?.getAudioTracks().length}<label>Microphone <meter min="0" max="1" value={micLevel} aria-label="Live microphone level"></meter></label>{/if}
    {/if}
    <button disabled={!secure || !xrSupported || vr || busy} onclick={enterVR}>{vr ? 'VR active' : 'Enter VR'}</button>
    {#if !secure}<span>VR unavailable over HTTP</span>{:else if !xrSupported}<span>VR unavailable in this browser</span>{/if}
  </div>
  {#if !status?.active && pendingClients}<p class="notice" aria-live="polite">Waiting for {pendingClients} browser uploads to finish. Keep their pages open. Starting another session closes uploads for this session.</p>{/if}
  {#if status?.dropped_records}<p class="error-banner" role="alert">Dropped recording records: {status.dropped_records}. This session is incomplete.</p>{/if}
  {#if status?.session_id}<p class="recording-session" aria-label="Recording totals">{Math.floor(elapsed / 60)}:{String(elapsed % 60).padStart(2, '0')} · {cameraCount} cameras · {videoSeconds}s total video · {status.written_records || 0} records{#if uploadedBytes} · {(uploadedBytes / 1e6).toFixed(1)} MB uploaded{/if} · {xrFrames} XR frames</p>{/if}
  {#if preview?.getVideoTracks().length}<video class="recording-preview" bind:this={previewElement} autoplay muted playsinline aria-label="This browser camera preview"><track kind="captions" /></video>{/if}
  {#if status?.errors?.length}<p class="error-banner" role="alert">{status.errors.join('; ')}</p>{/if}
  {#if status?.error}<p class="error-banner" role="alert">{status.error}</p>{/if}
  {#if error}<p class="error-banner" role="alert">{error}</p>{/if}
</section>

