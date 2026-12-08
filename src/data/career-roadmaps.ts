/**
 * The four career roadmaps (SPEC D71): /roadmaps/{career}/. Edit a topic here; no layout code needs to change.
 *
 * Each roadmap is a list of numbered sections, each section a list of topics written as
 * `[label, description, lesson?]`:
 * - `label` is the topic exactly as the owner approved it (do not reword, add, drop or reorder);
 * - `description` is one or two plain sentences for a beginner who knows Office;
 * - `lesson` (optional) is the path of one published lesson that clearly teaches the topic, such as `sql/inner-join`.
 *   The page turns it into a link, and the unit test (tests/career-roadmaps.test.ts) fails when no published lesson has that path,
 *   so a link is never invented (the page itself draws no link for a path that is not published).
 *
 * A node's id is `{career}-{section number}-{slug of the label}` (the slug is cut at 40 characters), for example
 * `data-analyst-03-joins`. It is what the browser stores when a learner ticks a topic (localStorage `dfz-roadmaps`), so
 * it must stay stable. Editing a label, and also reordering or renumbering sections (the section number is part of the id),
 * changes ids: for such a change add an explicit fourth item (the old id) to each moved topic so ticks are not lost.
 * Two topics with the same label in different sections get different ids because the section number is part of it.
 *
 * Copy rules: American English, short sentences, no em dash, nothing made in China (D62), no invented numbers.
 */

/** `[label, description]`, `[label, description, lesson path]` or `[label, description, lesson path or '', fixed id]`. */
export type Topic = readonly [label: string, description: string, lesson?: string, id?: string];

export interface Section {
	title: string;
	topics: readonly Topic[];
}

export interface CareerRoadmap {
	/** The URL segment: /roadmaps/{slug}/. */
	slug: 'data-analyst' | 'data-engineer' | 'data-scientist' | 'ml-ai-engineer';
	/** The page title and card heading. */
	title: string;
	/** One line for the card on /roadmaps/. */
	summary: string;
	sections: readonly Section[];
}

/** A node as the page uses it. */
export interface RoadmapNode {
	id: string;
	label: string;
	description: string;
	lesson?: string;
}

export interface RoadmapSection {
	/** 1-based section number. */
	n: number;
	/** Two digits, "01". */
	num: string;
	title: string;
	nodes: RoadmapNode[];
}

export function slugify(label: string): string {
	return label
		.toLowerCase()
		.replace(/&/g, ' and ')
		.replace(/[^a-z0-9]+/g, '-')
		.replace(/^-+|-+$/g, '');
}

/** Stable node id: career + section number + slug of the label (at most 40 characters of slug, cut at a hyphen). */
export function nodeId(career: string, n: number, label: string): string {
	let s = slugify(label);
	if (s.length > 40) s = s.slice(0, 40).replace(/-[^-]*$/, '');
	return `${career}-${String(n).padStart(2, '0')}-${s}`;
}

/** The sections with their nodes and ids; throws on a duplicate id so two topics can never share a tick. */
export function expand(r: CareerRoadmap): RoadmapSection[] {
	const seen = new Set<string>();
	return r.sections.map((s, i) => {
		const n = i + 1;
		return {
			n,
			num: String(n).padStart(2, '0'),
			title: s.title,
			nodes: s.topics.map(([label, description, lesson, fixed]) => {
				const id = fixed || nodeId(r.slug, n, label);
				if (seen.has(id)) throw new Error(`career-roadmaps: duplicate node id ${id}`);
				seen.add(id);
				return { id, label, description, lesson: lesson || undefined };
			}),
		};
	});
}

export function countTopics(r: CareerRoadmap): number {
	return r.sections.reduce((a, s) => a + s.topics.length, 0);
}

/** The colors cycle through six in section order: section n uses color ((n - 1) mod 6) + 1. */
export const PALETTE_SIZE = 6;
export const colorOf = (n: number): number => ((n - 1) % PALETTE_SIZE) + 1;

