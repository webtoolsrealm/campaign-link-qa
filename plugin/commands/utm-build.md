---
description: Build clean, consistent UTM links for a campaign, following GA4 channel rules
argument-hint: <landing page URL> [platforms]
---

Build UTM links for: $ARGUMENTS

1. If not given, ask in one message: the landing page URL, the campaign name, and which channels or platforms the links are for (for example Facebook ads, Instagram ads, Google Ads, newsletter, LinkedIn post, WhatsApp, QR code on a flyer).
2. Use these rules:
   - All values **lowercase**, words joined with `_`, no spaces or special characters.
   - `utm_campaign`: the campaign name in that format, plus a date if the user runs it repeatedly (for example `spring_sale_2026_03`).
   - `utm_source`: the site or platform (`facebook`, `instagram`, `google`, `linkedin`, `newsletter`, `whatsapp`, `qr_flyer`).
   - `utm_medium`: pick the value GA4's default channel groups understand: `paid_social` for paid social ads, `social` for organic posts, `cpc` for search ads, `email` for email, `referral` for partner sites, `display` for banner ads, `affiliate` for affiliates, `qr` for print.
   - `utm_content`: the ad or creative variant when there is more than one (`video_a`, `carousel_b`).
   - Google Ads with auto-tagging (gclid) usually doesn't need UTMs; say so, and add them only if the user asks.
   - Keep any parameters already in the landing page URL.
3. Output a table (channel, source, medium, content, full URL) and the same rows as CSV in a code block so it can be pasted into a sheet.
4. Remind the user to test one link with `/campaign-link-qa:check` before the campaign goes live.
