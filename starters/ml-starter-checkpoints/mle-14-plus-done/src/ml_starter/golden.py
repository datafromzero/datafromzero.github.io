"""The golden questions of lesson MLE10 and the development questions of lesson MLE9, as data, with the three checks of MLE10.

Each question is (question, lesson that holds the answer, phrases of that lesson that hold it, patterns an answer must match, all of them).
The 16 development questions are the ones that may be used to choose a setting; the 16 golden questions choose nothing: they only say yes or no to a change.
"""

import re

GOLD = [
    ('Why does a NOT IN list that holds a NULL return no rows?', 'null-handling', ['When the list holds a NULL, a value that is not in it gets NULL, not true'], ['NULL', 'not true|unknown|no rows|nothing|none']),
    ('Do aggregate functions such as AVG count missing values?', 'null-handling', ['Most aggregate functions skip NULL', 'Most SQL aggregate functions ignore NULL'], ["skip|ignore|not count|do not count|don't count"]),
    ('In which order does SQL work through the clauses of a query?', 'group-by-having', ['SQL works through the clauses in this order: FROM, WHERE, GROUP BY'], ['(?s)FROM.*WHERE.*GROUP BY']),
    ('What does every group become after GROUP BY?', 'group-by-having', ['every group becomes one row', 'turns every group into a single row'], ['(one|single) row']),
    ('What does the ON condition of a join name?', 'inner-join', ['ON names the key on each side'], ['key']),
    ('Is JOIN on its own the same as INNER JOIN?', 'inner-join', ['JOIN alone means the same as INNER JOIN'], ['same|yes']),
    ("What goes in the right table's columns when a row of a LEFT JOIN finds no match?", 'left-join-anti-join', ['with NULL (an empty value, S4) in every column of the right table'], ['NULL']),
    ('What does a RIGHT JOIN keep that an inner join drops?', 'left-join-anti-join', ["RIGHT keeps the right table's unpaired rows"], ['right']),
    ('What does PARTITION BY do inside OVER?', 'window-functions', ['it fences the rows into blocks', 'PARTITION BY picks the block'], ['block|fence|split|divide|group|partition']),
    ('Which rows does the default frame cover when OVER has an ORDER BY?', 'window-functions', ["With an ORDER BY and nothing else, the frame runs from the block's first row to the current row", 'from the first row to the current row, ties included'], ['(?s)first row.*current row']),
    ('How do you add a second step after the first step of a CTE?', 'ctes', ['After a comma, the next step is defined the same way', 'commas separate the steps'], ['comma']),
    ('How do you debug one step of a chain of CTEs?', 'ctes', ['point the last SELECT at one step and run it'], ['last SELECT|one step']),
    ('Does date_trunc round to the nearest month?', 'dates-and-time', ['It cuts down, never up'], ['down|never up|not round|\\bno\\b']),
    ('What does the isodow function return?', 'dates-and-time', ['isodow (the weekday number, Monday = 1 to Sunday = 7)'], ['weekday|Monday']),
    ('Which test should come first in a CASE when two tests overlap?', 'case-expressions', ['write the strictest test first'], ['strict']),
    ('What does the ELSE branch of a CASE give?', 'case-expressions', ['An optional ELSE gives the value for a row that none of the tests accepts'], ["none of the tests|no test|no WHEN|otherwise|any other|every other|not match|doesn't match|does not match"]),
]

DEV = [
    ('Why does WHERE customer_id = NULL never return a row?', 'null-handling', ['= NULL is NULL for every row', 'test it with IS NULL, never with'], ['IS NULL']),
    ('Which function replaces a missing value with a default?', 'null-handling', ['COALESCE(x, d) returns the first'], ['COALESCE']),
    ('What is the difference between WHERE and HAVING?', 'group-by-having', ['HAVING runs after the groups are built', 'WHERE runs before any group exists', 'They run at different moments'], ['before', 'after']),
    ('How many orders does store 2 have in all?', 'group-by-having', ['store 2 has 716'], ['716']),
    ('What happens to a row that has no partner in an inner join?', 'inner-join', ['Only paired rows are returned', 'drops the rows that found no pair', 'A row with no partner, or with an empty key, is missing'], ['drop|missing|not (be )?(returned|included|kept)|disappear|removed|excluded|left out|no row']),
    ('If a key repeats on both sides, how many rows does a join return?', 'inner-join', ['gives a × b rows'], ['a ?[×x*] ?b|product|multipl']),
    ('How do I find customers who never placed an order?', 'left-join-anti-join', ['To list the rows of one table that have no partner', 'ANTI JOIN gives the left rows with no match'], ['LEFT JOIN|ANTI JOIN']),
    ('Why did my LEFT JOIN lose the unmatched rows after I added a WHERE on the right table?', 'left-join-anti-join', ['On an unpaired row o.status is NULL', 'ON decides which rows pair', 'so the row leaves'], ['\\bON\\b']),
    ('How can I add a total beside every row without losing rows?', 'window-functions', ['A window function keeps every row'], ['OVER|window']),
    ('Can I filter on the result of a window function in WHERE?', 'window-functions', ['Windows run after WHERE and HAVING'], ["cannot|can't|CTE|not"]),
    ('What is a CTE?', 'ctes', ['A CTE (common table expression) gives one step of a query a name'], ['name']),
    ('Does a CTE stay in the database after the query ends?', 'ctes', ['It lives for one statement', 'The name lasts for this one statement'], ['\\bno\\b|not|only|one statement']),
    ('How do I get the first day of the month of a timestamp?', 'dates-and-time', ["date_trunc('month', x) cuts a timestamp back to the start of its month"], ['date_trunc']),
    ('Why does BETWEEN miss orders placed on the last day of a month?', 'dates-and-time', ['A date written alone means the start of that day', 'the BETWEEN version is short by the 9 orders'], ['00:00|start of (that|the) day|midnight|time']),
    ('What does CASE return when no WHEN is true and there is no ELSE?', 'case-expressions', ['a row that matches no WHEN gets NULL'], ['NULL']),
    ('Which WHEN wins when two tests are both true?', 'case-expressions', ['stops at the first one that is true', 'The first true WHEN wins'], ['first']),
]


def check_one(item, result, chunks):
    """The three checks of one question: a chunk with the answer was found, the answer matches every pattern, a cited source holds the answer."""
    _, _, phrases, patterns = item
    retrieved = any(phrase in chunks[i][2] for _, i in result["found"] for phrase in phrases)
    matches = result["answer"] is not None and all(re.search(pattern, result["answer"], re.I) for pattern in patterns)
    cites = result["valid"] and any(phrase in chunks[result["found"][n - 1][1]][2] for n in result["sources"] for phrase in phrases)
    return retrieved, matches, cites


def passes(answerer, items):
    """For each question, whether the answerer passes all three checks, and the answers themselves."""
    results = [answerer.answer(item[0]) for item in items]
    return [all(check_one(item, result, answerer.chunks)) for item, result in zip(items, results)], results
