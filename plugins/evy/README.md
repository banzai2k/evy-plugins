# EVY for Claude Code

EVY's plugin connects Claude Code to EVY, the planner that holds your spaces, goals and tasks.

- **At the start of each session** in a folder linked to one of your EVY spaces, Claude reads that space's open tasks, your standing instruction, recent decisions and where the space stands. Sessions in other folders start as usual.
- **EVY's tools** (an MCP server) let Claude claim and finish tasks, ask you something, add work, record your decisions and keep the space's progress summary current. Everything shows in EVY at once.
- **After every turn** in such a folder, EVY gets what you and Claude said since the last turn (your messages and Claude's answers, never tool output or file contents) and writes what moved into the space's Updates note: one dated line per development, credited, newest first. Most turns bring no news and add nothing. It runs in the background and never holds up the turn.
- **Before each message you send**, Claude is told what is new in EVY for the space since the session last heard: tasks the session made, claimed or started that changed state (started by EVY's runner, done, needs you, blocked), lines other sessions, the chat or agents added to the Updates note, and notes people changed. A turn you did not type (a finished sub-session or background task woke Claude) hears the same news at its first tool call, and EVY's tools add it to their answers, so each item arrives once whichever way comes first.
- **Plans live in EVY.** A plan with steps for later sessions goes into EVY with `add_plan`: one task per step, chained, and a Plan document EVY draws from them. Each step has a start line ("Start EVY task N3 (<id>)") to paste into any agent. A step built from a design carries it as files any agent can read, never only a link to a page the person alone can open.
- **On a task Claude claimed**, Tasks shows whether the session is working, or waiting on you since its last turn ended, and the opened task shows the step it is on and its checklist as it works (from Claude Code's tool calls: the step's name and the file or command it touches, never what it read or wrote). A claim with no sign of its session for a day goes back to To do, so another session can take it.
- **When EVY needs a newer plugin**, the session's start says so in one line. EVY Desktop updates the plugin by itself.
- **Posts with files from this Mac** (ST2): `evy-post-upload check --for linkedin,x <file>...` names any picture, video or PDF a channel cannot take (size, video length, pictures per post), and `evy-post-upload send --for linkedin,x <file> <upload_url>...` sends each file to the one-time address `save_post` or `change_post` gave, with a progress line. Claude Code puts the plugin's `bin` on the PATH; the skill says when to use it, a folder of files included.
- **Financial models** (FM6): the `models` skill says when to build a model instead of a table, how EVY reads its file (an Inputs sheet with named cells, scenarios, a Checks sheet), and how to check it with `skills/models/evy_model.py`, which computes it with IronCalc, the engine of EVY's model page, so the numbers Claude reports are the ones you see. `read_model` and `set_model_input` read a model EVY keeps and change its inputs.
- **Writes into a space folder are refused** (TU1): EVY's copy of the notes (`00 Start here.md` and the numbered folders), `01 Assets`, the topic folders and anything else in a space folder EVY made, and an older `Knowledge` or `Private notes` folder. A run keeps its working files in its run folder outside the space folder and names the ones to keep as outputs in its report, and EVY files them. A git repository inside a space folder stays open, and EVY's own tools are never refused.

EVY keeps what agents write short: a progress summary holds at most 150 words, a decision 40, and the context a session starts with fits a fixed budget, so it reads the same after a year as after a week.

## What EVY's tools can do

Most of EVY's tools read your workspace or add to it. A few change what is already there, a few reach other people, one spends money, and three can lead to a social post going out from your account.

**Read only.** These change nothing: `get_context`, `list_spaces`, `list_tasks`, `get_task`, `knowledge_search`, `knowledge_page`, `note_threads`, `read_model`, `list_posts`, `show_schedule`, `suggestion_news`, `findable_read`, `crm_find`, `crm_record`, `outreach_find`, `report_rules`, `help_search` and `help_page`.

**Add to your workspace.** These add something new.
- `save_note` saves a new note or adds text to the end of one. An addition to a note your space shares waits for your OK, unless the agent is working on a task of yours.
- `add_task`, `add_plan` and `split_task` add tasks and plans, and an agent that runs tasks can start the ones given to it by itself; `record_decision`, `add_lesson` and `record_goal_reading` record a decision, a lesson for the next agent and a goal's latest count; `propose` suggests work for you to accept or decline.
- `save_to_library` fetches a web page you asked to keep and saves it to your Library. `link_folder` adds a folder to the folders a space reads; nothing in the folder moves.
- `bring_email_tasks` turns emails the agent found with its own Gmail access into suggestions only you see, each with a draft reply that waits for you. It sends no email.
- The `findable_save_` tools save Findable's company note, buyer questions and drafts, which wait for your approval.
- `finish_setup` saves your answers to the setup chat and makes your first space, once.

**Change what is there.**
- `edit_note` changes the words of a note when you ask, each change underlined with the agent's reason and an Undo. `suggest_edits` is its older name. In suggest mode nothing changes until you accept each suggestion.
- `save_file_version` saves a new version of a deck, page, table or model, and `set_model_input` changes a model's inputs. Each keeps the version before in the note's history.
- `move_notes` moves notes into another folder when you ask.
- `claim_task` marks a task as started by the agent; if another run was on it, that run stops. `update_task` changes a task's notes, checklist, day, status or who does it. `report` saves a task's result, in place of one reported earlier, and marks it done or blocked, `ask` puts a question to you on a task, and `hand_to_mac` moves a task from your EVY box to your Mac. None of them ticks off a task that is yours to do.
- `comment` adds a note to a task's thread, `update_progress` rewrites the space's progress summary, and `resolve_note_thread` marks a note's comment thread as settled.
- `change_post` changes a social post's words, checklist or files, and can take files off the post. A change takes your Ready to post OK off what changed and takes a booked post out of the schedule, unless you told the agent that the changed post is ready. The same goes for a post changed with `edit_note` or `save_note`.

**Reach other people.**
- `comment_on_note` and `reply_in_note_thread` write in a note's comment thread, and a question left with `edit_note` opens one. EVY tells the people the thread concerns, by email and phone notification.
- `answer_suggestion_ask` passes your answer to a teammate who asked about a task you suggested to them, and may notify their phone. The tool tells the agent to send only what you said or approved.
- `report` can reach a teammate: when the finished task was holding up one of theirs, EVY tells them by phone notification that they can start.
- `ask_for_story` asks you for your own story on a Talk card. EVY then writes the drafts it feeds and posts or sends only the ones you approve.
- In a space you share, its members see what the agent saves there, as they would if you saved it yourself.

**Spend money.** `make_image` makes a picture with your own OpenRouter or OpenAI key, or in a space with Studio on, billed per image to the space.

**Keep the CRM.** `crm_save`, `crm_move`, `crm_same_person` and `crm_undo` change a space's people, companies and pipelines, where the CRM is on. Every change is kept with who made it and can be undone. An agent that works alone never writes over what you wrote; EVY suggests it to you instead. They send nothing to anyone.

**Prepare Outreach.** `outreach_draft`, `outreach_campaign`, `outreach_rewrite`, `outreach_answer_draft`, `outreach_stop` and `outreach_undo` draft campaigns and replies, change words that have not gone out, and pause or stop, where Outreach is on. None of them sends, approves or launches: a message goes out only after you say yes to it in EVY. An agent that works alone may only draft.

**Publish social posts.** `save_post` saves a post as a draft. `book_posts`, and `save_post` with a time, put ready posts into your posting schedule. At the booked time EVY posts it on LinkedIn or X from your own account, if you connected that account and chose EVY to post that channel; otherwise EVY reminds you to post it yourself. A post can be booked only once it has your Ready to post OK and its Before posting list is ticked. You give that OK in EVY, or by telling the agent that the post is ready, and EVY's tools tell the agent to book only when you say so.

EVY's tools delete no notes, tasks, spaces or accounts, spend no money apart from `make_image`'s pictures and change no one's access: they invite nobody, share nothing new and leave sign-ins as they are. They send no email or messages in your name.

## Setup

EVY Desktop installs and connects the plugin during setup. By hand:

```
claude plugin marketplace add banzai2k/evy-plugins
claude plugin install evy@evy
```

The plugin reads this Mac's agent token from the file EVY Desktop writes when it pairs the Mac (`~/Library/Application Support/EVY/Runner/.env`; EVY for Windows and a server keep it in `~/.evy/runner/.env`); no token is stored in Claude Code's settings. Set your EVY address in `/config` if it differs from the default.

## Codex

`codex/setup.sh` gives Codex the same tools and hooks in `~/.codex/config.toml`, and EVY's skills (`evy` and `evy-models`) in its skills folder. Codex runs hooks only after you trust them in `/hooks`.
