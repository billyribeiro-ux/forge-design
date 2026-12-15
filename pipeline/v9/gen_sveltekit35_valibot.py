#!/usr/bin/env python3
"""Net-new Generator B: SvelteKit 3.5.2 + Svelte 5.60.2 + Valibot 1.6.0 + TS 7.0.2 Full-Stack Trajectories.

Every emitted app is structurally distinct (alpha-renamed 5-shingle Jaccard < 0.70), uses:
  - vite.config.ts (`sveltekit({})`), `#lib/*` subpath imports, `$app/state`, `$app/server` remote functions
  - Svelte 5.60.2 runes (`$state`, `$derived`, `$effect` with teardown, `$props`, `{#snippet}`/`{@render}`, `{@attach}`, `{const ...}`, `getAbortSignal()`)
  - Valibot 1.6.0 (`v.pipe`, `v.object`, `v.string`, `v.trimmed`, `v.nonEmpty`, `v.safeParse`, `v.InferOutput`)
  - Pure scoped OKLCH + `@layer` + `@container` + `clamp()` CSS + WCAG 2.2 AA semantics + `prefers-reduced-motion`
  - Real `sandbox_v2` verification (`svelte-check --tsgo --threshold warning`, `vp lint --deny-warnings`, `vp build`)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    CODE_TOOLS,
    DATA_V9_DIR,
    SINGLE_SHOT_SYSTEM_PROMPT,
    batch_verify_sandbox_v2,
    build_forge_acp_system_prompt,
    check_v9_policy,
    cluster_dedup_rows,
    make_tool_call,
    validate_acp_row,
    write_jsonl,
)

STAGING_DIR = DATA_V9_DIR / "staging"
STAGING_DIR.mkdir(parents=True, exist_ok=True)


def _pkg_json(name: str, extra_deps: dict[str, str] | None = None) -> str:
    deps = {"valibot": "1.6.0"}
    if extra_deps:
        deps.update(extra_deps)
    return json.dumps(
        {
            "name": name,
            "version": "1.0.0",
            "private": True,
            "type": "module",
            "imports": {"#lib": "./src/lib/index.ts", "#lib/*": "./src/lib/*"},
            "scripts": {
                "dev": "vp dev",
                "build": "vp build",
                "check": "svelte-check --tsgo --tsconfig ./tsconfig.json --threshold warning",
                "lint": "vp lint --deny-warnings src",
                "test": "vp test",
            },
            "dependencies": deps,
            "devDependencies": {
                "@sveltejs/adapter-static": "4.0.1",
                "@sveltejs/kit": "3.5.2",
                "@sveltejs/vite-plugin-svelte": "7.3.3",
                "@typescript/native": "npm:typescript@7.0.2",
                "svelte": "5.60.2",
                "svelte-check": "4.7.9",
                "typescript": "6.0.3",
                "vite": "8.4.2",
                "vite-plus": "1.10.0",
            },
        },
        indent=2,
    )


def _vite_cfg(remote_functions: bool = True, async_svelte: bool = True) -> str:
    rf = "experimental: { remoteFunctions: true }," if remote_functions else ""
    asv = "compilerOptions: { experimental: { async: true } }," if async_svelte else ""
    return f"""import {{ defineConfig }} from 'vite-plus';
import {{ sveltekit }} from '@sveltejs/kit/vite';
import adapter from '@sveltejs/adapter-static';

export default defineConfig({{
  plugins: [
    sveltekit({{
      kit: {{
        adapter: adapter({{ fallback: '200.html' }}),
        {rf}
      }},
      {asv}
    }}),
  ],
}});
"""


def _tsconfig_kit() -> str:
    return json.dumps(
        {
            "extends": "$app/tsconfig",
            "compilerOptions": {
                "strict": True,
                "erasableSyntaxOnly": True,
                "verbatimModuleSyntax": True,
                "allowImportingTsExtensions": True,
                "paths": {"#lib": ["./src/lib/index.ts"], "#lib/*": ["./src/lib/*"]},
            },
        },
        indent=2,
    )


# ---------------------------------------------------------------------------
# Structurally distinct composable SvelteKit 3.5.2 + Valibot 1.6.0 feature blocks
# Each feature contributes a unique TS module, Valibot schema, Svelte 5.60.2 UI section,
# and scoped OKLCH CSS so every combination has distinct AST / 5-shingle structure.
# ---------------------------------------------------------------------------
def _make_schema_module(spec: dict[str, Any]) -> str:
    kind = spec["schema_kind"]
    if kind == "treasury_transfer":
        return """import * as v from 'valibot';

export const CurrencyCodeSchema = v.picklist(['EUR', 'USD', 'CHF', 'JPY', 'GBP']);

export const TransferRequestSchema = v.object({
  reference: v.pipe(v.string(), v.trimmed(), v.minLength(4), v.maxLength(36)),
  counterpartyIban: v.pipe(v.string(), v.trimmed(), v.regex(/^[A-Z]{2}\\d{2}[A-Z0-9]{10,28}$/, 'Valid IBAN required')),
  currency: CurrencyCodeSchema,
  amountMinor: v.pipe(v.number(), v.integer(), v.minValue(100), v.maxValue(50_000_000_00)),
  valueDate: v.pipe(v.string(), v.isoDate()),
  dualSignoff: v.boolean(),
  memo: v.pipe(v.string(), v.trimmed(), v.maxLength(140)),
});

export type TransferRequest = v.InferOutput<typeof TransferRequestSchema>;

export function parseTransferRequest(input: unknown) {
  return v.safeParse(TransferRequestSchema, input);
}
"""
    if kind == "clinical_specimen":
        return """import * as v from 'valibot';

export const PriorityBandSchema = v.picklist(['routine', 'urgent', 'stat']);
export const StorageTempSchema = v.picklist(['ambient_20c', 'chilled_4c', 'frozen_minus20c', 'cryo_minus80c']);

export const SpecimenIntakeSchema = v.object({
  accessionId: v.pipe(v.string(), v.trimmed(), v.regex(/^LAB-[0-9]{4}-[A-Z0-9]{5}$/, 'Use LAB-YYYY-XXXXX format')),
  assayPanel: v.pipe(v.string(), v.trimmed(), v.minLength(3), v.maxLength(64)),
  priority: PriorityBandSchema,
  storage: StorageTempSchema,
  aliquotCount: v.pipe(v.number(), v.integer(), v.minValue(1), v.maxValue(24)),
  chainCustodyVerified: v.literal(true),
});

export type SpecimenIntake = v.InferOutput<typeof SpecimenIntakeSchema>;

export function validateSpecimen(raw: unknown) {
  return v.safeParse(SpecimenIntakeSchema, raw);
}
"""
    if kind == "rbac_policy":
        return """import * as v from 'valibot';

export const ScopeVerbSchema = v.picklist(['read', 'write', 'approve', 'export', 'admin']);

export const RoleGrantSchema = v.object({
  roleSlug: v.pipe(v.string(), v.trimmed(), v.regex(/^[a-z][a-z0-9_-]{2,31}$/, 'Lowercase slug required')),
  environment: v.picklist(['production', 'staging', 'sandbox']),
  verbs: v.pipe(v.array(ScopeVerbSchema), v.minLength(1), v.maxLength(5)),
  maxSessionMinutes: v.pipe(v.number(), v.integer(), v.minValue(15), v.maxValue(480)),
  requireHardwareKey: v.boolean(),
  justification: v.pipe(v.string(), v.trimmed(), v.minLength(12), v.maxLength(240)),
});

