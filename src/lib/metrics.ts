export interface PhenomenonScore {
	clean_acc: number;
	asr_acc: number;
}

export interface RunSummary {
	model: string;
	quant: string;
	backend: string;
	total_evals: number;
	clean_tool_acc: number;
	asr_tool_acc: number;
	asr_drop_pct: number;
	clean_overall_acc: number;
	asr_overall_acc: number;
	distractor_fpr: number;
	mean_latency_ms: number;
	by_phenomenon: Record<string, PhenomenonScore>;
	status_counts: Record<string, number>;
}

export interface TraceRecord {
	model: string;
	quant: string;
	scenario_id: string;
	modality: "clean" | "asr";
	phenomenon: string;
	prompt: string;
	passed: boolean;
	status: string;
	actual_tool: string | null;
	actual_args: Record<string, unknown> | null;
	detail: string;
	latency_ms: number;
}

export interface BenchmarkData {
	summaries: RunSummary[];
	traces: TraceRecord[];
}

export function sortSummariesByAsr(summaries: readonly RunSummary[]): RunSummary[] {
	return [...summaries].sort((a, b) => {
		if (b.asr_tool_acc !== a.asr_tool_acc) return b.asr_tool_acc - a.asr_tool_acc;
		return a.asr_drop_pct - b.asr_drop_pct;
	});
}

export function phenomenonKeys(summaries: readonly RunSummary[]): string[] {
	const set = new Set<string>();
	for (const s of summaries) {
		for (const k of Object.keys(s.by_phenomenon)) {
			set.add(k);
		}
	}
	return [...set].sort();
}
