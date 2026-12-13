# Campaign Link & Tracking QA for Claude

**Your ad is live. Is the click actually being tracked?**

A redirect that drops `?utm_source=...` or `gclid`, a landing page without the Meta Pixel, or `Facebook` vs `facebook` in your UTMs can quietly break attribution. You keep paying, and the reports say "Direct" or "(not set)".

This plugin checks the link the way a real click travels and tells you exactly what to fix, before you spend.

Made by Web Tools Realm · MIT License · Install steps and links are in the repository's main README.

## Commands

| Command | What it does |
|---|---|
| `/campaign-link-qa:check <link>` | Follows the link hop by hop, shows where UTM / gclid / fbclid get dropped, finds tracking tags on the landing page, and scores it out of 100 |
| `/campaign-link-qa:utm-build <landing page>` | Builds clean, lowercase UTM links per channel with GA4-friendly mediums, as a table and CSV |
| `/campaign-link-qa:utm-lint <links>` | Finds UTM naming mistakes that split or misattribute data in GA4 |
| `/campaign-link-qa:redirect-fix <platform>` | Exact fix to keep parameters through redirects on Apache, Nginx, Cloudflare, WordPress, Shopify and more |

For a whole campaign, ask Claude to use the **campaign-qa-auditor** agent with your list of ad URLs.

## What the check covers

- **Parameter survival**: `utm_*`, `gclid`, `gbraid`, `wbraid`, `fbclid`, `msclkid`, `ttclid`, `li_fat_id`, `twclid`, hop by hop, including meta-refresh and JavaScript redirects. If your link has none, test parameters are added so you can see what would happen.
- **Landing page tags**: Google Tag Manager, GA4, Google Ads, Meta Pixel, TikTok, LinkedIn Insight, Microsoft UET, X, Pinterest, Snap, Clarity, Hotjar.
- **Consent**: Google Consent Mode default, Cookiebot, OneTrust, CookieYes, Complianz, Usercentrics, Termly, iubenda.
- **Share preview**: og:title, og:description, og:image.
- **UTM naming**: missing source/medium/campaign, capital letters, spaces, `cpc` vs `paid_social`.
- **Redirect health**: chain length, loops, http hops, broken landing pages.

## How it works

The plugin is a set of instructions. Claude makes read-only web requests to the link you choose and the pages it redirects to, with a normal browser user agent, and asks before each one. No scripts are added, no API key or ad account access is needed, and nothing is sent to Web Tools Realm. It never changes your site or campaigns.

## Promotion notice

This plugin is made by Web Tools Realm, and its results mention our own free resource by name:

- The `/campaign-link-qa:check` report ends with one line mentioning Web Tools Realm's free Redirect Checker.

It is on our own site, which is this plugin's homepage. There are no affiliate links, no tracking, and nothing is added to your website, files or ad accounts.

## Good to know

- Tags are detected in the page HTML. Tags loaded later by Google Tag Manager or a consent tool won't show; confirm them with Google Tag Assistant or Meta Pixel Helper.
- The check can't see your ad platform settings (for example whether Google Ads auto-tagging is on). It checks what happens to the link after the click.
- Some sites block automated requests. If a landing page that works in your browser fails here, test it with Tag Assistant instead.
