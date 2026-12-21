---
name: quick-site
description: Publish a quick web page or site for the person when they ask for one ("make me a quick page", "put up a site for this"), with no account needed first. Builds static files, deploys them as a new site on a temporary link the person can claim, or straight to their own Cloudflare or Vercel account when they saved a key. Use only for a new site the person asked for, never to redeploy a live one.
---

# Quick site

Use this when the person asks for a quick page or site. It publishes a **new** site. Never redeploy a site that is already live, and never push code, send, buy or delete anything on the way.

## 1. Choose the path

1. Is a lasting link without any hosting account enough? EVY can share an HTML page note on a public link (the note's Share, "Anyone with the link"). Offer it as the lasting no-account option when the person only wants something to send around, and say which path you chose.
2. A saved `$CLOUDFLARE_API_TOKEN` (see the "Saved already" line in your brief, or ask with `request_secret`): deploy to their Cloudflare account, no claim link.
3. A saved `$VERCEL_TOKEN`: deploy to their Vercel account with `--token "$VERCEL_TOKEN"`, no claim link.
4. Neither: deploy to a temporary account (below). Never ask the person to sign up first.

## 2. Build

Write plain static files in a new folder (`index.html`, CSS, images), no build step unless the person asked for one. Open it once yourself and check it reads well.

## 3. Deploy

Cloudflare, no account (default). Static files go up as a Worker with assets:

```
cd <site folder>
npx wrangler deploy --temporary --assets . --name <short-site-name> --compatibility-date <today>
```

It prints the live `workers.dev` address and a claim URL. Unclaimed after 60 minutes the site is deleted. If the flags differ, read `npx wrangler deploy --help` and developers.cloudflare.com/workers/platform/claim-deployments.

Fallback when Cloudflare fails: `npx netlify deploy --dir . --prod --allow-anonymous` (live URL, claimable within one hour). Vercel without an account: `npx vercel deploy --temporary` (preview and claim URL).

With a saved token: `CLOUDFLARE_API_TOKEN` is read from the environment by `npx wrangler deploy --assets . --name <name> --compatibility-date <today>`. Never print, echo or write the token.

## 4. Hand it over

In the chat reply, show this card, with the real values:

> **Your site is live**
> Live link: <the address>
> **Keep this site**: <claim URL> (opens a page where you sign up or sign in; do this before <time> or the site is deleted)
> Deleted in about 60 minutes if you do not keep it.

With a saved token there is no claim link: say the site is on their own account and give the address.

The claim link is private. It goes only into your reply to the person. Never put it in a note, a task, a report, a comment, a log, a commit or a shared space. In a report, give only the live link and say a claim link was shown in chat.
