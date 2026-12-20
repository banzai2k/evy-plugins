# EVY

Get tasks done on autopilot with EVY, a free workspace for you, your team and any AI you connect. This plugin connects Claude to your EVY workspace, so Claude can read your spaces, plans, tasks and notes, and save results where your team sees them.

## What Claude can do with it

- Read your spaces (one per company or area of life), what each is about and where it stands.
- Search your notes and read them in full, with their source and date.
- List and read your tasks, start one and report it when it is done.
- Save finished work as a note, in the folder you name if you like, add a task, save a plan with steps, and record a decision.
- Edit a note, and read and answer the comments on it.

Claude asks before it changes anything that cannot be undone.

## What each tool can do

EVY's server gives Claude the tools below. Most of them read your workspace or add to it. A few change what is already there, two reach other people, and three can lead to a social post going out from your account. Some appear only once you use their feature: the post tools once Socials is set up in one of your spaces, finish_setup while your setup has not run, and the suggestion tools once a teammate has answered one of your suggestions.

**Read only.** These change nothing: `whoami`, `list_spaces`, `get_context`, `list_tasks`, `get_task`, `knowledge_search`, `knowledge_page`, `note_threads`, `read_model`, `list_posts`, `show_schedule`, `suggestion_news`, `help_search` and `help_page`.

**Add to your workspace.** These add something new and leave what is there as it is.
- `save_note` saves a new note, or adds text to the end of one. An addition to a note your space shares waits for your OK, unless Claude is working on a task of yours.
- `add_task` adds a task, `add_plan` adds a plan whose steps become tasks, and `record_decision` records a decision you made in the chat. You can remove each of them in EVY.
- `save_to_library` fetches a web page you asked to keep and saves it to your Library.
- `finish_setup` saves your answers to the setup chat and makes your first space, once.

**Change what is there.**
- `edit_note` changes the words of a note when you ask. Each change shows underlined with Claude's reason and an Undo, and the note's history keeps every earlier version. In suggest mode nothing changes until you accept each suggestion.
- `set_model_input` changes an input of a financial model when you ask and saves the model as a new version. Its history keeps the version before.
- `claim_task` marks a task as started by Claude. If another agent was running it, that run stops.
- `report` saves a task's result and marks the task done or blocked. It never ticks off a task that is yours to do.
- `comment` adds a short note to a task's thread, and `resolve_note_thread` marks a comment thread on a note as settled. The thread stays readable.
- `change_post` changes a social post's words, its Before posting checklist or its files, and can take files off the post. Any change takes your Ready to post OK off, so you read the post again. A post that has gone out can no longer be changed.

**Reach other people.**
- `comment_on_note` and `reply_in_note_thread` write in a note's comment thread as Claude. EVY tells the people the thread concerns, by email and phone notification. Nobody the note is locked from hears of it.
- `answer_suggestion_ask` passes your answer to a teammate who asked about a task you suggested to them. Claude sends only what you said or approved.
- In a space you share with others, its members see what Claude saves there, as they would if you saved it yourself.

**Publish social posts.** `save_post` saves a post as a draft. `book_posts`, and `save_post` with a time, put ready posts into your posting schedule. At the booked time EVY posts it on LinkedIn or X from your own account, if you connected that account and chose EVY to post that channel. Otherwise EVY reminds you to post it yourself.

## What needs your approval

- A post can be booked only once it has your Ready to post OK and every item on its Before posting list is ticked. You give that OK in EVY, or by telling Claude in the chat that the post is ready. EVY's tools tell Claude to mark a post ready or book it only when you say so in the chat, and to ask you first when anything about the timing is unclear.
- An addition to a note your space shares waits for your OK, unless Claude is working on a task of yours.
- Edits to notes keep an Undo and the note's history. When you ask for suggestions, each one waits until you accept it.

EVY's tools delete no notes, tasks, spaces or accounts, make no payments and change no one's access: they invite nobody, share nothing new and leave sign-ins as they are. They send no email or messages in your name. The only things that leave EVY are the posts you booked and EVY's notices to the people a note's comment thread concerns.

## Getting started

1. Install the plugin from Claude's directory. Claude adds EVY's server at `https://my.evy.so/mcp`.
2. The first time Claude uses EVY, it opens EVY's sign-in. Sign in with Google or your email and press Allow. If you are new, EVY makes your free account, and Claude sets up your space with you.
3. Ask Claude about your work, for example "What's on my plate in EVY this week?"

To have an agent work through your tasks, add EVY's Mac app and connect one such as Claude Code or Codex.

To disconnect, open EVY's Settings, then Security, and disconnect Claude under Signed-in apps.

## What it sends and stores

The plugin contains no code that runs on your computer. It points Claude at EVY's server and nothing else. When Claude calls one of EVY's tools, the call and its answer travel between Claude and EVY's servers in Germany. EVY stores what Claude saves (notes, tasks, plans, decisions, comments) in your workspace, and a record of which app made each change. EVY does not keep your conversation with Claude and does not use your content to train AI models. Sign-in uses OAuth: Claude holds a token that you can revoke at any time in EVY's Settings, under Security.

Privacy policy: https://evy.so/privacy-policy/
Terms: https://evy.so/terms-of-service/
Help: help@evy.so

EVY is made by Helix Studio OÜ, Tallinn, Estonia.
