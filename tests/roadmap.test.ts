import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { groupRoadmap, lessonCode, nextLesson, ROADMAP_STAGES, SPLITS, type MapLesson } from '../src/lib/roadmap.ts';

const lesson = (id: string, o: Partial<MapLesson> = {}): MapLesson => ({
	id,
	title: id,
	stage: 'sql',
	order: 10,
	href: `/sql/${id}/`,
	prerequisites: [],
	status: 'published',
	...o,
});

describe('lessonCode', () => {
	test('stage prefix plus order / 10', () => {
		assert.equal(lessonCode('excel', 10), 'E1');
		assert.equal(lessonCode('excel', 220), 'E22');
		assert.equal(lessonCode('sql', 80), 'S8');
		assert.equal(lessonCode('data-analyst', 30), 'DA3');
		assert.equal(lessonCode('ml-engineer', 120), 'MLE12a');
		assert.equal(lessonCode('ml-engineer', 140), 'MLE14a');
		assert.equal(lessonCode('ml-engineer', 145), 'MLE14b');
	});
	test('an inserted lesson keeps its neighbors codes', () => {
		assert.equal(lessonCode('excel', 25), 'E2b');
		assert.equal(lessonCode('excel', 33), 'E3.3');
	});
	test('the parts of a split lesson read a, b, c ...', () => {
		assert.equal(lessonCode('data-analyst', 80), 'DA8a');
		assert.equal(lessonCode('data-analyst', 85), 'DA8b');
		assert.equal(lessonCode('data-analyst', 90), 'DA9');
		assert.equal(lessonCode('data-engineer', 60), 'DE6a');
		assert.equal(lessonCode('data-engineer', 65), 'DE6b');
		assert.equal(lessonCode('data-engineer', 255), 'DE25b');
		assert.equal(lessonCode('ml-engineer', 260), 'MLE26a');
		assert.equal(lessonCode('ml-engineer', 265), 'MLE26b');
		assert.equal(lessonCode('python', 220), 'P22a');
	});
	test('SPLITS lists exactly the bands of ten that hold more than one lesson', () => {
		const found: Record<string, number[][]> = {};
		for (const stage of readdirSync('src/content/docs')) {
			if (!ROADMAP_STAGES.some((s) => s.id === stage)) continue;
			const bands = new Map<number, number[]>();
			for (const f of readdirSync(`src/content/docs/${stage}`).filter((f) => /\.mdx?$/.test(f))) {
				const order = readFileSync(`src/content/docs/${stage}/${f}`, 'utf8').match(/^order: (\d+)/m)?.[1];
				if (!order) continue;
				const band = Math.floor(Number(order) / 10);
				bands.set(band, [...(bands.get(band) ?? []), Number(order)]);
			}
			const groups = [...bands.values()].filter((g) => g.length > 1).map((g) => g.sort((a, b) => a - b)).sort((a, b) => a[0] - b[0]);
			if (groups.length) found[stage] = groups;
		}
		const listed = Object.fromEntries(Object.entries(SPLITS).map(([k, v]) => [k, v.map((g) => [...g])]));
		assert.deepEqual(found, listed);
	});
	test('unknown stage has no code', () => {
		assert.equal(lessonCode('nope', 10), undefined);
	});
});

describe('groupRoadmap', () => {
	test('every stage, in order, numbered 01 to 08, even with no lessons', () => {
		const g = groupRoadmap([], new Set());
		assert.deepEqual(g.map((s) => s.id), ROADMAP_STAGES.map((s) => s.id));
		assert.deepEqual(g.map((s) => s.number), ['01', '02', '03', '04', '05', '06', '07', '08']);
		assert.ok(g.every((s) => s.lessons.length === 0 && s.href === null));
	});

	test('links a stage only when its landing page exists', () => {
		const g = groupRoadmap([], new Set(['sql']));
		assert.equal(g.find((s) => s.id === 'sql')!.href, '/sql/');
		assert.equal(g.find((s) => s.id === 'excel')!.href, null);
	});

	test('lessons sorted by order, with codes and prerequisite codes across stages', () => {
		const g = groupRoadmap(
			[
				lesson('c', { order: 30, prerequisites: ['b', 'x'] }),
				lesson('b', { order: 20, prerequisites: ['a'] }),
				lesson('a', { order: 10, prerequisites: ['e1'] }),
				lesson('e1', { stage: 'excel', order: 10, href: '/excel/e1/' }),
			],
			new Set(),
		);
		const sql = g.find((s) => s.id === 'sql')!;
		assert.deepEqual(sql.lessons.map((l) => l.code), ['S1', 'S2', 'S3']);
		assert.deepEqual(sql.lessons[0].needs, ['E1']);
		// 'x' is not on the roadmap (a draft), so it is not listed.
		assert.deepEqual(sql.lessons[2].needs, ['S2']);
		assert.deepEqual(g.find((s) => s.id === 'excel')!.lessons.map((l) => l.code), ['E1']);
	});
});

describe('nextLesson', () => {
	const stages = groupRoadmap(
		[lesson('a', { stage: 'excel', order: 10 }), lesson('b', { stage: 'excel', order: 20 }), lesson('c', { stage: 'python', order: 10 })],
		new Set(),
	);
	test('the next lesson in the same stage', () => {
		assert.equal(nextLesson(stages, 'a')?.id, 'b');
	});
	test('the first lesson of the next stage that has lessons (empty stages are skipped)', () => {
		assert.equal(nextLesson(stages, 'b')?.id, 'c');
	});
	test('nothing after the last lesson or for an unknown id', () => {
		assert.equal(nextLesson(stages, 'c'), undefined);
		assert.equal(nextLesson(stages, 'nope'), undefined);
	});
});
