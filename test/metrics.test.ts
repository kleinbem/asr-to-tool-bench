import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { phenomenonKeys, sortSummariesByAsr, type RunSummary } from "#lib/metrics.ts";

const sample: RunSummary[] = [
	{
		model: "Qwen3-4B",
		quant: "IQ3_M",
		backend: "llama-server",
		total_evals: 72,
		clean_tool_acc: 86.7,
		asr_tool_acc: 70.0,
		asr_drop_pct: 16.7,
		clean_overall_acc: 88.9,
		asr_overall_acc: 75.0,
		distractor_fpr: 0.0,
		mean_latency_ms: 420.0,
		by_phenomenon: { homophone_command: { clean_acc: 100, asr_acc: 60 } },
		status_counts: { pass: 59 },
	},
	{
		model: "Qwen3-4B",
		quant: "IQ4_XS",
		backend: "llama-server",
		total_evals: 72,
		clean_tool_acc: 90.0,
		asr_tool_acc: 83.3,
		asr_drop_pct: 6.7,
		clean_overall_acc: 91.7,
		asr_overall_acc: 86.1,
		distractor_fpr: 0.0,
		mean_latency_ms: 390.0,
		by_phenomenon: { homophone_command: { clean_acc: 100, asr_acc: 80 } },
		status_counts: { pass: 64 },
	},
];

describe("metrics", () => {
	it("sorts summaries by ASR tool accuracy descending", () => {
		const sorted = sortSummariesByAsr(sample);
		assert.equal(sorted[0].quant, "IQ4_XS");
		assert.equal(sorted[1].quant, "IQ3_M");
	});

	it("extracts sorted phenomenon keys", () => {
		assert.deepEqual(phenomenonKeys(sample), ["homophone_command"]);
	});
});