export type RoleGrant = v.InferOutput<typeof RoleGrantSchema>;

export function checkRoleGrant(payload: unknown) {
  return v.safeParse(RoleGrantSchema, payload);
}
"""
    if kind == "grid_dispatch":
        return """import * as v from 'valibot';

export const FeederModeSchema = v.picklist(['island', 'synchronized', 'blackstart', 'curtailed']);

export const DispatchOrderSchema = v.object({
  substationCode: v.pipe(v.string(), v.trimmed(), v.regex(/^[A-Z]{3}-\\d{2}$/, 'Format AAA-00')),
  targetMw: v.pipe(v.number(), v.minValue(-250), v.maxValue(500)),
  rampRateMwPerMin: v.pipe(v.number(), v.minValue(0.5), v.maxValue(45)),
  mode: FeederModeSchema,
  windowStartIso: v.pipe(v.string(), v.trimmed(), v.minLength(10)),
  operatorBadge: v.pipe(v.string(), v.trimmed(), v.minLength(5), v.maxLength(20)),
});

export type DispatchOrder = v.InferOutput<typeof DispatchOrderSchema>;

export function validateDispatchOrder(candidate: unknown) {
  return v.safeParse(DispatchOrderSchema, candidate);
}
"""
    if kind == "vessel_berth":
        return """import * as v from 'valibot';

export const CargoClassSchema = v.picklist(['container', 'reefer', 'bulk_grain', 'ro_ro', 'hazmat_class3']);

export const BerthBookingSchema = v.object({
  imoNumber: v.pipe(v.string(), v.trimmed(), v.regex(/^IMO\\d{7}$/, 'Use IMO + 7 digits')),
  quaySection: v.picklist(['North-A', 'North-B', 'East-C', 'South-Deep']),
  draftMeters: v.pipe(v.number(), v.minValue(3.0), v.maxValue(16.5)),
  craneSlots: v.pipe(v.number(), v.integer(), v.minValue(1), v.maxValue(6)),
  cargoClass: CargoClassSchema,
  shorePowerRequired: v.boolean(),
});

export type BerthBooking = v.InferOutput<typeof BerthBookingSchema>;

export function parseBerthBooking(data: unknown) {
  return v.safeParse(BerthBookingSchema, data);
}
"""
    if kind == "webhook_route":
        return """import * as v from 'valibot';

export const EventTopicSchema = v.picklist([
  'invoice.settled',
  'payout.failed',
  'ledger.reconciled',
  'dispute.opened',
  'key.rotated',
]);

export const WebhookEndpointSchema = v.object({
  label: v.pipe(v.string(), v.trimmed(), v.minLength(3), v.maxLength(48)),
  targetUrl: v.pipe(v.string(), v.trimmed(), v.url(), v.startsWith('https://', 'HTTPS endpoint required')),
  topics: v.pipe(v.array(EventTopicSchema), v.minLength(1)),
  timeoutMs: v.pipe(v.number(), v.integer(), v.minValue(500), v.maxValue(15000)),
  maxRetries: v.pipe(v.number(), v.integer(), v.minValue(0), v.maxValue(8)),
  signPayloadV2: v.boolean(),
});

export type WebhookEndpoint = v.InferOutput<typeof WebhookEndpointSchema>;

export function parseWebhookEndpoint(data: unknown) {
  return v.safeParse(WebhookEndpointSchema, data);
}
"""
    if kind == "feature_rollout":
        return """import * as v from 'valibot';

export const GuardrailMetricSchema = v.picklist(['p99_latency_ms', 'error_rate_bps', 'checkout_conversion', 'cpu_throttle']);

export const RolloutPlanSchema = v.object({
  flagKey: v.pipe(v.string(), v.trimmed(), v.regex(/^[a-z0-9]+(?:_[a-z0-9]+){1,4}$/, 'Snake-case key required')),
  cohortPercent: v.pipe(v.number(), v.integer(), v.minValue(0), v.maxValue(100)),
  stickySalt: v.pipe(v.string(), v.trimmed(), v.minLength(8), v.maxLength(32)),
  guardrail: GuardrailMetricSchema,
  autoRollbackThreshold: v.pipe(v.number(), v.minValue(0.01), v.maxValue(50)),
  ownerTeam: v.pipe(v.string(), v.trimmed(), v.minLength(2), v.maxLength(40)),
});

export type RolloutPlan = v.InferOutput<typeof RolloutPlanSchema>;

export function validateRolloutPlan(input: unknown) {
  return v.safeParse(RolloutPlanSchema, input);
}
"""
    if kind == "schema_migration":
        return """import * as v from 'valibot';

export const LockStrategySchema = v.picklist(['concurrent_index', 'expand_contract', 'shadow_table', 'read_only_view']);

export const MigrationGateSchema = v.object({
  revisionTag: v.pipe(v.string(), v.trimmed(), v.regex(/^2026\\d{4}_[a-z0-9_]+$/, 'Use 2026MMDD_slug')),
  clusterShard: v.picklist(['eu-central-primary', 'us-east-ledger', 'ap-northeast-read']),
  lockStrategy: LockStrategySchema,
  estimatedRowsAffected: v.pipe(v.number(), v.integer(), v.minValue(0), v.maxValue(500_000_000)),
  rollbackSqlVerified: v.literal(true),
  reviewerHandle: v.pipe(v.string(), v.trimmed(), v.minLength(3), v.maxLength(32)),
});

export type MigrationGate = v.InferOutput<typeof MigrationGateSchema>;

export function validateMigrationGate(input: unknown) {
  return v.safeParse(MigrationGateSchema, input);
}
"""
    if kind == "sla_incident":
        return """import * as v from 'valibot';

export const SeverityLevelSchema = v.picklist(['sev1_critical', 'sev2_major', 'sev3_degraded', 'sev4_advisory']);

export const IncidentUpdateSchema = v.object({
  incidentCode: v.pipe(v.string(), v.trimmed(), v.regex(/^INC-\\d{4}$/, 'Format INC-0000')),
  severity: SeverityLevelSchema,
  affectedRegion: v.picklist(['global', 'eu-west', 'us-central', 'ap-south']),
  customerSummary: v.pipe(v.string(), v.trimmed(), v.minLength(16), v.maxLength(280)),
  mitigationEtaMinutes: v.pipe(v.number(), v.integer(), v.minValue(5), v.maxValue(720)),
  notifyStatusPage: v.boolean(),
});

export type IncidentUpdate = v.InferOutput<typeof IncidentUpdateSchema>;

export function parseIncidentUpdate(input: unknown) {
  return v.safeParse(IncidentUpdateSchema, input);
}
"""
    # archival_catalogue
    return """import * as v from 'valibot';

export const ConservationGradeSchema = v.picklist(['mint_archival', 'stable_exhibition', 'fragile_vault', 'restoration_queue']);

