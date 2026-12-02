/**
 * The career roadmaps (SPEC D71): the data in src/data/career-roadmaps.ts. Every lesson path must be a published lesson of
 * the real site (the page draws no link for one that is not, so only this test can catch a typo), ids must be unique and
 * stable in shape, and the copy rules hold (no em dash, nothing from the banned list of D62 by fragment, short notes).
 */
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { CAREER_ROADMAPS, colorOf, countTopics, expand, nodeId } from '../src/data/career-roadmaps.ts';

const DOCS = new URL('../src/content/docs/', import.meta.url).pathname;
function walk(d: string): string[] {
	return readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(join(d, e.name)) : [join(d, e.name)]));
}
/** path (`sql/inner-join`) of every published lesson of the English site. */
const published = new Set<string>();
for (const f of walk(DOCS)) {
	if (!/\.mdx?$/.test(f)) continue;
	const rel = f.slice(DOCS.length).replace(/\.mdx?$/, '');
	const m = /^---\n([\s\S]*?)\n---/.exec(readFileSync(f, 'utf8'));
	if (!m || !/^stage:/m.test(m[1]) || !/^status:\s*published\s*$/m.test(m[1])) continue;
	published.add(rel);
}

describe('career roadmap data', () => {
	test('four roadmaps with the agreed slugs and section counts', () => {
		assert.deepEqual(
			CAREER_ROADMAPS.map((r) => [r.slug, r.sections.length]),
			[
				['data-analyst', 10],
				['data-engineer', 11],
				['data-scientist', 11],
				['ml-ai-engineer', 18],
			],
		);
	});
	test('every lesson path is a published lesson', () => {
		for (const r of CAREER_ROADMAPS) for (const s of expand(r)) for (const n of s.nodes) if (n.lesson) assert.ok(published.has(n.lesson), `${n.id} -> ${n.lesson}`);
	});
	test('ids are unique per roadmap, short and made of a-z, 0-9 and hyphens', () => {
		for (const r of CAREER_ROADMAPS) {
			const ids = expand(r).flatMap((s) => s.nodes.map((n) => n.id));
			assert.equal(new Set(ids).size, ids.length);
			assert.equal(ids.length, countTopics(r));
			for (const id of ids) assert.match(id, /^[a-z0-9][a-z0-9-]{0,79}$/);
		}
	});
	test('the same label in two sections gets two ids', () => {
		const ml = expand(CAREER_ROADMAPS[3]);
		const ids = ml.flatMap((s) => s.nodes.filter((n) => n.label === 'Tokenization').map((n) => n.id));
		assert.deepEqual(ids, ['ml-ai-engineer-07-tokenization', 'ml-ai-engineer-08-tokenization']);
		assert.equal(nodeId('data-analyst', 3, 'JOINs'), 'data-analyst-03-joins');
	});
	test('colors cycle through six by section number', () => {
		assert.deepEqual([1, 2, 6, 7, 12, 13, 18].map(colorOf), [1, 2, 6, 1, 6, 1, 6]);
	});
	test('copy: notes are one or two short sentences, no em dash, no banned names', () => {
		const banned = [['qw', 'en'], ['deep', 'seek'], ['kim', 'i'], ['mini', 'max'], ['ern', 'ie'], ['hun', 'yuan'], ['dou', 'bao'], ['intern', 'lm'], ['mil', 'vus']].map((p) => p.join(''));
		for (const r of CAREER_ROADMAPS) {
			const all = [r.title, r.summary, ...expand(r).flatMap((s) => [s.title, ...s.nodes.flatMap((n) => [n.label, n.description])])];
			for (const t of all) {
				assert.ok(!t.includes('—'), `em dash in: ${t}`);
				for (const b of banned) assert.ok(!t.toLowerCase().includes(b), `${b} in: ${t}`);
			}
			for (const s of expand(r)) for (const n of s.nodes) {
				const sentences = n.description.split(/(?<=[.!?])\s+/).length;
				assert.ok(sentences <= 2 && n.description.length <= 200, `${n.id}: ${n.description.length} chars, ${sentences} sentences`);
			}
		}
	});
});
