#!/usr/bin/env node
/**
 * Fast batch runner for real `@sveltejs/mcp` `svelteAutofixer` over a JSON array of
 * `{ id, filename, code }` objects, writing `{ total, zero_issue_count, zero_suggestion_count, results }` to output JSON.
 */
import fs from 'node:fs';
import { svelteAutofixer } from '/Users/billyribeiro/.local/share/mise/installs/node/24.22.0/lib/node_modules/@sveltejs/mcp/dist/handlers.mjs';

const inPath = process.argv[2];
const outPath = process.argv[3];
if (!inPath || !outPath) {
  console.error('Usage: node run_autofixer_batch.mjs <input.json> <output.json>');
  process.exit(2);
}

const items = JSON.parse(fs.readFileSync(inPath, 'utf8'));
const results = [];
let zeroIssue = 0;
let zeroSuggestion = 0;
let fullyClean = 0;

for (const it of items) {
  try {
    const res = await svelteAutofixer({
      code: it.code,
      desired_svelte_version: 5,
      filename: it.filename || 'App.svelte',
      async: Boolean(it.async),
    });
    const issues = Array.isArray(res?.issues) ? res.issues : [];
    const suggestions = Array.isArray(res?.suggestions) ? res.suggestions : [];
    if (issues.length === 0) zeroIssue++;
    if (suggestions.length === 0) zeroSuggestion++;
    if (issues.length === 0 && suggestions.length === 0) fullyClean++;
    results.push({
      id: it.id,
      filename: it.filename || 'App.svelte',
      issues_count: issues.length,
      suggestions_count: suggestions.length,
      issues: issues.slice(0, 5),
      suggestions: suggestions.slice(0, 5),
    });
  } catch (err) {
    results.push({
      id: it.id,
      filename: it.filename || 'App.svelte',
      issues_count: 1,
      suggestions_count: 0,
      issues: [String(err)],
      suggestions: [],
    });
  }
}

const summary = {
  total: items.length,
  zero_issue_count: zeroIssue,
  zero_issue_rate: items.length ? +(zeroIssue / items.length).toFixed(4) : 1.0,
  zero_suggestion_count: zeroSuggestion,
  fully_clean_count: fullyClean,
  fully_clean_rate: items.length ? +(fullyClean / items.length).toFixed(4) : 1.0,
  failing_ids: results.filter((r) => r.issues_count > 0).map((r) => ({ id: r.id, issues: r.issues })),
  results,
};
fs.writeFileSync(outPath, JSON.stringify(summary, null, 2));
console.log(JSON.stringify({
  total: summary.total,
  zero_issue_count: summary.zero_issue_count,
  zero_issue_rate: summary.zero_issue_rate,
  fully_clean_count: summary.fully_clean_count,
  fully_clean_rate: summary.fully_clean_rate,
}));
process.exit(0);
