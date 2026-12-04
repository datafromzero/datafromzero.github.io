/**
 * The "Get started" group (SPEC D31, D71): the ways into the site that are not lessons. One list for the desktop sidebar
 * (src/lib/sidebar.ts) and the phone menu (src/components/taskbar/Taskbar.astro), so the two cannot drift apart. Labels are
 * English only (Vietnamese is paused, D30). The glossary (D68) joins once its page exists (the test sandbox leaves it out).
 */
import { existsSync } from 'node:fs';
import { join } from 'node:path';

export interface GetStartedLink {
	label: string;
	link: string;
}

export function getStartedLinks(docs = 'src/content/docs'): GetStartedLink[] {
	return [
		{ label: 'Start here', link: '/start/' },
		{ label: 'Career quiz', link: '/career-quiz/' },
		{ label: 'Choose your track', link: '/choose-your-track/' },
		{ label: 'Career roadmaps', link: '/roadmaps/' },
		{ label: 'Audit a roadmap', link: '/roadmaps/case-study/' },
		{ label: 'SQL playground', link: '/sql/playground/' },
		{ label: 'Completion page', link: '/completion/' },
		...(existsSync(join(docs, 'reference', 'glossary', 'index.md')) ? [{ label: 'Glossary', link: '/reference/glossary/' }] : []),
	];
}
