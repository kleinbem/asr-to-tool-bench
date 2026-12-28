<script lang="ts">
import { onMount } from "svelte";
import {
	phenomenonKeys,
	sortSummariesByAsr,
	type BenchmarkData,
	type RunSummary,
} from "#lib/metrics.ts";

let data = $state<BenchmarkData>({ summaries: [], traces: [] });
let loadError = $state<string | null>(null);
let selectedModelKey = $state<string>("all");
let selectedPhenomenon = $state<string>("all");
let traceFilter = $state<"failed" | "all">("failed");

onMount(async () => {
	try {
		const res = await fetch("./data/benchmarks.json");
		if (!res.ok) throw new Error(`HTTP ${res.status}`);
		data = (await res.json()) as BenchmarkData;
	} catch (err) {
		loadError = err instanceof Error ? err.message : String(err);
	}
});

const ranked = $derived(sortSummariesByAsr(data.summaries));
const phenomena = $derived(phenomenonKeys(data.summaries));

const modelOptions = $derived(
	ranked.map((s) => ({
		key: `${s.model}::${s.quant}`,
		label: `${s.model} [${s.quant}]`,
		summary: s,
	})),
);

const filteredTraces = $derived(
	data.traces.filter((t) => {
		if (selectedModelKey !== "all" && `${t.model}::${t.quant}` !== selectedModelKey) return false;
		if (selectedPhenomenon !== "all" && t.phenomenon !== selectedPhenomenon) return false;
		if (traceFilter === "failed" && t.passed) return false;
		return true;
	}),
);

function dropBadgeClass(drop: number): string {
	if (drop <= 5) return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
	if (drop <= 15) return "bg-amber-500/15 text-amber-300 border-amber-500/30";
	return "bg-rose-500/15 text-rose-300 border-rose-500/30";
}

function accBarColor(acc: number): string {
	if (acc >= 85) return "bg-emerald-400";
	if (acc >= 65) return "bg-amber-400";
	return "bg-rose-400";
}

function prettyPhenom(p: string): string {
	return p.replaceAll("_", " ");
}
</script>

<svelte:head>
	<title>ASR-to-Tool-Bench — Whisper/ASR Tool-Calling Reliability</title>
</svelte:head>

