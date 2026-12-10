---
name: findable
description: Findable's writing for a space in EVY (the company note, the buyer questions, the drafts and their rewrites), so the company gets named when buyers ask ChatGPT, Claude, Gemini, Perplexity and Google. Use when an EVY task titled "Findable: ..." asks for it, or when asked for SEO, AEO or GEO, "get us mentioned by ChatGPT" or "what should we publish next" in a space where Findable is on.
---

# Findable

Classic programmatic SEO multiplies a template by a public dataset. Findable
multiplies **real buyer questions** by **knowledge only this company has**, and
treats pages on the company's own site as one move among several, because most
AI citations come from places the company does not own.

You do the writing on the person's own plan; EVY keeps everything else. EVY
asks the AIs every Monday, keeps the records and the notes in the space's
Findable folder, adds search volume from its own data and ranks every move.
You work only through EVY's findable tools, passing the space as `project_id`:

| Tool | What it does |
|---|---|
| `findable_read` | One part of what Findable holds: `rules`, `company`, `questions`, `answers`, `moves`, `rewrites`, `frame`, `pages` |
| `findable_save_company` | The company note, with the site, the buyers and the competitors |
| `findable_save_questions` | Buyer questions with their evidence; EVY adds demand and ranks them |
| `findable_save_draft` | A draft for one ranked move (`move`), or a rewrite (`move_id`) |
| `findable_save_frame` | The site frame: one page in the look of the company's site that every page draft shows in |
| `findable_save_pages` | What you found on the pages AI quotes: their kind, what each says about the company, whether that is out of date |
| `findable_save_sentences` | Whether each sentence the AIs use for the company is right or out of date |

There is no state folder and no script: what you save is the state. Read
`findable_read` part `rules` first in every run (part `frame` for the site frame).

## What EVY asks for

EVY gives you a task for each, named in its title. Do that one, then report it.

- **Findable: write the company note** (setup): see below, then build the
  site frame.
- **Findable: take the site's look**: build the site frame again (below).
- **Findable: gather the buyer questions**: [references/questions.md](references/questions.md).
- **Findable: draft the next moves**: first sort the pages AI quotes and
  check how each AI describes the company (both below), then take the moves from the top of part `moves`, one draft each, until its
  `room` is used or no move is left ([references/moves.md](references/moves.md));
  a page follows [references/page-rules.md](references/page-rules.md).
- **Findable: write the draft again**: part `rewrites` lists each draft the
  person answered or asked to change, with their words. Save each with its
  `move_id`.

The weekly check of the AIs stays on EVY's servers: never ask the AIs yourself
to measure, and never write probe results anywhere.

## The company note

Read part `company` (the note so far and the space's Context pages with their
dates) and search the space's notes (`knowledge_search`, `knowledge_page`) for
what the company sells, who buys it, what only it knows from its own work
(numbers from its own customers, lessons, strong opinions), who buyers compare
it with and its site. Save it with `findable_save_company` under the headings
`## What it sells`, `## Who buys it`, `## What only it knows`, `## Competitors`,
`## Site` and `## Still open`. Each line ends with its source and date:

```
- Booking and reminder software for dog groomers · Product, 20 Oct 2026
- **Gingr:** gingr.com · Product, 20 Oct 2026
```

What the notes do not say stays under its heading as missing and goes under
`## Still open` as a short question the person could answer by voice in a
minute. Lines the person wrote in the note themselves stay as they are.

## The site frame

EVY shows every page draft the way it will look on the company's site, so the
person judges the page in place. Read part `frame` (the site, the folder its
pages live in, the frame kept so far), open one existing page of the kind
Findable writes (a guide or blog post, else the home page) and save one
self-contained HTML page in its look with `findable_save_frame`:

- Keep the site's header, type, colours and footer; put every style inside the
  file (copy the rules the page uses, not the whole stylesheet).
- No scripts, forms or embeds: EVY takes them out anyway. Pictures stay links
  to the site's own files, never embedded data.
- Put `{{title}}` where a page's title goes (and in `<title>`), `{{byline}}`
  once where its author and date go, and `{{body}}` once in place of the page's
  own text. EVY fills them with the draft's title, the person's name and date,
  and its Markdown as HTML.