const dataAnalyst: CareerRoadmap = {
	slug: 'data-analyst',
	title: 'Data Analyst',
	summary: 'Turn business questions into answers with spreadsheets, SQL, statistics and dashboards, then explain what you found.',
	sections: [
		{
			title: 'Foundations',
			topics: [
				['Numbers for analysts (percentages, averages, weighted averages)', 'The arithmetic behind most reports. Learn when a simple average misleads, and why a weighted average or a percentage of the right total tells the truth.'],
				['Statistics basics (distributions, sampling, correlation is not causation)', 'How values spread out, why a sample can mislead, and why two things moving together does not mean one causes the other.'],
				['How businesses measure things (revenue, conversion, retention)', 'The few numbers most companies track. Say what each one means in words before you compute it, so everyone reads it the same way.', 'core/defining-metrics'],
				['Spreadsheet thinking', 'Rows are records, columns are fields, and one table holds one kind of thing. This habit makes every later tool easier.', 'excel/grid-and-tidy-layout'],
			],
		},
		{
			title: 'Excel & Sheets',
			topics: [
				['Formulas & functions', 'Calculate with cell references, then let functions such as SUM and IF do the repeated work.', 'excel/first-formulas'],
				['Lookups', 'Bring a value from one table into another by matching on a shared key.', 'excel/xlookup'],
				['Pivot tables', 'Summarize thousands of rows by dragging fields. The quickest way to answer "how much, by what" in a spreadsheet.', 'excel/pivottables-build'],
				['Charts', 'Pick the chart that shows the comparison, not the decoration. Start from the question you are answering.', 'excel/charts-that-tell-the-truth'],
				['Cleaning messy sheets', 'Fix stray spaces, numbers stored as text and mixed date formats before you trust any total.', 'excel/cleaning-workflow'],
				['Power Query basics', 'Record your cleaning steps once and replay them when new data arrives.', 'excel/power-query-basics'],
			],
		},
		{
			title: 'SQL for Analysis',
			topics: [
				['SELECT & WHERE', 'Choose the columns you want and filter the rows. It is the first query in almost every analysis.', 'sql/where-filtering'],
				['JOINs', 'Combine rows from two tables on a shared key, and decide what happens to the rows that have no match.', 'sql/inner-join'],
				['GROUP BY & aggregation', 'Count, add up and average by group. It is the SQL version of a pivot table.', 'sql/group-by-having'],
				['Subqueries & CTEs', 'Break a long question into named steps that read from top to bottom.', 'sql/ctes'],
				['Window functions', 'Rank rows, compare each one to the previous row or keep a running total without collapsing the table.', 'sql/window-functions'],
				['Funnels, cohorts & retention in SQL', 'Count how many people reach each step, and how many people from the same signup month come back later.', 'sql/funnels'],
			],
		},
		{
			title: 'Data Cleaning & Preparation',
			topics: [
				['Data types & dates', 'Numbers, text and dates behave differently. Check each column first, because dates stored as text sort and compare wrongly.', 'excel/numbers-dates-text-types'],
				['Duplicates', 'Find rows that appear twice, decide which copy to keep and write down why.', 'sql/deduplicate-latest-record'],
				['Missing values', 'A blank can mean zero, unknown or not applicable. Decide what each one means before you fill it in or drop it.', 'sql/null-handling'],
				['Validation checks', 'Small tests you run on every dataset: the total matches the source, IDs are unique and dates fall in the expected range.'],
				['Documenting what you changed', 'Keep a plain log of every fix, so another person can repeat your steps and trust the result.'],
			],
		},
		{
			title: 'Python for Analysis',
			topics: [
				['Pandas', 'Load a table into a DataFrame, then filter, group and reshape it in a few lines of code.', 'python/dataframe-first-look'],
				['NumPy basics', 'Fast arrays and math on a whole column at once. It is the engine underneath pandas.', 'python/numpy-vectorization'],
				['Plotly & Matplotlib', 'Draw charts in code so they update when the data does. Matplotlib makes still charts, Plotly makes interactive ones.', 'python/charts-matplotlib'],
				['Jupyter & Colab', 'A notebook puts code, results and notes in one document. Colab runs it in your browser with nothing to install.', 'python/first-notebook'],
				['Cleaning data in code', 'Repeat your spreadsheet cleaning steps in code, so they run the same way every time.', 'python/pandas-missing-data-and-types'],
			],
		},
		{
			title: 'Statistics for Analysts',
			topics: [
				['Hypothesis testing', 'Ask whether a difference is bigger than chance alone would give, and read a p-value without overselling it.', 'core/hypothesis-testing'],
				['Confidence intervals', 'Report a range instead of one number, to show how far a result could move with a different sample.', 'core/confidence-intervals'],
				['A/B testing', 'Compare two versions fairly: set the goal first, split people at random and read the result honestly.', 'core/experiments-ab-testing'],
				['Regression basics', 'Fit a line to see how one number relates to another, and learn what that line can and cannot prove.', 'core/linear-regression-basics'],
				['Sampling & bias', 'A sample that leaves some people out gives an answer about the people who were left in.', 'core/sampling-and-bias'],
			],
		},
		{
			title: 'Dashboards & BI',
			topics: [
				['Choosing the right chart', 'Match the chart to the question: comparing, tracking over time or showing parts of a whole.', 'core/telling-the-story'],
				['Tableau', 'A drag-and-drop tool for charts and dashboards. Tableau Public is free to practice on.', 'data-analyst/first-bi-dashboard'],
				['Power BI', 'Microsoft\'s tool for data models, measures and dashboards. A natural fit if your workplace already uses Microsoft 365.', 'data-analyst/first-bi-dashboard'],
				['Dashboard design', 'Put the answer first, cut the clutter and make every chart earn its place.', 'data-analyst/dashboard-design'],
				['KPI design', 'Choose a few measures that tie to a decision, name them clearly and write down exactly how each one is calculated.', 'data-analyst/metrics-and-kpi-dictionary'],
			],
		},
		{
			title: 'Business & Product Analytics',
			topics: [
				['Funnel analysis', 'Follow people step by step through signup or checkout, and find the step where most of them leave.', 'sql/funnels'],
				['Cohort & retention analysis', 'Group people by when they joined and watch how many are still active week after week.', 'data-analyst/retention-and-lifetime-value'],
				['Segmentation', 'Split customers into groups that behave differently, so one average does not hide them all.', 'data-analyst/sql-segmentation-and-pareto'],
				['Pricing & promotion analysis', 'Check whether a discount raised sales or only pulled them forward, and what it did to margin.'],
			],
		},
		{
			title: 'Communication',
			topics: [
				['Writing findings in plain language', 'Lead with the answer in one sentence, then give the evidence. Leave out jargon your reader never asked for.'],
				['Data storytelling', 'Arrange the numbers as a short story: the situation, what changed and what to do about it.', 'core/telling-the-story'],
				['Presenting to stakeholders', 'Walk people through a result, say how sure you are and handle pushback calmly.', 'data-analyst/presenting-findings'],
				['Short memos & slide decks', 'One page or a few slides that a busy person can act on: the question, the answer and the next step.'],
			],
		},
		{
			title: 'Portfolio Projects',
			topics: [
				['End-to-end analysis project', 'Take one question from raw data to a clear answer, and keep every step so someone else can follow it.', 'data-analyst/portfolio-case-study'],
				['A published dashboard', 'Build a dashboard on practice data, publish it and check each number against a query.', 'data-analyst/first-bi-dashboard'],
				['A written case study', 'Write up the problem, your method, the answer and the limits in a page a hiring manager can read quickly.', 'data-analyst/portfolio-case-study'],
			],
		},
	],
};

