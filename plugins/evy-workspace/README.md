# EVY

Get tasks done on autopilot with EVY, a free workspace for you, your team and any AI you connect. This plugin connects Claude to your EVY workspace, so Claude can read your spaces, plans, tasks and notes, and save results where your team sees them.

## What Claude can do with it

- Read your spaces (one per company or area of life), what each is about and where it stands.
- Search your notes and read them in full, with their source and date.
- List and read your tasks, start one and report it when it is done.
- Save finished work as a note, in the folder you name if you like, add a task, save a plan with steps, and record a decision.
- Edit a note, and read and answer the comments on it.

Claude asks before it changes anything that cannot be undone.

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
