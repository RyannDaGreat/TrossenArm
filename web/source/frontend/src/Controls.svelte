<script>
  import { v4 as uuid } from 'uuid';
  import { onMount } from 'svelte';
  import Stopwatch from './widgets/Stopwatch/Stopwatch.svelte';
  let { state: leftState, rightState, presets, arms } = $props();
  let dialog, confirmation;
  let overrideKey = $state(null);
  let dismissed = $state({});
  let speedMultipliers = $state({left: 3, right: 3});
  const jointNames = ['Base yaw', 'Shoulder', 'Elbow', 'Wrist pitch', 'Wrist yaw', 'Tool roll', 'Gripper'];
  const heartbeatMs = 100, requestTimeoutMs = 1500;
  const choices = [{ role: 'follower_left', title: 'Left follower up', number: '01' }, { role: 'follower_right', title: 'Right follower up', number: '02' }, { role: 'leader_left', title: 'Left leader up', number: '03' }, { role: 'leader_right', title: 'Right leader up', number: '04' }];
  const keys = ['left', 'right', ...choices.map(choice => choice.role)];
  let sessions = $state(Object.fromEntries(keys.map(key => [key, { running: false, pending: false, error: '' }])));
  const transport = Object.fromEntries(keys.map(key => [key, { client: uuid(), sequence: 0, generation: 0, sending: false, timer: null }]));
  let independent = $derived(!!presets?.arms);

  /** Query. Read the server state belonging to a single control channel. */
  function stateFor(key) { return key === 'left' ? leftState : key === 'right' ? rightState : presets?.arms?.[key]; }
  /** Query. Include unconfirmed stops and requests still in flight in reservations. */
  function busy(key) { const state = stateFor(key); return (key.includes('_') && sessions[key].running) || sessions[key].pending || !!state?.enabled || !!state?.role || !!state?.stop_pending || state?.active === true || state?.active === null; }
  /** Query. Explain why a channel cannot start. @param {string} key Channel. @returns {string} Reason, or empty when available. */
  function blocked(key) {
    if (!independent) return 'Waiting for robot controller status.';
    if (busy(key)) return 'This control is already running or waiting for a stop. Stop it before starting again.';
    const pair = key.includes('_') ? key.split('_')[1] : key;
    const state = stateFor(pair);
    if (state?.mode !== 'ready') return state?.error || `${pair} robot connection: ${state?.mode || 'waiting for status'}. Movement is not available until the connection is ready.`;
    if (key === pair) return busy(`leader_${pair}`) || busy(`follower_${pair}`) ? 'Stop this pair’s position move before starting puppet mode.' : '';
    if (busy(pair)) return 'Stop this pair’s puppet mode before starting a position move.';
    if (!arms?.[key]?.ready) return arms?.[key]?.error || `${key.replaceAll('_', ' ')}: waiting for robot feedback.`;
    return presets?.available?.includes(key) ? '' : 'The controller has not made this position move available.';
  }
  /** Query. Build intent with immutable channel identity and monotonic ordering. */
  function body(key, action) {
    const channel = transport[key];
    return { action, client: channel.client, sequence: ++channel.sequence, ...(key.includes('_') ? {role:key} : {side:key}) };
  }
  /** Query. Select the endpoint from the channel, never from the last clicked card. */
  function endpoint(key) { return `/api/${key.includes('_') ? 'presets' : 'puppet'}`; }
  /** Command. Send one channel's intent and preserve the original rejection reason. */
  async function send(key, action, overridePose = false, preset = 'up') {
    const response = await fetch(endpoint(key), {method:'POST', headers:{'Content-Type':'application/json'}, signal:AbortSignal.timeout(requestTimeoutMs), body:JSON.stringify({...body(key, action), ...(key.includes('_') && action === 'start' ? {preset} : {}), ...(!key.includes('_') && action === 'arm' ? {override_pose: overridePose, speed_multiplier: speedMultipliers[key]} : {})})});
    const result = await response.json();
    if (!response.ok) {
      let reason = result.detail;
      if (reason === 'Puppet mode is not armed') {
        const statusResponse = await fetch('/api/status', {signal:AbortSignal.timeout(requestTimeoutMs)});
        if (statusResponse.ok) {
          const status = await statusResponse.json();
          reason = (key === 'right' ? status.puppet_right : status.puppet)?.error || 'Following stopped. Use Up on both arms, wait for them to stop, then enable this pair again.';
        }
      }
      throw new Error(reason || `Control request failed (${response.status})`);
    }
    return result;
  }
  /** Command. Expire only this channel; peer heartbeats remain live. */
  function release(key) { sessions[key].running = false; clearInterval(transport[key].timer); }
  /** Command. Stop one channel, including cancellation of an in-flight start. */
  async function stopOne(key) {
    const needed = busy(key);
    transport[key].generation++;
    release(key);
    if (needed) { try { await send(key, 'stop'); } catch (failure) { sessions[key].error = String(failure.message); } }
  }
  /** Command. Stop every channel concurrently so a slow peer cannot block another stop. */
  async function stop() { await Promise.all(keys.map(stopOne)); }
  /** Command. Renew a single channel, without overlapping that channel's requests. */
  async function heartbeat(key) {
    const channel = transport[key], session = sessions[key], token = channel.generation;
    if (!session.running || channel.sending) return;
    channel.sending = true;
    try {
      await send(key, 'hold');
    } catch (failure) {
      if (channel.generation !== token) return;
      release(key);
      if (!key.includes('_') || !String(failure.message).includes('No running preset')) session.error = failure.message;
    } finally { channel.sending = false; }
  }
  /** Command. Start a named channel; delayed responses cannot revive cancelled intent. */
  async function start(key, overridePose = false, preset = 'up') {
    const reason = blocked(key);
    if (reason) { dismissed[key] = null; sessions[key].error = reason; return; }
    const channel = transport[key], session = sessions[key], token = ++channel.generation;
    dismissed[key] = null;
    session.pending = true; session.running = true; session.error = '';
    try {
      await send(key, key.includes('_') ? 'start' : 'arm', overridePose, preset);
      if (channel.generation !== token) { await send(key, 'stop'); return; }
      if (key.includes('_')) {
        await heartbeat(key);
        if (session.running && channel.generation === token) channel.timer = setInterval(() => heartbeat(key), heartbeatMs);
      } else session.running = false;
    } catch (failure) { if (channel.generation === token) { session.error = failure.message; release(key); } }
    finally { session.pending = false; }
  }
  /** Command. Remove the server session timer on explicit click; report request failures. @param {string} key Pair. */
  async function unlimited(key) {
    try { await send(key, 'unlimited'); }
    catch (failure) { sessions[key].error = failure.message; }
  }
  /** Command. Reconnect an exited owner; this never enables following. */
  async function reconnect(key) {
    release(key); sessions[key].error = ''; sessions[key].pending = true;
    try { await send(key, 'reconnect'); }
    catch (failure) { sessions[key].error = failure.message; }
    finally { sessions[key].pending = false; }
  }
  /** Query. Return the current undismissed error. @param {string} key Channel. @returns {string} Message or empty. */
  function message(key) { const value = stateFor(key)?.error || sessions[key].error || ''; return dismissed[key] === value ? '' : value; }
  /** Command. Acknowledge this message locally; preserve the recorded controller result. @param {string} key Channel. */
  function dismiss(key) { dismissed[key] = stateFor(key)?.error || sessions[key].error; sessions[key].error = ''; }
  /** Query. Select the pair to retry; a missed Up target does not request another Up move. @param {string} key Channel. @returns {string|null} Pair. */
  function retryPair(key) { return key.includes('_') ? (message(key) === 'Preset did not reach its target' ? key.split('_')[1] : null) : key; }
  /** Command. Request explicit confirmation before retrying the selected pair. @param {string} key Source channel. */
  function askOverride(key) { overrideKey = key; confirmation.showModal(); }
  /** Command. Cancel without sending any movement request. */
  function cancelOverride() { confirmation.close(); overrideKey = null; }
  /** Command. Retry only the confirmed pair, skipping pose preparation for pose-related messages. */
  function confirmOverride() { const key = overrideKey, pair = retryPair(key), skipPose = key.includes('_') || message(key).startsWith('Use Up on '); cancelOverride(); if (pair) start(pair, skipPose); }
  /** Command. Open the robot controls dialog. */
  function open() { dialog.showModal(); }
  /** Command. Hide controls without changing movement or heartbeat timers. */
  function close() { cancelOverride(); dialog.close(); }
  /** Command. Dismiss clicks on the backdrop outside the dialog bounds. */
  function backdrop(event) {
    if (event.target !== dialog) return;
    const bounds = dialog.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom) close();
  }
  onMount(() => {
    /** Command. Stop only bounded preset requests when leaving; puppet sessions belong to the server. */
    function leaving() {
      for (const key of choices.map(choice => choice.role)) {
        const needed = busy(key);
        transport[key].generation++; release(key);
        if (needed && !navigator.sendBeacon(endpoint(key), new Blob([JSON.stringify(body(key,'stop'))], {type:'application/json'}))) console.error(`Stop for ${key} could not be queued; heartbeat expiry remains active`);
      }
    }
    window.addEventListener('pagehide', leaving); window.addEventListener('blur', leaving);
    return () => { leaving(); window.removeEventListener('pagehide', leaving); window.removeEventListener('blur', leaving); };
  });