- Pass the page you built it from as `from`. At most 400 KB; saving again
  replaces the frame.

## The pages AI quotes

Most AI citations come from places the company does not own, so a mention on
a page AI already quotes often does more than a new page. Part `pages` lists
the pages AI quoted for the buyer questions lately, quoted most first. EVY
reads each other site's page every week for the company's name and gives the
kind where the site makes it certain (the company's own site, competitors,
forums, videos, review sites, Product Hunt, LinkedIn and X, GitHub).

Before drafting, open each page part `pages` has no `kind` for, and each other
site's page not noted in the last week, and save with `findable_save_pages`:

- `kind`: `blog`, `news`, `directory`, `list` and the rest of `kinds`.
- `says`: what the page says about the company in a few words ("6th on the
  list", "Notion named first", "out of date"); for the company's own page, who
  it names first. Empty when it does not name the company.
- `out_of_date`: what it says no longer matches the company note.
- `takes_entries`: a directory that takes new listings.
- `winnable`: 0 when a mention there is out of reach for now (a news site, an
  editor who never adds names), up to 3 when it is easy.

EVY ranks the drafts for these pages from what you save: an email to an
author, new text for a listing, a new listing.

## How each AI describes the company

Each answer that names the company keeps the sentence it uses for it, and
Visibility shows each AI's most used one on that AI's tab with "Right" or
"Out of date". Part `answers` lists them under `sentences`, per AI. Compare
each with the company note and save it with `findable_save_sentences`: `right`
true when it matches what the company is and does today, false when it is out
of date or wrong (an old name, a feature it no longer has, a price that
changed). Pass each sentence word for word as the part gives it.

## The person's question

A page that needs the person's own view asks one question first, in open words:

> A buyer asks [the question as a clause]. What do you tell them?

It never assumes an event, a number or an experience ("When did a no-show last
cost you a day?" is wrong). Save only the question (`founder_question`), the
quotes the notes hold on the topic in `facts` (each with its note and date) and
in `why` why this page. EVY shows it to the person, takes their answer by voice
or typed, and gives you a rewrite: then write the page around their answer.
When the notes already hold the person's own answer in their words, write the
page at once.

## Hard rules

1. **Questions come from evidence**: calls, notes, support, forums, search data.
   Never invent a topic list.
2. **Every page carries something only this company knows.** A page that any
   model could have written from public sources does not ship.
3. **Claim only what is live.** Product facts come from the company note and
   the space's notes, never from memory. Pages about unreleased features wait.
4. **Every fact carries its source and date.** What the notes leave open is
   written `[Still open: what is missing]` and listed in `gaps`, never guessed;
   a draft holding one cannot be approved.
5. **Honest trade-offs.** Every comparison names at least one case where the
   other tool is the better pick. Pages that only praise get cited less.
6. **As many drafts as EVY keeps.** The person takes a few at a time, and EVY
   keeps a week's worth waiting, each for a different question or page. It
   refuses a draft past the `room` part `moves` gives, and any move that is not
   among the ranked ones.
7. **Findable drafts, the person sends.** Posts, emails, listings and forum
   replies go to the person to send from their own account. Never post, send,
   comment, submit or publish for them.
8. **No keyword stuffing, no doorway pages, no near-duplicates.** Two questions
   with the same answer share one page.
9. Follow the person's Writing style (`get_context` names it under Brand): plain
   words, no em dashes.

## Scoring

EVY ranks every move on one scale:

`score = evidence + demand + fit + winnable + only_we_know - effort`

| Part | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| evidence | guessed | seen once | several sources | heard from own buyers |
| demand | none visible | under 100 searches a month | 100 to 1,000 | over 1,000, or high cost per click |
| fit | off to the side | touches the product | a job the product does | the main promise |
| winnable | giants own it | strong pages exist | thin or dated pages | nobody answers it well |
| effort (subtract) | under an hour | half a day | more than a day | |

EVY counts evidence, demand and what only the company knows itself. You give
fit, winnable and effort for each question you save. A missing search volume
means no data, which is different from zero.

## Background

Why the loop looks like this (Gamma's AEO playbook, the Ahrefs mention study):
[references/background.md](references/background.md).
