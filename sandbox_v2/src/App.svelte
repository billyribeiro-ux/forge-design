<script lang="ts">
  let ready = $state(true);
</script>

<main class="shell" data-ready={ready}>
  <p class="kicker">FORGE-DESIGN-27B · SANDBOX V2</p>
  <h1>Verification Harness Ready</h1>
  <p class="lead">
    Svelte 5.64.0, Native Modern OKLCH CSS, local variable typography, and Tier-A/B creative runtime
    online.
  </p>
</main>

<style>
  @layer reset, tokens, layout;

  @layer tokens {
    :root {
      --bg: oklch(0.968 0.011 82);
      --ink: oklch(0.18 0.01 60);
      --accent: oklch(0.52 0.16 28);
    }
  }

  @layer reset {
    :global(body) {
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: "Plus Jakarta Sans Variable", sans-serif;
    }
  }

  @layer layout {
    .shell {
      max-width: 100%;
      min-height: 100svh;
      padding: clamp(2rem, 5vw, 5rem);
      display: grid;
      align-content: center;
      gap: 1rem;
      box-sizing: border-box;
    }
    .kicker {
      font-family: "JetBrains Mono Variable", monospace;
      font-size: 0.78rem;
      letter-spacing: 0.12em;
      color: var(--accent);
      margin: 0;
    }
    h1 {
      font-family: "Instrument Serif", serif;
      font-size: clamp(2.75rem, 6vw, 5.25rem);
      line-height: 0.98;
      margin: 0;
      font-weight: 400;
    }
    .lead {
      max-width: 58ch;
      font-size: 1.05rem;
      line-height: 1.6;
      margin: 0;
    }
  }
</style>