</script>


<button class="control-launch" onclick={stop}>Stop all robots</button>
<button class="control-launch" class:controls-active={keys.some(busy)} onclick={open}>Robot controls{keys.some(busy) ? ' · ACTIVE' : ''}</button>
<dialog bind:this={dialog} class="control-modal" onclick={backdrop} oncancel={(event) => { event.preventDefault(); close(); }}>
  <header><div><p class="eyebrow">TROSSEN / OPERATOR CONTROL</p><h2>Choose a movement.</h2></div><button class="icon-button" onclick={close} aria-label="Close robot controls">×</button></header>
  <div class="control-state" role="status"><span>Independent arm controls</span><span>{keys.filter(busy).length} in use</span></div>
  {#each ['left', 'right'] as pair}
    {#if stateFor(pair)?.mode !== 'ready'}<p class="notice" role="status">{blocked(pair)}</p>{/if}
  {/each}
  {#if !independent}<p class="notice">Independent controls are prepared but the running controller has not been updated yet.</p>{/if}
  <button class="stop-control" onclick={stop}>STOP MOVEMENT</button>
  {#each ['up', 'rest'] as preset}
  <details class="preset-section" aria-label={preset === 'up' ? 'Arm position presets' : 'Rest presets'}>
    <summary class="section-title"><h3>{preset === 'up' ? 'Up' : 'Rest'}</h3><span>4 arms / 8 seconds <span class="section-chevron" aria-hidden="true">›</span></span></summary>
    <div class="preset-grid">
      {#each choices as choice}
        {@const title = choice.title.replace('up', preset)}
        <div class="arm-preset">
        <button class="preset-card" class:moving={busy(choice.role)} onclick={() => start(choice.role, false, preset)} aria-label={title}>
          <span class="preset-index">{choice.number} / {choice.role.endsWith('left') ? 'LEFT' : 'RIGHT'}</span>
          {#if preset === 'rest'}
          <svg viewBox="0 0 160 150" aria-hidden="true"><path class="preset-guide" d="M25 125H135"/><path class="preset-arm" d="M55 125H105M80 125V98L38 80L91 76L116 90M113 83L120 89L115 97"/><circle cx="80" cy="98" r="5"/><circle cx="38" cy="80" r="5"/><circle cx="91" cy="76" r="4"/></svg>
          {:else}
          <svg viewBox="0 0 160 150" aria-hidden="true"><path class="preset-guide" d="M25 125H135M80 15V120M70 25L80 15L90 25"/><path class="preset-arm" d="M55 125H105M80 125V96L69 63L80 36V21M71 13V21H89V13"/><circle cx="80" cy="96" r="5"/><circle cx="69" cy="63" r="5"/><circle cx="80" cy="36" r="4"/></svg>
          {/if}
          <strong>{title} <span>{preset === 'up' ? '↑' : '↓'}</span></strong><small>{preset === 'up' ? 'Tall pose · aligns pair bases' : 'Saved rest pose · includes base rotation'}</small>
          {#if busy(choice.role)}<progress max="8" value={Math.max(0, 8-(stateFor(choice.role)?.remaining_s ?? 8))} aria-label={`${title} progress`}></progress><small>{stateFor(choice.role)?.mode === 'stopping' ? 'Stopping…' : `${Math.ceil(stateFor(choice.role)?.remaining_s ?? 8)} seconds remaining`}</small>{/if}
        </button>
        {#if busy(choice.role)}<button class="arm-stop" onclick={() => stopOne(choice.role)} aria-label={`Stop ${title}`}>Stop this arm</button>{/if}
        {#if message(choice.role)}<p class="error-banner" role="alert">{message(choice.role)}</p>
          <button onclick={() => dismiss(choice.role)}>Dismiss message</button>
          {#if retryPair(choice.role)}<button onclick={() => askOverride(choice.role)}>Override</button>{/if}
        {/if}
        </div>
      {/each}
    </div>
    <p class="notice">{preset === 'up' ? 'Up sets the north base heading, resets both wrists, and opens the gripper.' : 'Rest returns this arm to your saved shutdown pose, including its base rotation and gripper.'}</p>
  </details>
  {/each}
  <details class="puppet-section" aria-label="Puppet mode">
    <summary class="section-title"><h3>Puppet mode</h3><span>Choose left or right <span class="section-chevron" aria-hidden="true">›</span></span></summary>
    <div class="preset-grid">
      {#each ['left', 'right'] as choice}
        {@const state = choice === 'left' ? leftState : rightState}
        {@const running = sessions[choice].pending || !!state?.enabled}
        <article class="preset-card puppet-card">
          <span class="preset-index">{choice.toUpperCase()} / LEADER → FOLLOWER</span>
          <svg viewBox="0 0 160 150" aria-hidden="true"><path class="preset-guide" d="M12 125H148M69 65H94M86 57L94 65L86 73"/><path class="preset-arm" d="M15 125H55M35 125V96L24 63L35 36V21M26 13V21H44V13M105 125H145M125 125V96L114 63L125 36V21M116 13V21H134V13"/><circle cx="35" cy="96" r="5"/><circle cx="24" cy="63" r="5"/><circle cx="125" cy="96" r="5"/><circle cx="114" cy="63" r="5"/></svg>
          <strong>Move the {choice} arm by hand.</strong>
          <small>Its follower copies all six joints and the gripper. Use Up first, or confirm Override to follow from the current pose.</small>
          <label>Follower maximum speed
            <select aria-label={`${choice} follower maximum speed`} bind:value={speedMultipliers[choice]} disabled={busy(choice)}>
              {#each [1, 2, 3] as factor}<option value={factor}>{factor}×</option>{/each}
            </select>
          </label>
          <div class="switch-row">
            <span>{running ? 'Following' : 'Enable puppet mode'}</span>
            {#if running}<Stopwatch remaining={state?.remaining_s ?? 60} unlimited={!!state?.unlimited} onclick={() => unlimited(choice)} />{/if}
            <button class="switch" role="switch" aria-checked={running} aria-label={`Enable ${choice} puppet mode`} onclick={() => running ? stopOne(choice) : start(choice)}><span></span></button>
          </div>
          {#if running && state?.limited?.length}<div class="limit-notice" role="status">{#each state.limited as limit}<p>{jointNames[limit.joint]}: requested {(limit.requested*(limit.joint === 6 ? 1000 : 180/Math.PI)).toFixed(limit.joint === 6 ? 3 : 1)}{limit.joint === 6 ? ' mm' : '°'}, held at {(limit.bounded*(limit.joint === 6 ? 1000 : 180/Math.PI)).toFixed(limit.joint === 6 ? 3 : 1)}{limit.joint === 6 ? ' mm' : '°'} ({limit.kind}).</p>{/each}</div>{/if}
          {#if message(choice)}<p class="error-banner" role="alert">{message(choice)}</p>
            <button onclick={() => dismiss(choice)}>Dismiss message</button>
            {#if state?.mode === 'ready'}<button onclick={() => askOverride(choice)}>Override</button>{/if}
          {/if}
          {#if state?.can_reconnect}<button class="arm-stop" disabled={sessions[choice].pending} onclick={() => reconnect(choice)}>Reconnect {choice} arms</button>{/if}
        </article>
      {/each}
    </div>
  </details>
  <details class="limit-details"><summary>Movement limits and stopping</summary>
    <p class="notice">Both puppet pairs can follow at once. Up and Rest moves are independent; stop the matching puppet pair before moving either of its arms. Each card stops its own movement. STOP MOVEMENT and Stop all robots stop all channels. Puppet mode keeps running when you switch tabs, close this panel, or leave the page; any dashboard can stop it. Up and Rest stop when their browser heartbeat expires or its page loses focus. Controller checks and server shutdown still stop movement.</p>
    <p class="notice">Click a pair’s stopwatch to remove its 60-second session limit. Puppet mode follows within the configured controller limits. Up resets the wrists and opens the gripper. {presets?.arms?.follower_right?.heading?.startsWith('Align') ? 'It also sets matching base angles for each pair.' : 'The running controller still preserves base heading; Up cannot correct a base mismatch until the controller update is loaded.'}</p>
    <p class="notice">These controls do not detect obstacles. Use the physical power stop if idle cannot be confirmed.</p>
  </details>
</dialog>

<dialog bind:this={confirmation} class="control-modal" oncancel={(event) => { event.preventDefault(); cancelOverride(); }}>
  <h2>Fucking do it anyway?</h2>
  <p>Start {overrideKey ? retryPair(overrideKey) : ''} puppet mode from the current poses? The follower will approach the leader’s position.</p>
  <button onclick={cancelOverride}>No</button>
  <button onclick={confirmOverride}>Yes</button>
</dialog>