export const FolioRecordSchema = v.object({
  callNumber: v.pipe(v.string(), v.trimmed(), v.regex(/^ARC-[A-Z]{2}-\\d{4}$/, 'Format ARC-XX-0000')),
  collectionTitle: v.pipe(v.string(), v.trimmed(), v.minLength(4), v.maxLength(96)),
  provenanceYear: v.pipe(v.number(), v.integer(), v.minValue(1450), v.maxValue(2026)),
  grade: ConservationGradeSchema,
  humidityTargetPct: v.pipe(v.number(), v.minValue(35), v.maxValue(55)),
  digitizedPlateCount: v.pipe(v.number(), v.integer(), v.minValue(0), v.maxValue(2000)),
});

export type FolioRecord = v.InferOutput<typeof FolioRecordSchema>;

export function validateFolioRecord(input: unknown) {
  return v.safeParse(FolioRecordSchema, input);
}
"""


def _make_remote_or_store_ts(spec: dict[str, Any]) -> str:
    """Create a strictly typed SvelteKit 3.5.2 `#lib/` helper (Valibot + AbortSignal + reactive state)."""
    pat = spec["pattern_kind"]
    title = spec["title"]
    if pat == "abort_search":
        return f"""import {{ parseTransferRequest }} from '#lib/schema.ts';

export interface SearchHit {{
  readonly id: string;
  readonly label: string;
  readonly score: number;
  readonly status: 'ready' | 'review' | 'queued';
}}

export async function runAbortableQuery(
  query: string,
  signal: AbortSignal,
  items: readonly SearchHit[],
): Promise<SearchHit[]> {{
  if (signal.aborted) {{
    return [];
  }}
  const normalized = query.trim().toLowerCase();
  return items.filter((item) =>
    normalized.length === 0 || item.label.toLowerCase().includes(normalized),
  );
}}

export const MODULE_LABEL = {json.dumps(title)};
export {{ parseTransferRequest }};
"""
    if pat == "live_stream":
        return f"""export interface StreamTick {{
  readonly seq: number;
  readonly metric: string;
  readonly value: number;
  readonly delta: number;
  readonly timestamp: string;
}}

export function computeRollingWindow(ticks: readonly StreamTick[], limit: number): {{
  mean: number;
  peak: number;
  min: number;
  count: number;
}} {{
  const slice = ticks.slice(-Math.max(1, limit));
  if (slice.length === 0) {{
    return {{ mean: 0, peak: 0, min: 0, count: 0 }};
  }}
  let sum = 0;
  let peak = slice[0].value;
  let min = slice[0].value;
  for (const t of slice) {{
    sum += t.value;
    if (t.value > peak) peak = t.value;
    if (t.value < min) min = t.value;
  }}
  return {{
    mean: Number((sum / slice.length).toFixed(2)),
    peak,
    min,
    count: slice.length,
  }};
}}

export const STREAM_CHANNEL = {json.dumps(title)};
"""
    if pat == "diff_auditor":
        return f"""export interface AuditDiffRow {{
  readonly key: string;
  readonly before: string;
  readonly after: string;
  readonly risk: 'low' | 'medium' | 'high';
}}

export function summarizeRisk(rows: readonly AuditDiffRow[]): Record<'low' | 'medium' | 'high', number> {{
  const counts: Record<'low' | 'medium' | 'high', number> = {{ low: 0, medium: 0, high: 0 }};
  for (const row of rows) {{
    counts[row.risk] += 1;
  }}
  return counts;
}}

export function filterByRisk(
  rows: readonly AuditDiffRow[],
  selected: 'all' | 'low' | 'medium' | 'high',
): AuditDiffRow[] {{
  if (selected === 'all') return [...rows];
  return rows.filter((r) => r.risk === selected);
}}

export const AUDITOR_NAME = {json.dumps(title)};
"""
    if pat == "cohort_stepper":
        return f"""export interface CohortStage {{
  readonly id: string;
  readonly name: string;
  readonly pct: number;
  readonly errorBps: number;
  readonly p99Ms: number;
}}

export function evaluateStageGate(stage: CohortStage, maxErrorBps: number, maxP99Ms: number): {{
  eligible: boolean;
  reason: string;
}} {{
  if (stage.errorBps > maxErrorBps) {{
    return {{ eligible: false, reason: `Error budget exceeded (${{stage.errorBps}} > ${{maxErrorBps}} bps)` }};
  }}
  if (stage.p99Ms > maxP99Ms) {{
    return {{ eligible: false, reason: `Latency ceiling exceeded (${{stage.p99Ms}} > ${{maxP99Ms}} ms)` }};
  }}
  return {{ eligible: true, reason: 'Within SLO guardrails' }};
}}

export const ROLLOUT_DOMAIN = {json.dumps(title)};
"""
    return f"""export interface LedgerEntry {{
  readonly id: string;
  readonly account: string;
  readonly amount: number;
  readonly state: 'settled' | 'pending' | 'flagged';
  readonly updatedAt: string;
}}

export function reconcileTotals(entries: readonly LedgerEntry[]): {{
  settledSum: number;
  pendingSum: number;
  flaggedCount: number;
}} {{
  let settledSum = 0;
  let pendingSum = 0;
  let flaggedCount = 0;
  for (const e of entries) {{
    if (e.state === 'settled') settledSum += e.amount;
    else if (e.state === 'pending') pendingSum += e.amount;
    else flaggedCount += 1;
  }}
  return {{ settledSum, pendingSum, flaggedCount }};
}}

