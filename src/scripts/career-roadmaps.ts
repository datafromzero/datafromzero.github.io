// Career roadmaps (SPEC D71): the one script of /roadmaps/ and /roadmaps/{career}/. Under 3 KB gzipped (measured from dist/),
// no library, no import(), sends nothing. The pages are complete without it; it only adds
// - the done box on each topic and the counts ("12 of 50 topics, 24%", a ring per section card and the index cards),
// - the small "lesson done" note on a topic whose lesson is ticked in `dfz-done` (read only, never written here).
// The ticks live in localStorage key `dfz-roadmaps`: {"data-analyst": ["data-analyst-03-joins", ...], ...}, separate from `dfz-done`.
// Whatever is stored is untrusted: every access is guarded, ids are checked and capped, and a page with blocked storage
// still ticks until it is closed (and says so).
import { browserStore, getDone } from '../lib/progress';

const KEY = 'dfz-roadmaps';
const MAX = 400;
const d = document;
const store = browserStore();

const load = (): Record<string, unknown> => {
	try {
		const raw = store?.getItem(KEY);
		const v = raw && raw.length < 60000 ? JSON.parse(raw) : null;
		return v && typeof v === 'object' && !Array.isArray(v) ? v : {};
	} catch {
		return {};
	}
};
/** The stored ids of one career: strings of a sane length, no repeats, at most MAX. */
const idsOf = (career: string): Set<string> => {
	const a = load()[career];
	return new Set(Array.isArray(a) ? a.filter((x): x is string => typeof x === 'string' && x.length < 100).slice(0, MAX) : []);
};
const text = (done: number, total: number) => `${done} of ${total} topics, ${Math.round((100 * done) / total)}%`;
const show = (el: Element | null, done: number, total: number) => {
	if (!el) return;
	el.textContent = text(done, total);
	el.closest<HTMLElement>('[data-card],.rm-prog')?.querySelector<HTMLElement>('.rm-bar')?.style.setProperty('--p', `${(100 * done) / total}%`);
};

const root = d.querySelector<HTMLElement>('[data-rm]');
if (root) {
	const career = root.dataset.rm!;
	const boxes = [...root.querySelectorAll<HTMLInputElement>('input[data-id]')];
	const all = new Set(boxes.map((b) => b.dataset.id!));
	const note = root.querySelector<HTMLElement>('[data-rm-note]');
	const live = root.querySelector<HTMLElement>('[data-rm-live]');
	const paint = (say: boolean) => {
		const n = boxes.filter((b) => b.checked).length;
		show(root.querySelector('[data-rm-count]'), n, boxes.length);
		for (const s of root.querySelectorAll<HTMLElement>('[data-sec]')) {
			const mine = s.querySelectorAll<HTMLInputElement>('input[data-id]');
			const k = [...mine].filter((b) => b.checked).length;
			const ring = s.querySelector('[data-ring]')!;
			ring.setAttribute('aria-label', `${k} of ${mine.length} done`);
			ring.querySelector('text')!.textContent = `${k}/${mine.length}`;
			ring.querySelector('.rm-ring-v')!.setAttribute('stroke-dasharray', `${(100 * k) / mine.length} 100`);
		}
		if (say && live) live.textContent = text(n, boxes.length);
	};

	const saved = idsOf(career);
	for (const b of boxes) b.checked = saved.has(b.dataset.id!);
	root.dataset.on = '';
	paint(false);

	d.addEventListener('change', (e) => {
		const b = e.target as HTMLInputElement;
		if (!b.dataset.id || !all.has(b.dataset.id)) return;
		// Read again first, so a second open tab is not overwritten by this one's older copy; keep only ids this page knows.
		const now = idsOf(career);
		if (b.checked) now.add(b.dataset.id);
		else now.delete(b.dataset.id);
		const out = [...now].filter((x) => all.has(x));
		let ok = false;
		try {
			const m = load();
			if (out.length) m[career] = out;
			else delete m[career];
			if (store) {
				if (Object.keys(m).length) store.setItem(KEY, JSON.stringify(m));
				else store.removeItem(KEY);
				ok = true;
			}
		} catch {
			/* blocked or full: the ticks last until the page is closed */
		}
		if (note) note.textContent = ok ? '' : 'This browser is not saving ticks: they last until you close the page.';
		paint(true);
	});

	// A topic whose lesson is ticked done on /start/ or a stage page says so. `dfz-done` is only read here.
	const done = new Set(getDone(store));
	for (const li of root.querySelectorAll<HTMLElement>('[data-lesson]')) {
		if (done.has(li.dataset.lesson!)) li.querySelector<HTMLElement>('[data-ld]')!.hidden = false;
	}
}

// The index: every card shows the saved progress of its roadmap, counting only the ids the roadmap has today (data-ids).
for (const card of d.querySelectorAll<HTMLElement>('[data-card]')) {
	const known = new Set((card.dataset.ids ?? '').split(' '));
	const total = Number(card.dataset.total);
	show(card.querySelector('[data-rm-count]'), [...idsOf(card.dataset.card!)].filter((x) => known.has(x)).length, total);
}
