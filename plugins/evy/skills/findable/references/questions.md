# Mining buyer questions

The goal is the exact questions buyers ask, in their words, with proof that
they ask them. Save them with `findable_save_questions`; EVY adds the search
volume from its own data, counts evidence and demand, ranks them and keeps the
list as the Buyer questions note in the space's Findable folder.

Read `findable_read` parts `company` and `questions` first: look for new
questions, and give a known one again (in the same words) only with new
evidence. The `searches_read` list says what earlier runs searched; do not
repeat it.

## Sources, best first

1. **The company's own conversations**: sales and customer calls, meeting
   notes, support threads, webinar questions, replies to outreach. These are
   the questions no competitor can see. Find them with `knowledge_search` and
   quote them: `source` "context", `where` the note's exact title (EVY dates it
   as the note).
2. **Objections and "how did you hear about us" answers.**
3. **Forums and communities**: Reddit, Indie Hackers, Hacker News, Quora,
   niche forums, app store and G2 reviews of competitors. Look for repeated
   complaints and the wording people use. Reddit blocks direct reading, so find
   threads with your web search and read what it shows. `url` is the thread
   itself, never a search page.
4. **Search data**: "People also ask" and related searches for the phrasing.
   Give each question a `search_term` (two to five words people type) and a
   `head_term` (the broader term it sits under); EVY looks up both.
5. **What the AIs already answer**: `findable_read` part `answers` lists the
   pages each AI cited last Monday. Those pages are both the competition and
   the outreach list.

Never ask a model for "50 SEO topics". That produces the pages everyone else
already has.

## From complaint to cluster

One repeated complaint usually yields several questions. "X forgets my company
every chat" becomes: how to give X my company context, X versus Y for keeping
context, what to put in a context file, and how this product handles it.
Group them under one main question with the same `job`. Supporting questions
with the same answer fold into the main page as headings.

## What each question carries

- **question**: as a buyer would type or say it.
- **who**: which of the buyers in the company note asks it.
- **job**: the job to be done it belongs to (the cluster), two to four words.
- **evidence**: where it was seen, each piece with its address or note title,
  a short quote and its date. A question without evidence is dropped.
- **fit**, **winnable**, **effort**: your reading, on the scale in SKILL.md.
- **move**: the cheapest move that could win it (answer page, comparison,
  playbook, refresh, reddit reply, outreach).

At most 25 questions per save, the strongest evidence first; pass the searches
you ran in `searches`.

## Refreshing

EVY asks for the questions again once they are a month old. Dig deeper where
the AI answers start naming the company: a cluster that works deserves more
questions.

## The person's own questions

The person can type a question in on Buyer questions. Part `questions` marks
it `added_by_person`: EVY always asks it, so leave it as it is, and never give
it again with other words.