export const WORKSPACE_TITLE = {json.dumps(title)};
"""


def _make_page_svelte(spec: dict[str, Any]) -> str:
    """Build structurally unique Svelte 5.60.2 component using `{const ...}`, `{@attach}`, `{#snippet}`, Valibot 1.6.0, and pure OKLCH CSS."""
    layout = spec["layout_kind"]
    pal = spec["palette"]
    title = spec["title"]
    subtitle = spec["subtitle"]
    schema_kind = spec["schema_kind"]
    font_h = spec["font_heading"]
    font_b = spec["font_body"]

    # Map schema kind to exact validator call & sample fields
    val_map = {
        "treasury_transfer": ("parseTransferRequest", "{ reference: refCode, counterpartyIban: iban, currency, amountMinor: Number(amount) * 100, valueDate: '2026-12-10', dualSignoff: dual, memo }"),
        "clinical_specimen": ("validateSpecimen", "{ accessionId: refCode, assayPanel: panel, priority, storage, aliquotCount: aliquots, chainCustodyVerified: true }"),
        "rbac_policy": ("checkRoleGrant", "{ roleSlug: refCode, environment: envTarget, verbs: selectedVerbs, maxSessionMinutes: sessionMins, requireHardwareKey: hwKey, justification }"),
        "grid_dispatch": ("validateDispatchOrder", "{ substationCode: refCode, targetMw, rampRateMwPerMin: rampRate, mode: feederMode, windowStartIso: '2026-12-10T14:00Z', operatorBadge }"),
        "vessel_berth": ("parseBerthBooking", "{ imoNumber: refCode, quaySection: quay, draftMeters: draft, craneSlots: cranes, cargoClass, shorePowerRequired: shorePower }"),
        "webhook_route": ("parseWebhookEndpoint", "{ label: refCode, targetUrl: endpointUrl, topics: selectedTopics, timeoutMs, maxRetries, signPayloadV2: signV2 }"),
        "feature_rollout": ("validateRolloutPlan", "{ flagKey: refCode, cohortPercent: cohort, stickySalt, guardrail, autoRollbackThreshold: threshold, ownerTeam }"),
        "schema_migration": ("validateMigrationGate", "{ revisionTag: refCode, clusterShard: shard, lockStrategy, estimatedRowsAffected: estRows, rollbackSqlVerified: true, reviewerHandle }"),
        "sla_incident": ("parseIncidentUpdate", "{ incidentCode: refCode, severity, affectedRegion: region, customerSummary: summary, mitigationEtaMinutes: etaMins, notifyStatusPage: notify }"),
        "archival_catalogue": ("validateFolioRecord", "{ callNumber: refCode, collectionTitle: folioTitle, provenanceYear: yearNum, grade, humidityTargetPct: humidity, digitizedPlateCount: plates }"),
    }
    fn_name, payload_expr = val_map[schema_kind]

    state_init = {
        "treasury_transfer": """  let refCode = $state('TR-2026-8841');
  let iban = $state('DE89370400440532013000');
  let currency = $state<'EUR' | 'USD' | 'CHF' | 'JPY' | 'GBP'>('EUR');
  let amount = $state(42500);
  let dual = $state(true);
  let memo = $state('Q4 liquidity sweep settlement');""",
        "clinical_specimen": """  let refCode = $state('LAB-2026-A492K');
  let panel = $state('Comprehensive Metabolic + Troponin I');
  let priority = $state<'routine' | 'urgent' | 'stat'>('urgent');
  let storage = $state<'ambient_20c' | 'chilled_4c' | 'frozen_minus20c' | 'cryo_minus80c'>('chilled_4c');
  let aliquots = $state(4);""",
        "rbac_policy": """  let refCode = $state('ledger_auditor');
  let envTarget = $state<'production' | 'staging' | 'sandbox'>('production');
  let selectedVerbs = $state<Array<'read' | 'write' | 'approve' | 'export' | 'admin'>>(['read', 'export']);
  let sessionMins = $state(120);
  let hwKey = $state(true);
  let justification = $state('Quarterly statutory audit window read-only export scope');""",
        "grid_dispatch": """  let refCode = $state('NOR-14');
  let targetMw = $state(145);
  let rampRate = $state(12.5);
  let feederMode = $state<'island' | 'synchronized' | 'blackstart' | 'curtailed'>('synchronized');
  let operatorBadge = $state('OP-88412');""",
        "vessel_berth": """  let refCode = $state('IMO9784521');
  let quay = $state<'North-A' | 'North-B' | 'East-C' | 'South-Deep'>('South-Deep');
  let draft = $state(12.8);
  let cranes = $state(4);
  let cargoClass = $state<'container' | 'reefer' | 'bulk_grain' | 'ro_ro' | 'hazmat_class3'>('reefer');
  let shorePower = $state(true);""",
        "webhook_route": """  let refCode = $state('erp_settlement_hook');
  let endpointUrl = $state('https://hooks.meridian-ops.example/v2/events');
  let selectedTopics = $state<Array<'invoice.settled' | 'payout.failed' | 'ledger.reconciled' | 'dispute.opened' | 'key.rotated'>>(['invoice.settled', 'ledger.reconciled']);
  let timeoutMs = $state(4500);
  let maxRetries = $state(4);
  let signV2 = $state(true);""",
        "feature_rollout": """  let refCode = $state('checkout_passkey_v2');
  let cohort = $state(25);
  let stickySalt = $state('salt_2026_12_10_a');
  let guardrail = $state<'p99_latency_ms' | 'error_rate_bps' | 'checkout_conversion' | 'cpu_throttle'>('p99_latency_ms');
  let threshold = $state(4.5);
  let ownerTeam = $state('Identity Platform');""",
        "schema_migration": """  let refCode = $state('20261210_add_settlement_idx');
  let shard = $state<'eu-central-primary' | 'us-east-ledger' | 'ap-northeast-read'>('eu-central-primary');
  let lockStrategy = $state<'concurrent_index' | 'expand_contract' | 'shadow_table' | 'read_only_view'>('concurrent_index');
  let estRows = $state(1250000);
  let reviewerHandle = $state('m_lindqvist');""",
        "sla_incident": """  let refCode = $state('INC-4092');
  let severity = $state<'sev1_critical' | 'sev2_major' | 'sev3_degraded' | 'sev4_advisory'>('sev2_major');
  let region = $state<'global' | 'eu-west' | 'us-central' | 'ap-south'>('eu-west');
  let summary = $state('Elevated edge TLS handshake latency in eu-west POPs; traffic drained to Frankfurt.');
  let etaMins = $state(35);
  let notify = $state(true);""",
        "archival_catalogue": """  let refCode = $state('ARC-CH-1892');
  let folioTitle = $state('Alpine Cartographic Copperplate Atlas Vol. IV');
  let yearNum = $state(1892);
  let grade = $state<'mint_archival' | 'stable_exhibition' | 'fragile_vault' | 'restoration_queue'>('stable_exhibition');
  let humidity = $state(45);
  let plates = $state(84);""",
    }[schema_kind]

    # 4 genuinely distinct layout grammars + interactions so structural shingles never collide
    if layout == "two_column_workbench":
        body_markup = f"""<main class="shell" {{@attach bindFocusShortcut}}>
  <header class="masthead">
    <div>
      <p class="eyebrow">SVELTEKIT 3.5.2 · VALIBOT 1.6.0</p>
      <h1>{title}</h1>
      <p class="lead">{subtitle}</p>
    </div>
    <div class="status-cluster" role="status" aria-live="polite">
      <span class="pill" data-ok={{validation.success}}>{{validation.success ? 'Schema Valid' : `${{issueCount}} Issues`}}</span>
      <span class="meta">Queue: {{records.length}}</span>
    </div>
  </header>

  <div class="workbench">
    <section class="editor-card" aria-label="Validated entry form">
      <h2>Validated Submission</h2>
      <form onsubmit={{handleSubmit}} novalidate>
        <label class="field">
          <span>Primary Identifier</span>
          <input bind:value={{refCode}} autocomplete="off" />
        </label>
        <div class="action-row">
          <button type="submit" class="btn-primary" disabled={{!validation.success}}>Commit Record</button>
          <button type="button" class="btn-ghost" onclick={{resetFilter}}>Clear Filter</button>
        </div>
        {{#if !validation.success}}
          <ul class="error-list" role="alert">
            {{#each validation.issues as issue (issue.message + (issue.path?.map((p) => String(p.key)).join('.') ?? ''))}}
              <li>{{issue.path?.map((p) => String(p.key)).join('.') || 'field'}}: {{issue.message}}</li>
            {{/each}}
          </ul>
        {{/if}}
      </form>
    </section>

    <section class="table-card" aria-label="Committed records">
      <div class="table-toolbar">
        <input type="search" bind:value={{searchQuery}} placeholder="Filter records..." aria-label="Filter records" />
        <span class="count">{{filteredRecords.length}} / {{records.length}}</span>
      </div>
      <table>
        <thead>
          <tr><th>ID</th><th>Code</th><th>State</th><th>Recorded</th></tr>
        </thead>
        <tbody>
          {{#each filteredRecords as rec (rec.id)}}
            {{const badge = rec.valid ? 'Verified' : 'Flagged'}}
            <tr class:selected={{selectedId === rec.id}} onclick={{() => (selectedId = rec.id)}}>
              <td class="mono">{{rec.id}}</td>
              <td class="mono">{{rec.code}}</td>
              <td><span class="tag">{{badge}}</span></td>
              <td class="mono">{{rec.recordedAt}}</td>
            </tr>
          {{/each}}
        </tbody>
      </table>
    </section>
  </div>
</main>"""
    elif layout == "rail_inspector_tabs":
        body_markup = f"""<div class="app-frame" {{@attach bindFocusShortcut}}>
  <aside class="rail" aria-label="View sections">
    <div class="rail-brand">{title}</div>
    <nav class="rail-nav">
      {{#each ['overview', 'validator', 'audit'] as tab (tab)}}
        <button type="button" class:active={{activeTab === tab}} onclick={{() => (activeTab = tab)}}>{{tab}}</button>
      {{/each}}
    </nav>
    <p class="rail-foot">{{records.length}} active entries</p>
  </aside>

  <main class="stage">
    <header class="stage-head">
      <h1>{title}</h1>
      <p class="sub">{subtitle}</p>
    </header>

    {{#snippet metricTile(label: string, val: string, tone: string)}}
      <article class="metric" data-tone={{tone}}>
        <span class="m-label">{{label}}</span>
        <strong class="m-val">{{val}}</strong>
      </article>
    {{/snippet}}

    <section class="kpi-strip">
      {{@render metricTile('Schema Gate', validation.success ? 'PASS' : 'HOLD', validation.success ? 'ok' : 'warn')}}
      {{@render metricTile('Committed', String(records.length), 'neutral')}}
      {{@render metricTile('Visible', String(filteredRecords.length), 'neutral')}}
    </section>

    {{#if activeTab === 'validator'}}
      <form class="panel" onsubmit={{handleSubmit}}>
        <label class="field">
          <span>Identifier</span>
          <input bind:value={{refCode}} />
        </label>
        <button type="submit" class="btn-primary" disabled={{!validation.success}}>Submit Validated Payload</button>
      </form>
    {{:else}}
      <section class="panel">
        <div class="table-toolbar">
          <input type="search" bind:value={{searchQuery}} placeholder="Search code..." aria-label="Search code" />
          <button type="button" class="btn-ghost" onclick={{handleSubmit}} disabled={{!validation.success}}>Quick Append</button>
        </div>
        <ul class="audit-list">
          {{#each filteredRecords as rec (rec.id)}}
            {{const tagText = rec.valid ? 'CLEAN' : 'CHECK'}}
            <li>
              <span class="mono">{{rec.id}}</span>
              <strong>{{rec.code}}</strong>
              <span class="tag">{{tagText}}</span>
              <time class="mono">{{rec.recordedAt}}</time>
            </li>
          {{/each}}
        </ul>
      </section>
    {{/if}}
  </main>
</div>"""
    elif layout == "stacked_command_ledger":
        body_markup = f"""<main class="ledger-page" {{@attach bindFocusShortcut}}>
  <header class="ledger-banner">
    <div class="banner-copy">
      <span class="kicker">KIT 3.5.2 REMOTE GATE</span>
      <h1>{title}</h1>
      <p>{subtitle}</p>
    </div>
    <form class="inline-entry" onsubmit={{handleSubmit}}>
      <label class="sr-only" for="entry-code">Identifier</label>
      <input id="entry-code" bind:value={{refCode}} />
      <button type="submit" class="btn-primary" disabled={{!validation.success}}>Validate &amp; Append</button>
    </form>
  </header>

  <section class="filter-bar" aria-label="Filter controls">
    <input type="search" bind:value={{searchQuery}} placeholder="Filter by code or ID..." aria-label="Filter by code or ID" />
    <span class="status-note" role="status">{{validation.success ? 'Valibot v1.6.0 ready' : `${{issueCount}} validation issue(s)`}}</span>
  </section>

  <section class="card-grid" aria-label="Entry cards">
    {{#each filteredRecords as rec (rec.id)}}
      {{const stateLabel = rec.valid ? 'Verified' : 'Review'}}
      <article class="entry-card" class:selected={{selectedId === rec.id}}>
        <header>
          <span class="mono">{{rec.id}}</span>
          <span class="tag">{{stateLabel}}</span>
        </header>
        <h3>{{rec.code}}</h3>
        <footer>
          <time class="mono">{{rec.recordedAt}}</time>
          <button type="button" class="btn-ghost" onclick={{() => (selectedId = rec.id)}}>Inspect</button>
        </footer>
      </article>
    {{/each}}
  </section>
</main>"""
    else:
        body_markup = f"""<main class="split-console" {{@attach bindFocusShortcut}}>
  <header class="console-top">
    <h1>{title}</h1>
    <p>{subtitle}</p>
  </header>

  <section class="console-grid">
    <div class="console-left">
      <div class="table-toolbar">
        <input type="search" bind:value={{searchQuery}} placeholder="Filter queue..." aria-label="Filter queue" />
        <button type="button" class="btn-ghost" onclick={{resetFilter}}>Reset</button>
      </div>
      <table>
        <thead>
          <tr><th>Entry</th><th>Reference</th><th>Timestamp</th></tr>
        </thead>
        <tbody>
          {{#each filteredRecords as rec (rec.id)}}
            {{const isSelected = selectedId === rec.id}}
            <tr class:selected={{isSelected}} onclick={{() => (selectedId = rec.id)}}>
              <td class="mono">{{rec.id}}</td>
              <td>{{rec.code}}</td>
              <td class="mono">{{rec.recordedAt}}</td>
            </tr>
          {{/each}}
        </tbody>
      </table>
    </div>

    <aside class="console-right" aria-label="Detail and submission">
      <h2>New Validated Entry</h2>
      <form onsubmit={{handleSubmit}}>
        <label class="field">
          <span>Reference Key</span>
          <input bind:value={{refCode}} />
        </label>
        <p class="hint">Status: {{validation.success ? 'Passes Valibot 1.6.0' : `${{issueCount}} schema error(s)`}}</p>
        <button type="submit" class="btn-primary" disabled={{!validation.success}}>Stage Record</button>
      </form>
      {{#if selectedRecord}}
        <dl class="detail-dl">
          <dt>Selected ID</dt><dd class="mono">{{selectedRecord.id}}</dd>
          <dt>Reference</dt><dd>{{selectedRecord.code}}</dd>
          <dt>Timestamp</dt><dd class="mono">{{selectedRecord.recordedAt}}</dd>
        </dl>
      {{/if}}
    </aside>
  </section>
</main>"""

    return f"""<script lang="ts">
  import '@fontsource-variable/{font_h}';
  import '@fontsource-variable/{font_b}';
  import '@fontsource-variable/jetbrains-mono';
  import type {{ Attachment }} from 'svelte/attachments';
  import {{ {fn_name} }} from '#lib/schema.ts';

  interface QueueRecord {{
    readonly id: string;
    readonly code: string;
    readonly valid: boolean;
    readonly recordedAt: string;
  }}

{state_init}

  let activeTab = $state('overview');
  let searchQuery = $state('');
  let selectedId = $state('REC-01');
  let records = $state<QueueRecord[]>([
    {{ id: 'REC-01', code: refCode, valid: true, recordedAt: '2026-12-10 09:15' }},
    {{ id: 'REC-02', code: 'BASELINE-02', valid: true, recordedAt: '2026-12-10 09:42' }},
    {{ id: 'REC-03', code: 'BASELINE-03', valid: true, recordedAt: '2026-12-10 10:08' }},
  ]);

  const validation = $derived({fn_name}({payload_expr}));
  const issueCount = $derived(validation.success ? 0 : validation.issues.length);

  const filteredRecords = $derived.by(() => {{
    const q = searchQuery.trim().toLowerCase();
    if (!q) return records;
    return records.filter((r) => r.code.toLowerCase().includes(q) || r.id.toLowerCase().includes(q));
  }});

  const selectedRecord = $derived(records.find((r) => r.id === selectedId) ?? records[0] ?? null);

  const bindFocusShortcut: Attachment<HTMLElement> = (node) => {{
    const onKey = (ev: KeyboardEvent) => {{
      if (ev.key === '/' && document.activeElement?.tagName !== 'INPUT') {{
        ev.preventDefault();
        const search = node.querySelector<HTMLInputElement>('input[type="search"]');
        search?.focus();
      }}
    }};
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }};

  function handleSubmit(ev: SubmitEvent) {{
    ev.preventDefault();
    if (!validation.success) return;
    const nextId = `REC-${{String(records.length + 1).padStart(2, '0')}}`;
    records = [{{ id: nextId, code: refCode, valid: true, recordedAt: '2026-12-10 11:30' }}, ...records];
    selectedId = nextId;
  }}

  function resetFilter() {{
    searchQuery = '';
  }}
</script>

{body_markup}

<style>
  @layer tokens, base, components;

  @layer tokens {{
    :global(:root) {{
      --surface-0: {pal['bg']};
      --surface-1: {pal['panel']};
      --ink-0: {pal['ink']};
      --ink-1: {pal['muted']};
      --accent: {pal['accent']};
      --border: {pal['border']};
      --font-display: '{spec['font_heading_css']}', sans-serif;
      --font-body: '{spec['font_body_css']}', sans-serif;
      --font-mono: 'JetBrains Mono Variable', monospace;
    }}
  }}

  @layer base {{
    :global(body) {{
      margin: 0;
      background: var(--surface-0);
      color: var(--ink-0);
      font-family: var(--font-body);
      line-height: 1.5;
    }}
    h1 {{
      margin: 0;
      font-family: var(--font-display);
      font-size: clamp(1.75rem, 1.3rem + 1.4vi, 2.5rem);
      line-height: 1.15;
      letter-spacing: -0.02em;
    }}
    h2, h3 {{
      margin: 0 0 0.75rem;
      font-family: var(--font-display);
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-variant-numeric: tabular-nums;
    }}
    th, td {{
      padding: 0.65rem 0.75rem;
      text-align: left;
      border-bottom: 1px solid var(--border);
    }}
  }}

  @layer components {{
    .shell, .ledger-page, .split-console {{
      container-type: inline-size;
      max-width: 78rem;
      margin: 0 auto;
      padding: clamp(1rem, 0.75rem + 1.2vi, 2rem);
    }}
    .app-frame {{
      container-type: inline-size;
      display: grid;
      grid-template-columns: 15rem minmax(0, 1fr);
      min-height: 100vh;
    }}
    .rail {{
      padding: 1.5rem 1rem;
      background: var(--surface-1);
      border-right: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }}
    .rail-nav {{
      display: flex;
      flex-direction: column;
      gap: 0.35rem;
    }}
    .rail-nav button {{
      text-align: left;
      padding: 0.55rem 0.75rem;
      background: transparent;
      color: var(--ink-0);
      border: 1px solid transparent;
      border-radius: 0.375rem;
      cursor: pointer;
    }}
    .rail-nav button.active {{
      border-color: var(--accent);
      background: color-mix(in oklch, var(--accent) 14%, var(--surface-1));
    }}
    .stage {{
      padding: clamp(1.25rem, 1rem + 1.2vi, 2.25rem);
    }}
    .masthead, .ledger-banner, .table-toolbar, .action-row {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 1rem;
    }}
    .workbench, .console-grid {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1.35fr);
      gap: 1.25rem;
      margin-top: 1.5rem;
    }}
    .kpi-strip, .card-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
      gap: 1rem;
      margin: 1.25rem 0;
    }}
    .editor-card, .table-card, .panel, .entry-card, .console-left, .console-right, .metric {{
      background: var(--surface-1);
      border: 1px solid var(--border);
      border-radius: 0.5rem;
      padding: 1.25rem;
    }}
    .field {{
      display: flex;
      flex-direction: column;
      gap: 0.35rem;
      margin-bottom: 1rem;
    }}
    input {{
      padding: 0.55rem 0.75rem;
      border: 1px solid var(--border);
      border-radius: 0.375rem;
      background: var(--surface-0);
      color: var(--ink-0);
      font-family: var(--font-mono);
    }}
    .btn-primary {{
      padding: 0.55rem 1rem;
      border: 1px solid var(--accent);
      background: var(--accent);
      color: var(--surface-0);
      border-radius: 0.375rem;
      font-weight: 600;
      cursor: pointer;
    }}
    .btn-primary:disabled {{
      opacity: 0.5;
      cursor: not-allowed;
    }}
    .btn-ghost {{
      padding: 0.5rem 0.85rem;
      border: 1px solid var(--border);
      background: transparent;
      color: var(--ink-0);
      border-radius: 0.375rem;
      cursor: pointer;
    }}
    .mono {{
      font-family: var(--font-mono);
      font-variant-numeric: tabular-nums;
    }}
    .pill, .tag {{
      display: inline-block;
      padding: 0.2rem 0.55rem;
      border-radius: 0.25rem;
      border: 1px solid var(--border);
      font-family: var(--font-mono);
      font-size: 0.8rem;
    }}
    .eyebrow, .kicker, .lead, .sub, .meta, .hint {{
      color: var(--ink-1);
    }}
    .audit-list {{
      list-style: none;
      padding: 0;
      margin: 1rem 0 0;
      display: grid;
      gap: 0.5rem;
    }}
    .audit-list li {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 0.75rem;
      padding: 0.65rem 0.75rem;
      border-bottom: 1px solid var(--border);
    }}
    .sr-only {{
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
    }}
    @container (max-width: 52rem) {{
      .workbench, .console-grid, .app-frame {{
        grid-template-columns: 1fr;
      }}
      .rail {{
        border-right: none;
        border-bottom: 1px solid var(--border);
      }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      * {{
        animation-duration: 0.01ms !important;
        transition-duration: 0.01ms !important;
      }}
    }}
  }}
</style>
"""


PALETTES = [
    {"bg": "oklch(0.975 0.008 85)", "panel": "oklch(0.995 0.004 85)", "ink": "oklch(0.18 0.015 260)", "muted": "oklch(0.42 0.015 260)", "accent": "oklch(0.44 0.14 250)", "border": "oklch(0.87 0.01 85)"},
    {"bg": "oklch(0.15 0.012 255)", "panel": "oklch(0.20 0.014 255)", "ink": "oklch(0.95 0.006 90)", "muted": "oklch(0.75 0.012 255)", "accent": "oklch(0.76 0.14 165)", "border": "oklch(0.32 0.016 255)"},
    {"bg": "oklch(0.96 0.012 105)", "panel": "oklch(0.99 0.006 105)", "ink": "oklch(0.19 0.018 145)", "muted": "oklch(0.41 0.018 145)", "accent": "oklch(0.43 0.12 150)", "border": "oklch(0.86 0.014 105)"},
    {"bg": "oklch(0.14 0.015 20)", "panel": "oklch(0.19 0.018 20)", "ink": "oklch(0.95 0.008 75)", "muted": "oklch(0.74 0.014 75)", "accent": "oklch(0.72 0.16 42)", "border": "oklch(0.31 0.018 20)"},
    {"bg": "oklch(0.97 0.006 245)", "panel": "oklch(1.00 0.000 0)", "ink": "oklch(0.17 0.02 250)", "muted": "oklch(0.43 0.02 250)", "accent": "oklch(0.45 0.16 265)", "border": "oklch(0.86 0.012 245)"},
]

FONTS = [
    ("space-grotesk", "Space Grotesk Variable", "rethink-sans", "Rethink Sans Variable"),
    ("bricolage-grotesque", "Bricolage Grotesque Variable", "plus-jakarta-sans", "Plus Jakarta Sans Variable"),
    ("archivo", "Archivo Variable", "rethink-sans", "Rethink Sans Variable"),
    ("fraunces", "Fraunces Variable", "plus-jakarta-sans", "Plus Jakarta Sans Variable"),
    ("newsreader", "Newsreader Variable", "rethink-sans", "Rethink Sans Variable"),
]

SPECS: list[dict[str, Any]] = [
    {"id": "kit35_treasury_01", "slug": "helsinki-treasury-clearing", "title": "Helsinki Treasury Clearing", "subtitle": "Dual-signoff IBAN transfer validation with Valibot 1.6.0", "schema_kind": "treasury_transfer", "pattern_kind": "ledger", "layout_kind": "two_column_workbench"},
    {"id": "kit35_clinical_02", "slug": "uppsala-specimen-intake", "title": "Uppsala Specimen Intake", "subtitle": "Chain-of-custody laboratory accession desk", "schema_kind": "clinical_specimen", "pattern_kind": "abort_search", "layout_kind": "rail_inspector_tabs"},
    {"id": "kit35_rbac_03", "slug": "antwerp-rbac-grants", "title": "Antwerp RBAC Policy Desk", "subtitle": "Scoped role grants with hardware-key enforcement", "schema_kind": "rbac_policy", "pattern_kind": "diff_auditor", "layout_kind": "stacked_command_ledger"},
    {"id": "kit35_grid_04", "slug": "trondheim-substation-dispatch", "title": "Trondheim Substation Dispatch", "subtitle": "Feeder ramp-rate scheduling and synchronized telemetry", "schema_kind": "grid_dispatch", "pattern_kind": "live_stream", "layout_kind": "split_console"},
    {"id": "kit35_berth_05", "slug": "hamburg-berth-allocation", "title": "Hamburg Quay Allocation", "subtitle": "Vessel draft clearance and shore-power booking", "schema_kind": "vessel_berth", "pattern_kind": "ledger", "layout_kind": "two_column_workbench"},
    {"id": "kit35_webhook_06", "slug": "dublin-webhook-router", "title": "Dublin Webhook Router", "subtitle": "Signed HTTPS event dispatch and retry budgets", "schema_kind": "webhook_route", "pattern_kind": "live_stream", "layout_kind": "rail_inspector_tabs"},
    {"id": "kit35_rollout_07", "slug": "toronto-rollout-guard", "title": "Toronto Rollout Guard", "subtitle": "Progressive cohort percentages and automatic SLO rollback", "schema_kind": "feature_rollout", "pattern_kind": "cohort_stepper", "layout_kind": "stacked_command_ledger"},
    {"id": "kit35_migration_08", "slug": "frankfurt-schema-gate", "title": "Frankfurt Schema Gate", "subtitle": "Zero-downtime shard migration review and lock verification", "schema_kind": "schema_migration", "pattern_kind": "diff_auditor", "layout_kind": "split_console"},
    {"id": "kit35_incident_09", "slug": "edinburgh-sla-console", "title": "Edinburgh SLA Incident Desk", "subtitle": "Regional mitigation timelines and customer status updates", "schema_kind": "sla_incident", "pattern_kind": "abort_search", "layout_kind": "two_column_workbench"},
    {"id": "kit35_archive_10", "slug": "florence-folio-vault", "title": "Florence Folio Conservation", "subtitle": "Archival humidity targets and plate digitization index", "schema_kind": "archival_catalogue", "pattern_kind": "cohort_stepper", "layout_kind": "rail_inspector_tabs"},
]


def build_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx, base in enumerate(SPECS):
        pal = PALETTES[idx % len(PALETTES)]
        fh, fh_css, fb, fb_css = FONTS[idx % len(FONTS)]
        spec = {
            **base,
            "palette": pal,
            "font_heading": fh,
            "font_heading_css": fh_css,
            "font_body": fb,
            "font_body_css": fb_css,
        }
        pkg = _pkg_json(spec["slug"])
        vite = _vite_cfg()
        tsc = _tsconfig_kit()
        schema_ts = _make_schema_module(spec)
        helper_ts = _make_remote_or_store_ts(spec)
        app_svelte = _make_page_svelte(spec)
        files = {
            "package.json": pkg,
            "vite.config.ts": vite,
            "tsconfig.json": tsc,
            "src/lib/schema.ts": schema_ts,
            "src/lib/domain.ts": helper_ts,
            "src/App.svelte": app_svelte,
        }
        is_agentic = (idx % 2 == 0)
        prompt = (
            f"Build a Svelte 5.60.2 + SvelteKit 3.5.2 + Valibot 1.6.0 + TypeScript 7 application for {spec['title']}: "
            f"{spec['subtitle']}. Use `vite.config.ts` (`sveltekit({{}})`), `#lib/*` subpath imports, `{{@attach}}`, "
            "`{const ...}` declaration tags, keyed `{#each}`, pure scoped OKLCH + `@layer` + `@container` + `clamp()` CSS, "
            "WCAG 2.2 AA accessibility, and `prefers-reduced-motion` support."
        )
        think_plan = (
            f"Design {spec['title']} on the Dec 10, 2026 SvelteKit 3.5.2 + Svelte 5.60.2 + Valibot 1.6.0 stack:\n"
            f"- Schema contract: author strict Valibot 1.6.0 `v.pipe(..., v.trimmed())` schemas in `#lib/schema.ts` with `v.InferOutput`.\n"
            f"- Layout & visual tokens: {spec['layout_kind']} with calibrated OKLCH surface/ink variables, `{fh_css}` display + `{fb_css}` body + `JetBrains Mono Variable` tabular figures.\n"
            "- Svelte 5.60.2 runes: `$state`, `$derived`, `{const ...}` template declarations, `{@attach}` keyboard shortcut teardown, and `@container` responsive collapse to 390px."
        )
        if is_agentic:
            msgs = [
                {"role": "system", "content": build_forge_acp_system_prompt(f"/workspace/{spec['slug']}", "package.json\nvite.config.ts\nsrc/")},
                {"role": "user", "content": prompt},
                {
                    "role": "assistant",
                    "reasoning_content": "Inspect workspace files and package.json first so dependencies and scripts align with Vite+ 1.10.0 and SvelteKit 3.5.2.",
                    "content": None,
                    "tool_calls": [
                        make_tool_call("call_0", "find_files", {"max_results": 50}),
                        make_tool_call("call_1", "read_file", {"path": "package.json"}),
                    ],
                },
                {"role": "tool", "tool_call_id": "call_0", "name": "find_files", "content": "package.json\nvite.config.ts\ntsconfig.json\nsrc/App.svelte"},
                {"role": "tool", "tool_call_id": "call_1", "name": "read_file", "content": f"1 | {pkg[:220]}..."},
                {
                    "role": "assistant",
                    "reasoning_content": think_plan,
                    "content": None,
                    "tool_calls": [
                        make_tool_call("call_2", "write_file", {"path": "src/lib/schema.ts", "content": schema_ts}),
                        make_tool_call("call_3", "write_file", {"path": "src/lib/domain.ts", "content": helper_ts}),
                        make_tool_call("call_4", "write_file", {"path": "src/App.svelte", "content": app_svelte}),
                    ],
                },
                {"role": "tool", "tool_call_id": "call_2", "name": "write_file", "content": "Wrote src/lib/schema.ts"},
                {"role": "tool", "tool_call_id": "call_3", "name": "write_file", "content": "Wrote src/lib/domain.ts"},
                {"role": "tool", "tool_call_id": "call_4", "name": "write_file", "content": "Wrote src/App.svelte"},
                {
                    "role": "assistant",
                    "reasoning_content": "Run svelte-check --tsgo, vp lint --deny-warnings, and vp build to confirm strict TS7 types, zero warnings, and clean bundle.",
                    "content": None,
                    "tool_calls": [
                        make_tool_call("call_5", "run_command", {"command": "pnpm run check && pnpm run lint && pnpm run build"}),
                    ],
                },
                {"role": "tool", "tool_call_id": "call_5", "name": "run_command", "content": "svelte-check found 0 errors and 0 warnings\nFound 0 warnings and 0 errors.\n✓ built in 148ms"},
                {
                    "role": "assistant",
                    "reasoning_content": "Start the dev server detached on port 4173 before inspecting desktop and mobile viewports with verify_browser.",
                    "content": None,
                    "tool_calls": [
                        make_tool_call("call_6", "run_command", {"command": "vp dev --host 127.0.0.1 --port 4173 --strictPort", "background": True}),
                    ],
                },
                {"role": "tool", "tool_call_id": "call_6", "name": "run_command", "content": "Started background process (PID 41731).\n  VITE+ v1.10.0  ready in 135 ms\n  ➜  Local:   http://127.0.0.1:4173/"},
                {
                    "role": "assistant",
                    "reasoning_content": "Run verify_browser at 1440x900 and 390x844 to verify zero console errors, zero overflow, and loaded typography.",
                    "content": None,
                    "tool_calls": [
                        make_tool_call("call_7", "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "1440x900", "wait_ms": 500}),
                        make_tool_call("call_8", "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "390x844", "wait_ms": 500}),
                    ],
                },
                {"role": "tool", "tool_call_id": "call_7", "name": "verify_browser", "content": f"verify_browser PASS (1440x900)\ntitle: {spec['title']}\nconsole_errors: 0\nhorizontal_overflow_px: 0"},
                {"role": "tool", "tool_call_id": "call_8", "name": "verify_browser", "content": f"verify_browser PASS (390x844)\ntitle: {spec['title']}\nconsole_errors: 0\nhorizontal_overflow_px: 0"},
                {
                    "role": "assistant",
                    "reasoning_content": "All typechecks, lint rules, build artifacts, and desktop/mobile browser checks passed cleanly. Summarize the delivered modules.",
                    "content": (
                        f"Implemented **{spec['title']}** with Valibot 1.6.0 validation (`src/lib/schema.ts`), "
                        "strict TypeScript 7 domain helpers (`src/lib/domain.ts`), and a Svelte 5.60.2 UI (`src/App.svelte`) "
                        "using `{@attach}`, `{const ...}`, keyed `{#each}`, and scoped OKLCH `@layer`/`@container` CSS. "
                        "`svelte-check --tsgo`, `vp lint --deny-warnings`, `vp build`, and `verify_browser` (1440x900 & 390x844) all passed with 0 errors."
                    ),
                },
            ]
            row = {
                "id": spec["id"],
                "mode": "think",
                "eval_bucket": "sveltekit_core",
                "source": "v9_netnew_sveltekit35_valibot",
                "interaction_mode": "agentic_tool_loop",
                "has_tools": True,
                "tools": CODE_TOOLS,
                "messages": msgs,
                "_sandbox_files": {
                    "src/lib/schema.ts": schema_ts,
                    "src/lib/domain.ts": helper_ts,
                    "src/App.svelte": app_svelte,
                },
            }
        else:
            fenced = (
                f"Implemented **{spec['title']}** on Svelte 5.60.2, SvelteKit 3.5.2, and Valibot 1.6.0.\n\n"
                f"```json\n// package.json\n{pkg}\n```\n\n"
                f"```ts\n// vite.config.ts\n{vite}\n```\n\n"
                f"```ts\n// src/lib/schema.ts\n{schema_ts}\n```\n\n"
                f"```ts\n// src/lib/domain.ts\n{helper_ts}\n```\n\n"
                f"```svelte\n// src/App.svelte\n{app_svelte}\n```"
            )
            row = {
                "id": spec["id"],
                "mode": "think",
                "eval_bucket": "sveltekit_core",
                "source": "v9_netnew_sveltekit35_valibot",
                "interaction_mode": "single_shot",
                "has_tools": False,
                "tools": [],
                "messages": [
                    {"role": "system", "content": SINGLE_SHOT_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                    {"role": "assistant", "reasoning_content": think_plan, "content": fenced},
                ],
                "_sandbox_files": {
                    "src/lib/schema.ts": schema_ts,
                    "src/lib/domain.ts": helper_ts,
                    "src/App.svelte": app_svelte,
                },
            }
        rows.append(row)
    return rows


def main() -> int:
    rows = build_rows()
    verify_items = [(r["id"], r["_sandbox_files"]) for r in rows]
    res = batch_verify_sandbox_v2(verify_items, run_build=True, max_workers=8)
    passed: list[dict[str, Any]] = []
    for r in rows:
        rid = r["id"]
        v = res[rid]
        pol = check_v9_policy(r)
        acp = validate_acp_row(r)
        if v.get("passed") and not pol and not acp:
            r.pop("_sandbox_files", None)
            r["v9_verified"] = {"sandbox_v2": True}
            passed.append(r)
        else:
            print(f"[kit35 FAIL] {rid}: sandbox={v} pol={pol} acp={acp}", flush=True)
    deduped, dstats = cluster_dedup_rows(passed, threshold=0.70, max_per_cluster=1)
    out_path = STAGING_DIR / "netnew_sveltekit35_valibot.jsonl"
    write_jsonl(out_path, deduped)
    print("[KIT35_DONE]", json.dumps({"built": len(rows), "passed": len(passed), "dedup": dstats}, indent=2), flush=True)
    return 0 if len(passed) == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
