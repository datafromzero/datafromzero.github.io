// The bottom bar (SPEC D31, D35): the only script on project, lesson and reference pages, under 1 KB gzipped.
// No library and no animation here: the motion is CSS transitions (none under reduced motion).
// - the sheet, opened by the dock's Course and This page icons (each picks its tab): aria-expanded on the icon of the open tab,
//   inert while closed; Esc, a second tap on that icon, a link or an outside click closes it, and Esc returns focus to the icon.
//   The tabs inside it are radio inputs and need no script, except that the Course list scrolls to the current lesson;
// - back to top is dimmed near the top;
// - the Search icon clicks the header's Starlight search button;
// - the theme switch: Starlight's own state (data-theme on <html>, localStorage `starlight-theme`), so the
//   homepage and the docs agree; dark unless the reader chose light;
// - on a lesson page (the bar carries data-l, the lesson title) it remembers the lesson in this browser (localStorage
//   `dfz-last`, SPEC D64; read by src/scripts/progress.ts and validated by src/lib/progress.ts). Nothing is sent;
//   a blocked or full store is ignored;
// - the section on screen (the homepage's [data-tb-name] sections or a docs page's h2s) is marked in the sheet's This lesson tab.
const d = document;
const root = d.documentElement;
const bar = d.querySelector<HTMLElement>('.tb');

if (bar) {
	const tabs = [...bar.querySelectorAll<HTMLButtonElement>('[data-tab]')];
	const sheet = d.getElementById('tb-sheet')!;
	const theme = bar.querySelector<HTMLButtonElement>('.tb-theme')!;
	const top = bar.querySelector<HTMLElement>('.tb-top')!;
	let last = tabs[0];
	let open = false;

	// The icon of the tab that is showing is the expanded one.
	const sync = () => tabs.forEach((b) => b.setAttribute('aria-expanded', String(open && (d.getElementById(b.dataset.tab!) as HTMLInputElement).checked)));
	const set = (o: boolean) => {
		open = o;
		bar.classList.toggle('open', o);
		sync();
		sheet.inert = !o;
		if (o) {
			sheet.querySelector<HTMLElement>(':checked, a')?.focus();
			show();
		}
	};
	// Course tab: the current lesson sits a third of the way down the list when the sheet opens or the tab changes.
	const show = () => {
		const c = sheet.querySelector<HTMLElement>('[aria-current=page]');
		// offsetParent is null while the Course pane is hidden.
		if (c?.offsetParent) c.offsetParent.scrollTop = c.offsetTop - 120;
	};
	sheet.addEventListener('change', () => {
		show();
		sync();
	});
	set(false);
	for (const b of tabs)
		b.onclick = () => {
			const r = d.getElementById(b.dataset.tab!) as HTMLInputElement;
			const same = open && r.checked;
			last = b;
			r.checked = true;
			set(!same);
		};
	(bar.querySelector('.tb-search') as HTMLElement).onclick = (e) => {
		e.stopPropagation(); // else the search dialog's own "click outside closes it" listener sees this click and closes it again
		d.querySelector<HTMLElement>('[data-open-modal]')?.click();
	};
	// Handlers return nothing: an event handler that returns false cancels the event's default action.
	sheet.onclick = (e) => void ((e.target as Element).closest('a') && set(false));
	d.onclick = (e) => void (open && !bar.contains(e.target as Node) && set(false));
	d.onkeydown = (e) => void (open && e.key === 'Escape' && (set(false), last.focus()));
	bar.onfocusout = (e) => void (open && e.relatedTarget && !bar.contains(e.relatedTarget as Node) && set(false));

	const paint = () => {
		theme.setAttribute('aria-label', root.dataset.theme === 'light' ? theme.dataset.dark! : theme.dataset.light!);
		d.querySelector('meta[name="theme-color"]')?.setAttribute('content', getComputedStyle(root).getPropertyValue('--bg').trim());
	};
	theme.addEventListener('click', () => {
		const next = root.dataset.theme === 'light' ? 'dark' : 'light';
		root.dataset.theme = next;
		try {
			localStorage.setItem('starlight-theme', next);
		} catch {
			// Storage can be blocked: the choice then lasts for this page view.
		}
		paint();
	});

	const dim = () => top.setAttribute('aria-disabled', String(scrollY < 200));
	addEventListener('scroll', dim, { passive: true });
	// The first reads of style and scroll position wait for the first frame, so they never force the
	// page's first layout early.
	requestAnimationFrame(() =>
		setTimeout(() => {
			paint();
			dim();
			if (bar.dataset.l)
				try {
					localStorage['dfz-last'] = JSON.stringify({ p: location.pathname, c: bar.dataset.c, t: bar.dataset.l, at: Date.now() });
				} catch {
					// Private mode or blocked storage: nothing is remembered, the page is unaffected.
				}
		}),
	);

	// The current section is the last one whose top is above a line a fifth down the screen. The observer's
	// region is the strip above that line, so it fires exactly when a section top crosses it, either way.
	const hs = [...d.querySelectorAll<HTMLElement>('[data-tb-name], .sl-markdown-content h2')];
	const links = [...sheet.querySelectorAll<HTMLAnchorElement>('.tb-on a')];
	const io = new IntersectionObserver(
		() => {
			const h = hs.filter((x) => x.getBoundingClientRect().top < innerHeight / 5).pop();
			links.forEach((a) => a.setAttribute('aria-current', a.hash.slice(1) === h?.id ? 'location' : 'false'));
		},
		{ rootMargin: '0px 0px -80% 0px' },
	);
	hs.forEach((h) => io.observe(h));
}