const dataEngineer: CareerRoadmap = {
	slug: 'data-engineer',
	title: 'Data Engineer',
	summary: 'Build the pipelines, tables and checks that move data from where it is created to where people can trust it.',
	sections: [
		{
			title: 'Foundations',
			topics: [
				['Where data lives (OLTP vs OLAP)', 'Apps record each sale in one kind of database, and reports read many sales in another. Know which is which and why they are kept apart.', 'core/warehouses-lakes-and-cost'],
				['File formats (CSV, JSON, Parquet)', 'The shapes data takes in files. Learn what each one is good at, and why a column-based format is cheaper to query.', 'data-engineer/file-formats-and-partitioning'],
				['APIs & HTTP', 'How programs ask other programs for data over the web, and what to do when the answer is late, partial or wrong.', 'data-engineer/ingest-apis-and-files'],
				['Linux & command line', 'Move around, read files and run programs from a terminal. Most servers have nothing else.', 'core/laptop-setup-and-terminal'],
				['Git & GitHub', 'Save a history of your work, undo mistakes and share changes for review.', 'core/git-save-history'],
			],
		},
		{
			title: 'SQL Deep',
			topics: [
				['JOINs at scale', 'See how a database actually matches rows, and why the same join can be quick on small tables and slow on big ones.', 'data-engineer/join-algorithms'],
				['Window functions', 'Rank, compare to a neighboring row or keep a running total, all without collapsing the rows.', 'sql/window-functions'],
				['CTEs & subqueries', 'Name each step of a long query so you can read it, test it and change it.', 'sql/ctes'],
				['Indexes & query performance', 'An index is a shortcut to rows. Learn when it helps, when it does nothing and what it costs on every write.', 'data-engineer/indexes-honestly'],
				['Reading a query plan', 'Ask the database how it will run a query, and read the answer to find the slow step.', 'data-engineer/query-plans-and-operators'],
			],
		},
		{
			title: 'Python for Data Engineering',
			topics: [
				['Pandas', 'Load, reshape and check tables in code. It is the everyday tool for data that fits in memory.', 'python/dataframe-first-look'],
				['Working with files & APIs', 'Read CSV, JSON and Excel files and pull data from web services, with paths and errors handled.', 'python/files-and-tables'],
				['Environments & tooling', 'Keep each project\'s packages separate so your code runs the same on your laptop and on a server.', 'core/environments-and-dependencies'],
				['Testing your code', 'Write small checks with known answers, so a change that breaks something shows up right away.', 'core/testing-with-pytest'],
				['Error handling & logging', 'Catch failures, retry what is safe to retry and leave a log that explains what happened.', 'core/debugging-and-retries'],
			],
		},
		{
			title: 'Data Modeling',
			topics: [
				['Normalization', 'Store each fact in one place, so a change happens once and the copies never disagree.', 'sql/normalization'],
				['Dimensional modeling (facts & dimensions)', 'Split data into events you count (facts) and the things you describe them by (dimensions).', 'data-engineer/dimensional-models-and-scd'],
				['Star schemas', 'One central fact table with dimension tables around it, laid out for fast and simple reporting queries.', 'sql/star-schema'],
				['Keys & relationships', 'How a primary key names a row and a foreign key points to it, and what "one row means one what" decides.', 'sql/relational-model'],
				['Slowly changing dimensions', 'When a customer moves or a product is renamed, decide whether old reports keep the old value or show the new one.', 'data-engineer/dimensional-models-and-scd'],
			],
		},
		{
			title: 'Pipelines',
			topics: [
				['ETL vs ELT', 'Two orders for the same three steps. Load first and transform inside the warehouse, or transform before loading.', 'data-engineer/role-and-lifecycle'],
				['Batch ingestion', 'Pull data in on a schedule, such as every night, and check that what arrived is what you expected.', 'data-engineer/ingest-apis-and-files'],
				['Incremental loads', 'Load only what is new or changed since the last run, instead of copying everything again.', 'data-engineer/incremental-loads-idempotency'],
				['Idempotency', 'Design a job so running it twice leaves the same result as running it once.', 'data-engineer/incremental-loads-idempotency'],
				['Orchestration basics', 'A scheduler runs your tasks in the right order and shows you which one failed.', 'data-engineer/orchestration-with-airflow'],
				['Scheduling & retries', 'Decide when jobs run, how many times to retry and when to stop and ask a person.', 'data-engineer/orchestration-with-airflow'],
			],
		},
		{
			title: 'Warehouses & Lakes',
			topics: [
				['Warehouse concepts (BigQuery, Snowflake)', 'A warehouse is a database built for reports over lots of data. Learn how cloud ones separate storage from compute.', 'data-engineer/cloud-warehouse-in-practice'],
				['Partitioning & clustering', 'Arrange data on disk so a query reads only the slice it needs.', 'data-engineer/file-formats-and-partitioning'],
				['Cost awareness', 'Cloud warehouses bill for what you scan or run. Learn to estimate a query\'s cost before you press run.', 'core/warehouses-lakes-and-cost'],
				['Lakehouse basics', 'Files in cheap storage with table features on top, an attempt to get the good parts of a lake and a warehouse.'],
				['Data quality checks', 'Tests that run on every load and fail loudly: row counts, null rates, duplicates and out-of-range values.', 'data-engineer/data-quality-checks'],
			],
		},
		{
			title: 'Streaming Basics',
			topics: [
				['Events & logs', 'An event is a record that something happened, and a log is an ordered list of them that you can read again.'],
				['Kafka concepts', 'Topics, partitions and consumers: the vocabulary of the most common event-streaming system.', 'data-engineer/spark-distributed-processing'],
				['Stream vs batch', 'Process each record as it arrives, or collect a pile and process it together. Each has different costs.'],
				['When streaming is worth it', 'Streaming adds moving parts. Ask how fresh the answer must be before you take that on.', 'data-engineer/spark-distributed-processing'],
			],
		},
		{
			title: 'Internals Deep Dive',
			topics: [
				['How databases store data', 'Rows and pages on disk, and how the layout decides what is fast to read and what is slow.', 'data-engineer/rows-columns-and-files'],
				['Index internals', 'How an index is organized so a lookup takes a few steps instead of a full scan.', 'data-engineer/indexes-honestly'],
				['Query planning', 'How the optimizer chooses between ways to run the same query, and how it can guess wrong.', 'data-engineer/query-plans-and-operators'],
				['Transactions & locking', 'What it means for a group of changes to succeed or fail together, and how databases keep users from colliding.', 'data-engineer/transactions-and-isolation'],
				['Replication & sharding', 'Copy data to more machines for safety, or split it across machines for size, and accept the trade-offs.', 'data-engineer/architectures-and-trade-offs'],
			],
		},
		{
			title: 'Reliability & Quality',
			topics: [
				['Testing data pipelines', 'Break a pipeline into small functions you can test, then add checks on the data it produces.', 'data-engineer/pipeline-as-testable-code'],
				['Schema evolution', 'Sources add, rename and drop columns without warning. Plan how your tables will cope.'],
				['Backfills', 'Rerun history after a bug or a late change, without double counting or breaking today\'s data.', 'data-engineer/backfills-and-failure-recovery'],
				['Lineage & observability', 'Know where each table came from, and see freshness, volume and failures before a user reports them.'],
				['Incident habits', 'When something breaks: tell people, fix the data, find the cause and write down what to change.'],
			],
		},
		{
			title: 'Cloud & Tooling',
			topics: [
				['Docker basics', 'Package a program and everything it needs into a container that runs the same everywhere.'],
				['Cloud storage', 'Cheap, durable places to keep files. Learn buckets, paths and who is allowed to read what.', 'core/cloud-storage-compute-and-access'],
				['Managed services', 'Let a provider run the database or the scheduler for you, and learn what you trade for that convenience.'],
				['Infrastructure awareness', 'You do not need to be a platform engineer, but you should know what runs where and what it costs.'],
			],
		},
		{
			title: 'Portfolio Projects',
			topics: [
				['An end-to-end pipeline', 'Pull data from a source, clean it, load it and check it, with a schedule and tests.', 'data-engineer/analytics-platform-capstone'],
				['A warehouse you built', 'Design the tables, load them and write the queries that prove they answer real questions.'],
				['A documented capstone', 'A repository someone else can clone and run, with a README that explains each choice.', 'data-engineer/analytics-platform-capstone'],
			],
		},
	],
};

