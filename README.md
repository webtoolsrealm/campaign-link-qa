# Campaign Link & Tracking QA

> ✅ **Now available in the official Claude plugin directory.** [Add Campaign Link & Tracking QA to Claude](https://claude.ai/customize/plugins/id/97e00817-da07-45db-b799-4f11f5dfe020%40anthropic-plugin-directory?via=directory)

[![GitHub Marketplace](https://img.shields.io/badge/Marketplace-Campaign%20Link%20%26%20Tracking%20QA-blue?logo=github)](https://github.com/marketplace/actions/campaign-link-tracking-qa)

**Your ad is live. Is the click actually being tracked?**

One redirect that drops `?utm_source=...` or `gclid`. A landing page that lost its Meta Pixel in the last theme update. `Facebook` in one ad and `facebook` in another. Each one quietly breaks attribution: you keep paying, and your reports say *Direct* or *(not set)*.

This free tool checks the link the way a real click travels, before you spend.

- 🔍 **Claude plugin** with 4 commands and a bulk-audit agent (in [`plugin/`](plugin))
- 🐍 **Python CLI**, standard library only
- ⚙️ **GitHub Action** that fails the build when a link starts losing its tracking

Made by [Web Tools Realm](https://webtoolsrealm.com) · MIT License

---

## What it checks

| Check | Why it matters |
|---|---|
| **Parameter survival, hop by hop** | Shows the exact redirect that drops `utm_*`, `gclid`, `gbraid`, `wbraid`, `fbclid`, `msclkid`, `ttclid`, `li_fat_id` or `twclid`. Google Ads auto-tagging needs `gclid` on the final page, and GA4 starts an unattributed session without UTMs |
| **Client-side redirects** | Meta-refresh and JavaScript redirects (common with link shorteners) are followed too |
| **Tracking tags** | Google Tag Manager, GA4, Google Ads, Meta Pixel, TikTok, LinkedIn Insight, Microsoft UET, X, Pinterest, Snap, Clarity, Hotjar |
| **Consent** | Google Consent Mode default, Cookiebot, OneTrust, CookieYes, Complianz, Usercentrics, Termly, iubenda |
| **UTM naming** | Missing source/medium/campaign, capital letters (GA4 is case-sensitive), spaces, `cpc` vs `paid_social` |
| **Share preview** | og:title, og:description, og:image for Facebook, LinkedIn and WhatsApp |
| **Redirect health** | Chain length, loops, `http://` hops, broken landing pages |

If your link has no tracking parameters, test ones are added automatically so you can see what *would* survive.

You get a **score out of 100**, issues sorted **Critical → Info**, and the exact fix for Apache, Nginx, Cloudflare, WordPress or Shopify.

## Sample output

```
# Campaign Link & Tracking QA
Link: https://go.example.com/spring
Score: 40 / 100

- Critical: The redirect at hop 1 (go.example.com/spring, 301) drops:
  utm_source, utm_medium, utm_campaign, gclid, fbclid, msclkid.

| # | Status | URL                              | Tracking params kept |
| 1 | 301    | https://go.example.com/spring?...| 6/6 |
| 2 | 302    | https://example.com/promo        | 0/6 |
| 3 | 200    | https://example.com/spring-sale  | 0/6 |
```

Full sample: [examples/sample-report.md](examples/sample-report.md)

---

## 1. Use it in Claude

**Easiest:** add it from the [official Claude plugin directory](https://claude.ai/customize/plugins/id/97e00817-da07-45db-b799-4f11f5dfe020%40anthropic-plugin-directory?via=directory). It works in Claude Code, Cowork and the Claude apps.

**Or in Claude Code:**

```
/plugin install campaign-link-qa --marketplace webtoolsrealm/campaign-link-qa
```

| Command | What it does |
|---|---|
| `/campaign-link-qa:check <link>` | Full QA with a plain-English fix list |
| `/campaign-link-qa:utm-build <landing page>` | Clean, GA4-friendly UTM links per channel, as a table and CSV |
| `/campaign-link-qa:utm-lint <links>` | Naming mistakes across a list of links |
| `/campaign-link-qa:redirect-fix <platform>` | Keep parameters through redirects on your server, CDN or CMS |

For a whole campaign, ask Claude to use the **campaign-qa-auditor** agent. The plugin uses no scripts: Claude makes read-only requests and asks before each one.

## 2. Use it from the terminal

Python 3.8+, standard library only. Download [`scripts/campaign_link_qa.py`](scripts/campaign_link_qa.py) from this repo (or clone it), read it, then run:

```bash
python3 campaign_link_qa.py "https://example.com/landing?utm_source=facebook&utm_medium=paid_social&utm_campaign=spring"
python3 campaign_link_qa.py https://bit.ly/your-short-link
python3 campaign_link_qa.py https://example.com --mobile
python3 campaign_link_qa.py https://example.com --format json
python3 campaign_link_qa.py --utm-lint links.txt        # one URL per line
```

## 3. Use it in GitHub Actions

```yaml
name: Campaign link QA
on:
  workflow_dispatch:
  schedule:
    - cron: "23 5 * * 1"   # every Monday

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: webtoolsrealm/campaign-link-qa@v1
        with:
          url: "https://example.com/landing?utm_source=facebook&utm_medium=paid_social&utm_campaign=spring_sale"
          fail-under: 70
```

The report appears in the job summary. The job fails when a redirect or theme change starts breaking tracking.

---

## How scoring works

Starts at 100.

| Problem | Effect |
|---|---|
| Landing page error or redirect loop | Score 0 |
| Attribution parameters lost | −40 × lost/sent, capped at 40 if a click ID or source/medium/campaign is lost |
| No tracking tag at all | −30 |
| Meta ad without Meta Pixel / no GA4 | −10 each |
| 3+ redirects / client-side redirect | −10 / −6 |
| UTM naming problems | −1 to −8 each |
| Missing consent or Open Graph tags | −3 each |

## Good to know

- **Tags inside Google Tag Manager don't show in the HTML.** When GTM is found, confirm GA4 and pixels fire with GTM Preview, Tag Assistant or Meta Pixel Helper.
- **It can't see your ad platform settings**, such as whether Google Ads auto-tagging is on. It checks what happens to the link after the click.
- **Some sites block automated requests.** If a page works in your browser but fails here, check it with Tag Assistant.
- **Privacy:** requests go straight from your machine to the link you test. Nothing is sent to Web Tools Realm.
- The CLI report ends with a link to our free [Redirect Checker](https://webtoolsrealm.com/tool/redirect-checker). No affiliate links.

## Related free tools

- [Redirect Checker](https://webtoolsrealm.com/tool/redirect-checker)
- [HTTP Status Code Checker](https://webtoolsrealm.com/tool/http-status-code-checker)
- [Website Status Checker](https://webtoolsrealm.com/tool/website-status-checker)
- [AI Search Visibility Checker](https://github.com/webtoolsrealm/ai-search-visibility)
- [SEO Toolkit for Claude Code](https://github.com/webtoolsrealm/seo-toolkit)
- [All WebTools Realm plugins & open-source tools](https://webtoolsrealm.com/page/open-source)

## Contributing

A tag, consent tool or click ID that's missing? Open an issue or pull request. The lists are at the top of `scripts/campaign_link_qa.py`.

## License

MIT © [Web Tools Realm](https://webtoolsrealm.com)

⭐ If this saved a campaign, a star helps other marketers find it.