<main class="mx-auto max-w-7xl px-4 py-8 text-slate-100 sm:px-6 lg:px-8">
	<header class="mb-8 border-b border-slate-800 pb-6">
		<div class="flex flex-wrap items-center justify-between gap-4">
			<div>
				<p class="text-xs font-semibold uppercase tracking-widest text-emerald-400">
					Open Voice-Agent Evaluation Suite
				</p>
				<h1 class="mt-1 text-3xl font-bold tracking-tight text-white">
					ASR-to-Tool-Bench Leaderboard
				</h1>
				<p class="mt-2 max-w-3xl text-sm text-slate-300">
					Measures how much strict JSON/MCP tool-calling accuracy drops when local &amp; quantized LLMs receive
					<span class="font-medium text-emerald-300">noisy Whisper / buzz speech transcripts</span> instead of clean typed text —
					built for <code class="rounded bg-slate-800 px-1.5 py-0.5 text-xs">buzz → goose → mesh-llm</code> on NixOS.
				</p>
			</div>
			<div class="flex flex-wrap gap-2 text-xs">
				<a
					href="https://huggingface.co/datasets/kleinbem/asr-to-tool-bench"
					target="_blank"
					rel="noreferrer"
					class="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-medium text-slate-200 hover:border-emerald-500/60"
				>
					Parquet Dataset
				</a>
				<a
					href="https://github.com/kleinbem/asr-to-tool-bench"
					target="_blank"
					rel="noreferrer"
					class="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-medium text-slate-200 hover:border-emerald-500/60"
				>
					GitHub &amp; CLI
				</a>
				<a
					href="https://huggingface.co/spaces/kleinbem/edge-llm-pareto"
					target="_blank"
					rel="noreferrer"
					class="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 font-medium text-emerald-300 hover:bg-emerald-500/20"
				>
					Edge Quant Pareto
				</a>
			</div>
		</div>
	</header>

	{#if loadError}
		<div class="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200">
			Failed to load benchmark data: {loadError}
		</div>
	{:else if ranked.length === 0}
		<div class="rounded-xl border border-slate-800 bg-slate-900/60 p-6 text-sm text-slate-300">
			No benchmark runs loaded yet. Run <code>asr-to-tool-bench bench-gguf</code> and <code>export</code>.
		</div>
	{:else}
		<section class="mb-10">
			<div class="mb-3 flex items-baseline justify-between">
				<h2 class="text-lg font-semibold text-white">Clean Text vs. ASR Transcript Leaderboard</h2>
				<span class="text-xs text-slate-400">72 paired evaluations per model (30 tool scenarios × 2 + 6 distractors × 2)</span>
			</div>
			<div class="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/60">
				<table class="min-w-full divide-y divide-slate-800 text-left text-sm">
					<thead class="bg-slate-900 text-xs uppercase tracking-wider text-slate-400">
						<tr>
							<th class="px-4 py-3">Model</th>
							<th class="px-4 py-3">Quant</th>
							<th class="px-4 py-3 text-right">Clean Tool %</th>
							<th class="px-4 py-3 text-right">ASR Tool %</th>
							<th class="px-4 py-3 text-right">ASR Drop</th>
							<th class="px-4 py-3 text-right">Distractor FPR</th>
							<th class="px-4 py-3 text-right">Mean Latency</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-slate-800/80">
						{#each ranked as row (row.model + "::" + row.quant)}
							<tr class="hover:bg-slate-800/40">
								<td class="px-4 py-3 font-medium text-white">{row.model}</td>
								<td class="px-4 py-3">
									<span class="rounded bg-slate-800 px-2 py-0.5 font-mono text-xs text-slate-200">
										{row.quant}
									</span>
								</td>
								<td class="px-4 py-3 text-right font-mono">{row.clean_tool_acc.toFixed(1)}%</td>
								<td class="px-4 py-3 text-right font-mono font-semibold text-emerald-300">
									{row.asr_tool_acc.toFixed(1)}%
								</td>
								<td class="px-4 py-3 text-right">
									<span class={`inline-block rounded-full border px-2 py-0.5 font-mono text-xs ${dropBadgeClass(row.asr_drop_pct)}`}>
										{row.asr_drop_pct >= 0 ? "-" : "+"}{Math.abs(row.asr_drop_pct).toFixed(1)}%
									</span>
								</td>
								<td class="px-4 py-3 text-right font-mono text-slate-300">{row.distractor_fpr.toFixed(1)}%</td>
								<td class="px-4 py-3 text-right font-mono text-slate-400">{row.mean_latency_ms.toFixed(0)} ms</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		</section>

		<section class="mb-10">
			<h2 class="mb-3 text-lg font-semibold text-white">ASR Error Phenomenon Breakdown</h2>
			<div class="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
				{#each ranked as row (row.model + "::" + row.quant)}
					<div class="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
						<div class="mb-3 flex items-center justify-between">
							<div>
								<div class="text-sm font-semibold text-white">{row.model}</div>
								<div class="font-mono text-xs text-slate-400">{row.quant}</div>
							</div>
							<div class="text-right font-mono text-xs text-emerald-300">
								ASR {row.asr_tool_acc.toFixed(1)}%
							</div>
						</div>
						<div class="space-y-2">
							{#each phenomena as ph (ph)}
								{const score = $derived(row.by_phenomenon[ph])}
								{#if score}
									<div>
										<div class="mb-1 flex justify-between text-xs text-slate-300">
											<span class="capitalize">{prettyPhenom(ph)}</span>
											<span class="font-mono text-slate-400">
												{score.clean_acc.toFixed(0)}% → <strong class="text-slate-100">{score.asr_acc.toFixed(0)}%</strong>
											</span>
										</div>
										<div class="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
											<div class={`h-full ${accBarColor(score.asr_acc)}`} style={`width: ${score.asr_acc}%`}></div>
										</div>
									</div>
								{/if}
							{/each}
						</div>
					</div>
				{/each}
			</div>
		</section>

		<section class="mb-10">
			<div class="mb-4 flex flex-wrap items-center justify-between gap-3">
				<h2 class="text-lg font-semibold text-white">
					Trace Explorer <span class="text-xs font-normal text-slate-400">({filteredTraces.length} shown)</span>
				</h2>
				<div class="flex flex-wrap gap-2 text-xs">
					<select
						bind:value={selectedModelKey}
						aria-label="Filter by model"
						class="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-200"
					>
						<option value="all">All models &amp; quants</option>
						{#each modelOptions as opt (opt.key)}
							<option value={opt.key}>{opt.label}</option>
						{/each}
					</select>
					<select
						bind:value={selectedPhenomenon}
						aria-label="Filter by phenomenon"
						class="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-200"
					>
						<option value="all">All phenomena</option>
						{#each phenomena as ph (ph)}
							<option value={ph}>{prettyPhenom(ph)}</option>
						{/each}
					</select>
					<select
						bind:value={traceFilter}
						aria-label="Filter by verdict"
						class="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-200"
					>
						<option value="failed">Failures only</option>
						<option value="all">All ASR traces</option>
					</select>
				</div>
			</div>

			<div class="space-y-3">
				{#each filteredTraces.slice(0, 40) as tr, idx (`${tr.model}-${tr.quant}-${tr.scenario_id}-${tr.modality}-${idx}`)}
					<div class="rounded-xl border border-slate-800 bg-slate-900/50 p-4 text-xs">
						<div class="mb-2 flex flex-wrap items-center justify-between gap-2">
							<div class="flex flex-wrap items-center gap-2">
								<span class={`rounded px-2 py-0.5 font-mono font-semibold ${tr.passed ? "bg-emerald-500/15 text-emerald-300" : "bg-rose-500/15 text-rose-300"}`}>
									{tr.status}
								</span>
								<span class="font-semibold text-white">{tr.model} [{tr.quant}]</span>
								<span class="rounded bg-slate-800 px-2 py-0.5 text-slate-300">{tr.modality}</span>
								<span class="text-slate-400">{prettyPhenom(tr.phenomenon)} · {tr.scenario_id}</span>
							</div>
							<span class="font-mono text-slate-400">{tr.latency_ms.toFixed(0)} ms</span>
						</div>
						<p class="mb-2 text-sm text-slate-200">"{tr.prompt}"</p>
						<div class="flex flex-wrap items-center justify-between gap-2 text-slate-400">
							<span>
								Tool: <code class="text-slate-200">{tr.actual_tool ?? "none"}</code>
								{#if tr.actual_args}
									· Args: <code class="text-slate-200">{JSON.stringify(tr.actual_args)}</code>
								{/if}
							</span>
							<span class="text-slate-300">{tr.detail}</span>
						</div>
					</div>
				{/each}
			</div>
		</section>
	{/if}

	<section class="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
		<h2 class="text-sm font-semibold uppercase tracking-wider text-emerald-400">
			Run on Your Own Model (mesh-llm / llama-server / ollama / OpenAI)
		</h2>
		<pre class="mt-3 overflow-x-auto rounded-lg bg-slate-950 p-4 font-mono text-xs text-slate-200">nix run github:kleinbem/asr-to-tool-bench -- run \
  --base-url http://127.0.0.1:8080/v1 \
  --model Qwen3-4B-IQ4_XS</pre>
	</section>
</main>
