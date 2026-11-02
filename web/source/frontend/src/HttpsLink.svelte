<script>
  const encrypted = window.location.protocol === 'https:';
  const target = new URL(window.location.href);
  target.protocol = 'https:';
  target.port = '';
</script>

{#if encrypted}
  <span class="https-state" aria-label="Using HTTPS">HTTPS ✓</span>
{:else}
  <a class="https-entry" href={target.href}>Enter HTTPS</a>
{/if}

<style>
  :global(:root) { --https-white: #fff; }
  .https-entry, .https-state { display: inline-block; padding: var(--space-sm) var(--space-md); border: var(--border) solid var(--green); font-size: var(--body); text-align: center; text-decoration: none; }
  .https-entry { background: var(--green); color: var(--https-white); }
  .https-state { background: var(--https-white); color: var(--green); }
</style>