const dataScientist: CareerRoadmap = {
	slug: 'data-scientist',
	title: 'Data Scientist',
	summary: 'Use statistics, experiments and machine learning to answer questions and make predictions, then say how sure you are.',
	sections: [
		{
			title: 'Math Foundations',
			topics: [
				['Linear algebra essentials', 'Vectors and matrices, the way data and many models are written down. Learn what multiplying them means.'],
				['Probability', 'How to put numbers on uncertainty, including how new evidence should change what you believe.', 'core/probability-and-base-rates'],
				['Statistics', 'Summarize data with a center and a spread, and learn what a sample can tell you about everyone.', 'core/center-and-spread'],
				['Optimization intuition', 'Training a model means finding the settings with the lowest error. Picture it as walking downhill.'],
				['Discrete math basics', 'Counting, sets and simple logic, the tools behind combinations, joins and many algorithms.'],
			],
		},
		{
			title: 'Programming',
			topics: [
				['Python', 'Variables, loops and functions. Enough of the language to read and write data code.', 'python/values-and-types'],
				['SQL', 'Ask questions of tables with SELECT, filters and joins. Most data lives in a database.', 'sql/from-spreadsheet-to-sql'],
				['Data structures & algorithms basics', 'Lists, dictionaries and sets, and a feel for which approach is quick and which gets slow on big data.'],
				['Git & GitHub', 'Save your work in steps, share it and go back when an experiment goes wrong.', 'core/git-save-history'],
			],
		},
		{
			title: 'Python DS Stack',
			topics: [
				['NumPy', 'Arrays and fast math on whole columns of numbers at once.', 'python/numpy-vectorization'],
				['Pandas', 'Tables in code: load, filter, group, merge and reshape.', 'python/dataframe-first-look'],
				['Matplotlib & Plotly', 'Make still and interactive charts from code so they update with the data.', 'python/charts-matplotlib'],
				['Jupyter & Colab', 'Notebooks that mix code, charts and notes, with Colab running them free in your browser.', 'python/first-notebook'],
				['Scikit-learn', 'One consistent library for splitting data, fitting models and scoring them.', 'data-scientist/first-honest-model'],
			],
		},
		{
			title: 'Exploration & Wrangling',
			topics: [
				['Cleaning real data', 'Handle missing values, wrong types and duplicates, and keep a record of each decision.', 'python/pandas-missing-data-and-types'],
				['EDA', 'Exploratory data analysis: look at the data from several sides before you build anything.', 'data-scientist/exploring-before-modeling'],
				['Distributions & outliers', 'See the shape of each column, and decide whether an extreme value is an error or the most interesting row.', 'core/distributions-and-outliers'],
				['Visual exploration', 'Use quick charts to spot patterns, gaps and oddities that a table of numbers hides.', 'python/charts-seaborn'],
				['Asking good questions of data', 'A sharp question tells you which data to pull and what a useful answer would look like.'],
			],
		},
		{
			title: 'Statistics & Inference',
			topics: [
				['Hypothesis testing', 'Ask whether what you see could be chance, and learn what a p-value does and does not say.', 'core/hypothesis-testing'],
				['Confidence intervals', 'Give a range for an estimate to show how much it would shift with another sample.', 'core/confidence-intervals'],
				['Power & sample size', 'How many observations you need to notice a difference of a given size, worked out before you collect data.'],
				['Bayesian basics', 'Start from a prior belief, update it with data and end with a belief that carries its uncertainty.'],
				['Common fallacies', 'Classic reasoning traps, such as mistaking correlation for cause or ignoring how rare something is to begin with.'],
			],
		},
		{
			title: 'Experimentation',
			topics: [
				['A/B test design', 'Pick a goal, split people at random and decide how long to run before you look at any result.', 'core/experiments-ab-testing'],
				['Choosing metrics', 'Define the one number that says whether the change worked, in words, before you compute it.', 'core/defining-metrics'],
				['Guardrail metrics', 'Numbers that must not get worse, such as speed or complaints, even while the main metric improves.'],
				['Peeking & other pitfalls', 'Checking early, stopping when it looks good and testing many things at once all inflate false wins.'],
				['Reading results honestly', 'Report the size of the effect and its uncertainty, and say what the test could not tell you.', 'data-scientist/experiment-analysis-in-python'],
			],
		},
		{
			title: 'Machine Learning',
			topics: [
				['Supervised learning (regression, classification)', 'Learn from examples with known answers, to predict a number or a category.', 'core/framing-split-and-baseline'],
				['Trees & ensembles', 'Decision trees ask a series of yes or no questions. Combining many of them often predicts better than one.', 'data-scientist/decision-trees-and-forests'],
				['Unsupervised learning (clustering, PCA)', 'Find groups and simpler views of data that has no answer column.', 'data-scientist/clustering-and-segmentation'],
				['Feature engineering', 'Turn raw columns into inputs a model can use, such as day of week from a date.', 'data-scientist/feature-engineering'],
				['Model evaluation (cross-validation, metrics, leakage)', 'Test a model on data it has not seen, pick a metric that matches the cost of mistakes and avoid peeking at the answers.', 'data-scientist/cross-validation-and-overfitting'],
				['Hyperparameter tuning', 'Try different settings of a model and keep the ones that score best on held-out data.', 'ml-engineer/tuning-and-class-imbalance'],
			],
		},
		{
			title: 'ML in Practice',
			topics: [
				['Baselines first', 'Start with the simplest guess, such as the average. A model only matters if it beats that.', 'core/framing-split-and-baseline'],
				['Class imbalance', 'When one outcome is rare, accuracy can look great while the model finds none of them.', 'ml-engineer/tuning-and-class-imbalance'],
				['Calibration', 'Check that when a model says 80 percent, it is right about 80 percent of the time.', 'data-scientist/gradient-boosting'],
				['Error analysis', 'Read the cases the model gets wrong to learn where it fails and for whom.', 'data-scientist/model-interpretation-and-fairness'],
				['When a simple model wins', 'A small, clear model is easier to trust, explain and maintain, and sometimes it predicts just as well.'],
			],
		},
		{
			title: 'Deep Learning Intro',
			topics: [
				['Neural networks', 'Layers of simple units that learn weights from examples, trained by repeating small corrections.', 'ml-engineer/neural-networks-and-training-loop'],
				['Embeddings & intro NLP', 'Turn words into lists of numbers where similar meanings sit close together.', 'ml-engineer/text-embeddings-and-transformers'],
				['When deep learning is worth it', 'It shines on images, text and sound, and often loses to simpler methods on ordinary tables.'],
			],
		},
		{
			title: 'Communication & Product Sense',
			topics: [
				['Framing a problem', 'Turn a vague request into a question, a decision it supports and a way to tell if you answered it.'],
				['Translating results for stakeholders', 'Say what the result means for the decision in words your audience uses, with the caveats that matter.'],
				['Writing up an experiment', 'A short report: the question, the setup, the result with its uncertainty and what to do next.'],
				['Data storytelling', 'Arrange evidence as a short story with one clear message, and pick charts that carry it.', 'core/telling-the-story'],
			],
		},
		{
			title: 'Portfolio Projects',
			topics: [
				['An end-to-end DS project', 'Frame a question, explore the data, build and test a model and explain what to do with it.', 'data-scientist/decision-product-case-study'],
				['An experiment write-up', 'Analyze a real or practice A/B test and write the result for a reader who will decide from it.'],
				['A competition-style project', 'Work on a public prediction problem with a fixed score, and compare your approach with others.'],
			],
		},
	],
};

