# Moves

EVY ranks every move on one scale (`findable_read` part `moves`), so a
ten-minute reply can beat a new page. Each move has a `key`; save its draft
with `findable_save_draft` and that key. EVY refuses a move that is not among
the ranked ones, and a draft past the `room` the part gives: it keeps a week's
worth waiting for the person, each for a different question or page.

| Move | When it wins | What you save | Who acts |
|---|---|---|---|
| **Answer page** (`page`, `page_type` answer) | A real question nobody answers well, and the person has something to say | A page for the site, or first the person's question | You write, the person approves |
| **Comparison** (`page`, `page_type` comparison) | Buyers weigh the product against a named tool | A page with where the other tool wins | You write, the person approves |
| **Playbook** (`page`, `page_type` playbook) | The company has a how-to it uses itself | The how-to with one worked example | You write, the person approves |
| **Refresh** (`refresh`, `target_url` the page) | A page of the company's own is cited while the answers name others | The whole page again, the answer first | You write, the person approves |
| **Reply** (`reply`, `platform` and `target_url` the thread) | A live thread on Reddit, LinkedIn or YouTube asks the question | A helpful reply that answers first and mentions the product only where it fits | The person posts |

## Choosing

1. A page that contradicts current pricing, features or positioning comes
   first, always: fix its facts as a refresh.
2. Then the first ranked move.
3. Skip any move that needs a claim the product cannot back today: take the
   next one and say why in your report.
4. One good answer from the person can feed a page, a post and a forum reply:
   the facts and quotes you save carry it to the next draft.

## Reading for a draft

- `findable_read` part `answers`: who each AI names for the question, the
  company's place, the pages cited. Write what they leave out.
- part `company`: what only the company knows, and the facts source.
- `knowledge_search` and `knowledge_page` for the person's own words on the
  topic. Every fact you use carries its note and date.
- For a refresh, fetch the live page at `target_url` and keep what is still
  right.

## After the person acts

The person approves, changes or skips each draft in EVY. A change or an answer
to the draft's question comes back to you as a rewrite (`findable_read` part
`rewrites`); a skip has EVY ask you for the next move. EVY records what each
approved page did in the weekly check: there is no log for you to keep.
