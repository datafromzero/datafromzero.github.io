import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { CaseStudySchema, classify, LessonSchema } from '../src/lib/content-schemas.ts';
import { loadRouteLessons } from '../scripts/lib/route-lessons.ts';
import { lessonCode } from '../src/lib/roadmap.ts';

const header = {
	id: 'roadmaps-example',
	title: 'An example',
	description: 'A case study outside the curriculum.',
	level: 'beginner',
	duration: 30,
	objectives: ['First objective', 'Second objective'],
	prerequisites: [],
	reviewed: '2026-12-01',
	sources: [{ title: 'A page', url: 'https://example.org/page' }],
	status: 'draft',
};

describe('case studies outside the curriculum (roadmaps/)', () => {
	test('a page directly under roadmaps/ is a case study with no stage folder', () => {
		const c = classify('roadmaps/case-study');
		assert.equal(c.kind, 'case-study');
		assert.equal(c.folder, undefined);
		assert.equal(c.path, 'roadmaps/case-study');
	});
	test('the roadmaps landing page and deeper paths are not case studies', () => {
		assert.equal(classify('roadmaps').kind, null);
		assert.equal(classify('roadmaps').problem, undefined);
		assert.equal(classify('roadmaps/a/b').kind, null);
		assert.match(classify('roadmaps/a/b').problem ?? '', /roadmaps\/\{slug\}/);
	});
	test('lessons in a stage folder are still lessons', () => {
		assert.equal(classify('sql/joins').kind, 'lesson');
		assert.equal(classify('sql/joins').folder, 'sql');
	});
	test('the schema takes the lesson header fields without a stage or an order', () => {
		assert.equal(CaseStudySchema.safeParse(header).success, true);
		assert.equal(LessonSchema.safeParse(header).success, false);
	});
	test('the schema still needs a source, two objectives and a short description', () => {
		assert.equal(CaseStudySchema.safeParse({ ...header, sources: [] }).success, false);
		assert.equal(CaseStudySchema.safeParse({ ...header, objectives: ['Only one'] }).success, false);
		assert.equal(CaseStudySchema.safeParse({ ...header, description: 'x'.repeat(161) }).success, false);
	});
	test('a case study has no lesson code', () => {
		assert.equal(lessonCode('roadmaps', 10), undefined);
	});
	test('the route totals read stage lessons only', () => {
		const ids = loadRouteLessons().map((l) => l.id);
		assert.ok(ids.length > 100);
		assert.ok(!ids.includes('roadmaps-case-study'));
	});
});