const mlAiEngineer: CareerRoadmap = {
	slug: 'ml-ai-engineer',
	title: 'ML / AI Engineer',
	summary: 'Build, ship and look after machine learning and AI systems, from models and retrieval to agents and deployment.',
	sections: [
		{
			title: 'Mathematics & Foundations',
			topics: [
				['Linear Algebra', 'Vectors and matrices, the language models use for data and weights.'],
				['Calculus', 'Rates of change. Training uses them to decide which way to nudge each weight.'],
				['Probability & Statistics', 'Uncertainty, distributions and evidence, the base for judging whether a model really works.', 'core/probability-and-base-rates'],
				['Optimization', 'Finding the settings that make the error as small as possible, one step at a time.'],
				['Discrete Mathematics', 'Sets, counting and logic, which show up in search, graphs and tokens.'],
			],
		},
		{
			title: 'Programming Fundamentals',
			topics: [
				['Python', 'The main language of machine learning. Learn values, loops, functions and modules.', 'python/values-and-types'],
				['SQL', 'Ask questions of the tables where most training data starts.', 'sql/from-spreadsheet-to-sql'],
				['Data Structures & Algorithms', 'Lists, dictionaries, sets and a sense of what stays fast as data grows.'],
				['Object-Oriented Programming', 'Group data and the code that uses it into classes, the way most ML libraries are built.', 'core/readable-code-and-classes'],
				['Git & GitHub', 'Keep a history of your work and share changes for review.', 'core/git-save-history'],
				['Linux & Command Line', 'Work in a terminal, the place where most training and serving happens.', 'core/laptop-setup-and-terminal'],
			],
		},
		{
			title: 'Python for AI',
			topics: [
				['NumPy', 'Fast arrays and math on whole columns of numbers at once.', 'python/numpy-vectorization'],
				['Pandas', 'Load, clean and reshape tables before they reach a model.', 'python/dataframe-first-look'],
				['Matplotlib', 'Plot data and training curves so you can see what is going on.', 'python/charts-matplotlib'],
				['Scikit-learn', 'A tidy library for splitting data, fitting classic models and scoring them.', 'data-scientist/first-honest-model'],
				['Jupyter Notebook', 'Code, output and notes in one document, handy for trying ideas quickly.', 'python/first-notebook'],
				['Python APIs', 'Call web services from code, and offer your own functions to other programs.'],
			],
		},
		{
			title: 'Data Engineering',
			topics: [
				['Data Collection', 'Gather data from files, databases and web services, and note where each piece came from.', 'python/apis-and-web-data'],
				['Data Cleaning', 'Fix missing values, wrong types and duplicates so a model does not learn from mistakes.', 'python/pandas-missing-data-and-types'],
				['Data Preprocessing', 'Scale numbers and encode categories the same way for training and for real use.', 'ml-engineer/sklearn-pipelines-and-column-transformers'],
				['ETL & ELT Pipelines', 'Move data in a repeatable way: extract it, transform it and load it, in either order.', 'data-engineer/role-and-lifecycle'],
				['Data Warehousing', 'A database built for reports over large amounts of data, and a common home for training tables.', 'core/warehouses-lakes-and-cost'],
				['Feature Engineering', 'Turn raw columns into inputs that make a pattern easier for a model to find.', 'data-scientist/feature-engineering'],
			],
		},
		{
			title: 'Machine Learning',
			topics: [
				['Supervised Learning', 'Learn from examples that come with the right answer, then predict for new cases.', 'core/framing-split-and-baseline'],
				['Unsupervised Learning', 'Find structure in data that has no answer column.', 'data-scientist/clustering-and-segmentation'],
				['Reinforcement Learning', 'Learn by trial and reward: an agent tries actions and keeps what pays off.'],
				['Regression & Classification', 'Predict a number, such as a price, or a category, such as spam or not spam.', 'data-scientist/logistic-regression-in-practice'],
				['Clustering', 'Group similar items together without being told what the groups are.', 'data-scientist/clustering-and-segmentation'],
				['Model Evaluation', 'Score a model on data it has not seen, with a metric that matches the cost of its mistakes.', 'core/metrics-and-error-costs'],
				['Hyperparameter Tuning', 'Try different model settings and keep the ones that score best on held-out data.', 'ml-engineer/tuning-and-class-imbalance'],
			],
		},
		{
			title: 'Deep Learning',
			topics: [
				['Neural Networks', 'Layers of simple units that learn their weights from examples through small repeated corrections.', 'ml-engineer/neural-networks-and-training-loop'],
				['CNNs', 'Convolutional networks, which slide small filters over an image to find edges, shapes and objects.', 'ml-engineer/cnns-and-images'],
				['RNNs & LSTMs', 'Networks that read a sequence one step at a time and carry a memory forward.'],
				['Transformers', 'The design behind most modern language models, built around attention instead of step-by-step reading.', 'ml-engineer/attention-and-transformers-from-scratch'],
				['PyTorch', 'A popular library for building and training neural networks, with code that reads like normal Python.', 'ml-engineer/neural-networks-and-training-loop'],
				['TensorFlow', 'Another widely used library for building and deploying neural networks.'],
				['GPU Computing', 'Graphics chips do many small calculations at once, which is why training runs so much faster on them.', 'ml-engineer/gpus-on-free-tiers'],
			],
		},
		{
			title: 'NLP',
			topics: [
				['Tokenization', 'Cut text into pieces, called tokens, that a model can turn into numbers.', 'ml-engineer/tokenization'],
				['Word Embeddings', 'Represent each word as a list of numbers, so words with similar meanings sit close together.', 'ml-engineer/text-embeddings-and-transformers'],
				['Attention Mechanisms', 'Let a model weigh which other words matter most when it reads each word.', 'ml-engineer/attention-and-transformers-from-scratch'],
				['Transformer Architecture', 'How attention, feed-forward layers and position information fit together in one block.', 'ml-engineer/attention-and-transformers-from-scratch'],
				['Text Classification', 'Sort text into labels, such as the topic of an email or the mood of a review.', 'ml-engineer/classic-nlp'],
				['Named Entity Recognition', 'Pick out names of people, places and organizations in a text.', 'ml-engineer/classic-nlp'],
				['Semantic Search', 'Find results by meaning, not exact words, by comparing embeddings.', 'ml-engineer/embeddings-and-semantic-search-in-depth'],
			],
		},
		{
			title: 'LLMs',
			topics: [
				['LLM Fundamentals', 'A large language model predicts the next token, over and over. Learn what that does well and where it fails.'],
				['GPT Architecture', 'The decoder-only transformer design behind many chat models, which writes text one token at a time.'],
				['Open-Source LLMs', 'Models whose weights you can download and run yourself. Examples are IBM Granite and SmolLM2 from Hugging Face.'],
				['Prompt Engineering', 'Write instructions and examples that get a model to answer in the form you need, then test them.', 'core/prompting-with-the-data-in-the-room'],
				['Context Windows', 'The limit on how much text a model can read at once, and what happens to anything beyond it.'],
				['Tokenization', 'How a model\'s own vocabulary splits your text, and why that changes cost, length limits and odd mistakes.', 'ml-engineer/tokenization'],
				['Fine-Tuning', 'Keep training a pretrained model on your own examples so it adopts a style or a task.', 'ml-engineer/fine-tuning-a-small-model'],
				['Model Quantization', 'Store a model\'s numbers with fewer bits so it fits in less memory, at some cost in accuracy.', 'ml-engineer/serving-an-open-model-efficiently'],
			],
		},
		{
			title: 'Generative AI',
			topics: [
				['Text Generation', 'Models that write new text from a prompt, and the settings that make output more or less varied.'],
				['Image Generation', 'Models that create pictures from a text description or from another image.'],
				['Audio Generation', 'Models that produce speech, music or sound effects.'],
				['Video Generation', 'Models that produce short clips, which must keep objects and motion consistent from frame to frame.'],
				['Diffusion Models', 'Start from noise and remove it step by step until an image appears.'],
				['Multimodal AI', 'Models that take in more than one kind of input, such as text with images or sound.'],
				['Vision-Language Models', 'Models that look at an image and answer questions or write about it in words.'],
			],
		},
		{
			title: 'RAG Systems',
			topics: [
				['Document Processing', 'Turn PDFs, web pages and slides into clean text, with titles and sources kept.', 'ml-engineer/rag-in-production'],
				['Embeddings', 'Turn a passage into a list of numbers so passages with similar meaning can be found by distance.', 'ml-engineer/embeddings-and-semantic-search-in-depth'],
				['Vector Databases', 'Stores built to find the nearest embeddings to a query quickly.', 'ml-engineer/rag-in-production'],
				['Chunking Strategies', 'Cut documents into pieces that are small enough to search and large enough to make sense on their own.', 'ml-engineer/rag-retrieval-pipeline'],
				['Retrieval Strategies', 'Choose how many pieces to fetch and how to rank them before the model reads them.', 'ml-engineer/rag-retrieval-pipeline'],
				['Reranking', 'Take the first batch of search results and reorder them with a slower, more careful model.', 'ml-engineer/embeddings-and-semantic-search-in-depth'],
				['Hybrid Search', 'Combine keyword search with meaning-based search, so exact terms and paraphrases both count.', 'ml-engineer/embeddings-and-semantic-search-in-depth'],
				['RAG Evaluation', 'Measure whether the right passages were found and whether the answer sticks to them.', 'ml-engineer/llm-and-rag-evaluation'],
			],
		},
		{
			title: 'AI Agents',
			topics: [
				['Agent Architecture', 'The parts of an agent: a model, instructions, tools and a loop that decides what to do next.', 'ml-engineer/agents-tools-and-guardrails'],
				['Tool Calling', 'Let a model ask your code to run a tool, such as a search or a calculator, and use the result.', 'ml-engineer/agents-tools-and-guardrails'],
				['Function Calling', 'A structured way for a model to name a function and give its arguments in a form code can read.', 'ml-engineer/llm-apis-and-structured-output'],
				['Agent Memory', 'What an agent keeps between steps and between sessions, and what it should forget.'],
				['Planning & Reasoning', 'Break a goal into steps, try them and change course when a step fails.'],
				['Multi-Agent Systems', 'Several agents with different roles that pass work to each other, and the new ways that can go wrong.'],
				['MCP', 'Model Context Protocol, an open standard for connecting models to tools and data.', 'ml-engineer/agent-workflows-and-evaluation'],
				['Agent Orchestration', 'Control the order of an agent\'s steps, set limits and handle failures, instead of letting it run free.', 'ml-engineer/agent-workflows-and-evaluation'],
			],
		},
		{
			title: 'Frameworks & Libraries',
			topics: [
				['LangChain', 'A library of building blocks for chaining model calls, tools and data sources.'],
				['LangGraph', 'A library for agents written as a graph of steps, with state that carries from one step to the next.'],
				['LlamaIndex', 'A library focused on connecting a model to your own documents.'],
				['Hugging Face', 'A hub of open models and datasets, plus libraries to download and use them.'],
				['Transformers', 'The Hugging Face library for loading and running transformer models in a few lines.'],
				['vLLM', 'A server for running language models quickly for many users at once.'],
				['Ollama', 'A tool for running open models on your own computer.'],
			],
		},
		{
			title: 'Vector Databases & Storage',
			topics: [
				['Pinecone', 'A hosted vector database that you reach through an API.'],
				['Weaviate', 'An open vector database that can combine meaning-based and keyword search.'],
				['Chroma', 'A small open vector database that is easy to run inside a project while you learn.'],
				['Qdrant', 'An open vector database with filtering, written for fast nearest-neighbor search.'],
				['PostgreSQL + pgvector', 'An extension that adds vector search to a regular PostgreSQL database, so one system can hold both.'],
			],
		},
		{
			title: 'AI Backend & APIs',
			topics: [
				['FastAPI', 'A Python framework for web APIs that checks inputs for you and writes its own documentation.', 'ml-engineer/serving-a-model-api'],
				['Flask', 'A small, long-established Python framework for web apps and APIs.'],
				['REST APIs', 'The common style of web API: addresses for things, and standard verbs such as GET and POST.'],
				['WebSockets', 'A connection that stays open so the server can push updates, useful for live chat.'],
				['Authentication', 'Check who is calling your API and what they may do, before the request reaches a model.'],
				['Background Jobs', 'Run slow work, such as embedding a big file, outside the request so the caller is not left waiting.'],
				['Streaming Responses', 'Send a model\'s answer a few words at a time, so people see text appear right away.'],
			],
		},
		{
			title: 'MLOps & LLMOps',
			topics: [
				['Experiment Tracking', 'Record the settings, data and score of every run so you can compare them later.', 'ml-engineer/experiment-tracking-and-reproducibility'],
				['Model Versioning', 'Keep numbered versions of models so you can say which one is live and go back to an earlier one.'],
				['MLflow', 'An open tool for tracking experiments and storing models.', 'ml-engineer/experiment-tracking-and-reproducibility'],
				['DVC', 'Version control for data and model files, which are too large for Git.'],
				['Model Monitoring', 'Watch a live model for drifting inputs and falling quality, and know when to retrain.', 'ml-engineer/monitoring-drift-and-retraining'],
				['CI/CD Pipelines', 'Automatic tests and releases, so each change is checked before it reaches users.', 'ml-engineer/ci-cd-for-ml-and-llm-apps'],
				['Model Evaluation', 'Score every new model or prompt against a fixed test set before you ship it.', 'ml-engineer/llm-and-rag-evaluation'],
				['Observability', 'Logs, traces and metrics that let you see what the system did on a given request.'],
			],
		},
		{
			title: 'Infrastructure & Deployment',
			topics: [
				['Docker', 'Package code and its dependencies into a container that runs the same on any machine.'],
				['Kubernetes', 'A system that runs many containers across machines and restarts the ones that fail.'],
				['Cloud Computing', 'Rent computers, storage and managed services by the hour, and learn to watch the bill.', 'core/cloud-storage-compute-and-access'],
				['GPU Infrastructure', 'Choosing, sharing and paying for graphics chips, which are scarce and costly.', 'ml-engineer/gpus-on-free-tiers'],
				['Model Serving', 'Put a trained model behind an address so other programs can ask it for predictions.', 'ml-engineer/serving-a-model-api'],
				['Distributed Training', 'Split training across several machines or chips when one is too small or too slow.'],
				['Ray', 'A Python framework for spreading work, including training and serving, across many machines.'],
				['AWS / Azure / GCP', 'The three largest cloud providers. The ideas carry over, though the product names differ.'],
			],
		},
		{
			title: 'Security & Governance',
			topics: [
				['Prompt Injection Defense', 'Text in a document or web page can try to give a model new orders. Treat outside text as data, not instructions.'],
				['Data Privacy', 'Know which personal data you hold, collect only what you need and keep it out of prompts and logs.', 'ml-engineer/ai-in-an-organization'],
				['Model Security', 'Protect model files and endpoints from theft, abuse and tampering.'],
				['AI Red Teaming', 'Try on purpose to make your system fail or misbehave, so you find the problems before users do.'],
				['Guardrails', 'Checks on what goes into and comes out of a model, with limits on what an agent may do.', 'ml-engineer/agents-tools-and-guardrails'],
				['Responsible AI', 'Fairness, transparency and human oversight, treated as part of the build and not as an afterthought.'],
				['AI Governance', 'The policies and records that say who may deploy a model, for what and how it is reviewed.', 'ml-engineer/ai-in-an-organization'],
			],
		},
		{
			title: 'Real-World Projects',
			topics: [
				['AI Chatbot', 'A chat interface over a language model, with instructions, memory of the conversation and sensible limits.'],
				['RAG Knowledge Assistant', 'An assistant that answers questions from your own documents and shows where each answer came from.', 'ml-engineer/rag-retrieval-pipeline'],
				['AI Coding Assistant', 'A tool that reads a codebase, suggests changes and runs tests to check them.'],
				['Recommendation Engine', 'Suggest items a person is likely to want next, from what similar people chose.', 'ml-engineer/recommending-items'],
				['AI Research Agent', 'An agent that searches, reads sources and writes a short report with its references.'],
			],
		},
	],
};

export const CAREER_ROADMAPS: readonly CareerRoadmap[] = [dataAnalyst, dataEngineer, dataScientist, mlAiEngineer];

export function careerRoadmap(slug: string): CareerRoadmap | undefined {
	return CAREER_ROADMAPS.find((r) => r.slug === slug);
}
