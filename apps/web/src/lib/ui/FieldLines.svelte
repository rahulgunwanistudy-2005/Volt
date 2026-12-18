<script lang="ts">
  // Rows on a hillside, drawn procedurally. Deterministic so screenshots are stable.
  const width = 1440;
  const height = 620;
  function rows() {
    const paths: string[] = [];
    for (let i = 0; i < 46; i++) {
      const base = -40 + i * 15;
      const phase = (i * 37) % 11 / 11 * Math.PI;
      let d = '';
      for (let x = -20; x <= width + 20; x += 24) {
        const hill = Math.sin(x / 520 + 0.6) * 70 + Math.sin(x / 210 + phase) * 8;
        const fan = (x / width) * i * 2.2;
        const y = base + hill + fan;
        d += (x === -20 ? 'M' : 'L') + x.toFixed(0) + ' ' + y.toFixed(1) + ' ';
      }
      paths.push(d);
    }
    return paths;
  }
  const lines = rows();
  let track = '';
  for (let x = 0; x <= width; x += 20) track += (x ? 'L' : 'M') + x + ' ' + (520 - x * 0.18 + Math.sin(x / 140) * 26).toFixed(1) + ' ';
</script>

<svg class="field" viewBox="0 0 {width} {height}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
  <defs>
    <linearGradient id="field-shade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#2a5a3c" />
      <stop offset=".55" stop-color="#1f4a35" />
      <stop offset="1" stop-color="#123128" />
    </linearGradient>
    <radialGradient id="field-light" cx=".72" cy=".2" r=".8">
      <stop offset="0" stop-color="#9fb36f" stop-opacity=".35" />
      <stop offset="1" stop-color="#9fb36f" stop-opacity="0" />
    </radialGradient>
  </defs>
  <rect width={width} height={height} fill="url(#field-shade)" />
  <rect width={width} height={height} fill="url(#field-light)" />
  {#each lines as d, i (i)}
    <path {d} fill="none" stroke={i % 3 ? '#cfe0b0' : '#0d2a20'} stroke-opacity={i % 3 ? 0.11 : 0.35} stroke-width={i % 3 ? 1 : 2.5} />
  {/each}
  <path d={track} fill="none" stroke="#d8cfa8" stroke-opacity=".28" stroke-width="7" stroke-linecap="round" />
</svg>

<style>
  .field { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
</style>
