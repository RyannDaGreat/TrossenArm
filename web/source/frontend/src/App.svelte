<script>
  import { onMount } from 'svelte';
  import Camera from './Camera.svelte';
  import Arms from './Arms.svelte';
  import Controls from './Controls.svelte';
  import Recording from './Recording.svelte';
  import HttpsLink from './HttpsLink.svelte';
  let status = $state(null);
  let error = $state('');
  let updated = $state(0);
  let resetting = $state(false);
  let resetError = $state('');
  const resetClient = 'clear-error-header';
  let resetSequence = 0;
  const failedPairs = $derived(['left', 'right'].filter(side =>
    (side === 'left' ? status?.puppet : status?.puppet_right)?.can_reconnect));
  /** Command. Confirm reported faults and request disarmed controller resets. @returns {Promise<void>} @example clearError() // queues reset; does not start following */
  async function clearError() {
    const sides = [...failedPairs];
    const details = sides.map(side => `${side}: ${(side === 'left' ? status.puppet : status.puppet_right).error}`).join('\n\n');
    if (!window.confirm(`Clear controller errors and reconnect? Following will stay off.\n\n${details}`)) return;
    resetting = true; resetError = '';
    try {
      for (const side of sides) {
        const response = await fetch('/api/puppet', { method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ side, action: 'clear_error', client: resetClient, sequence: ++resetSequence }) });
        const result = await response.json();
        if (!response.ok) throw new Error(result.detail || `Reset HTTP ${response.status}`);
      }
    } catch (failure) { resetError = String(failure); console.error(failure); }
    finally { resetting = false; }
  }
  const roles = ['top', 'bottom', 'left', 'right'];
  onMount(() => {
    let active = true;
    let timer;
    /** Command. Fetch one telemetry snapshot; never overlap requests. @returns {Promise<void>} @example poll() // updates status and schedules another read */
    async function poll() {
      try {
        const response = await fetch('/api/status', { cache: 'no-store' });
        if (!response.ok) throw new Error(`Status HTTP ${response.status}`);
        status = await response.json(); updated = Date.now(); error = '';
        window.__observatory.status = $state.snapshot(status);
      } catch (failure) {
        error = String(failure); console.error(failure);
      } finally {
        if (active) timer = setTimeout(poll, 50);
      }
    }
    poll();
    return () => { active = false; clearTimeout(timer); };
  });
</script>

<svelte:head><meta name="description" content="Four live robot cameras and encoder-driven WXAI geometry." /></svelte:head>
<header class="masthead">
  <div><p class="eyebrow">TROSSEN / LAB OBSERVATORY</p><h1>See what the robots see.</h1></div>
  <div class="connection"><button class="control-launch" disabled={resetting || !failedPairs.length} onclick={clearError}>Clear error</button><a class="control-launch" href="/recordings/">Recordings</a><HttpsLink /><Controls state={status?.puppet} rightState={status?.puppet_right} presets={status?.presets} arms={status?.arms} /></div>
</header>
{#if resetError}<p class="error-banner" role="alert">{resetError}</p>{/if}
{#each ['left', 'right'] as side}
  {@const pair = side === 'left' ? status?.puppet : status?.puppet_right}
  {#if pair?.error}<p class="error-banner" role="alert">{side}: {pair.error}</p>{/if}
{/each}
{#if error}<p class="error-banner">{error} · Last update {updated ? new Date(updated).toLocaleTimeString() : 'none'}</p>{/if}
<Recording />
<main>
  <section class="camera-panel" aria-label="Four live cameras">
    <div class="section-title"><h2>01 / Camera array</h2></div>
    <div class="camera-grid">
      {#each roles as role}<Camera {role} stats={status?.cameras?.[role]} />{/each}
    </div>
  </section>
  <Arms arms={status?.arms} />
</main>
