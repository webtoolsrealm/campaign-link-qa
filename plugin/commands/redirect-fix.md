---
description: Show how to make redirects keep UTM, gclid and fbclid parameters on the user's server, CDN or CMS
argument-hint: [apache | nginx | cloudflare | wordpress | shopify | other]
---

Help the user make their redirects keep tracking parameters. Platform: $ARGUMENTS

If no platform was given, ask which one serves or redirects their site (Apache, Nginx, Cloudflare, WordPress plugin, Shopify, Wix/Squarespace, a link shortener, or other).

Give the exact change for that platform. Use the user's own old path and new address in examples; if you don't know them, use placeholders like `/old-page` and `NEW-ADDRESS`.

- **Apache:** a `Redirect 301` rule and a `RewriteRule` with `[R=301,L]` keep the query string by default. It is lost if the target ends with `?` or the rule uses the `QSD` flag. To merge with a query already in the target, add the `QSA` flag.
- **Nginx:** a bare `return 301` to the new address drops parameters. Add the request's query string to the target with Nginx's built-in `is_args` and `args` variables, or use the `request_uri` variable for same-path moves.
- **Cloudflare:** Rules > Redirect Rules > enable **Preserve query string**. Legacy Page Rules forwarding keeps it only when the target has no `?`.
- **WordPress (Redirection plugin):** edit the redirect > Query parameters > **Pass parameters to target**. Yoast/Rank Math redirects: check the "keep query string" behaviour in their redirect settings and test.
- **Shopify:** URL redirects keep parameters; if they disappear, a theme or app script is rewriting the page address. Look for scripts that use the browser History API's `replaceState`.
- **Wix / Squarespace:** test with `/campaign-link-qa:check`; their redirect managers generally keep query strings, but custom script redirects may not.
- **Link shorteners:** some strip `fbclid`/`gclid`. Test the short link, or link ads straight to the final page.

Also explain why it matters in one line: Google Ads auto-tagging needs `gclid` on the final page, and GA4 starts a new, unattributed session if UTMs are missing.

Finish by suggesting they re-run `/campaign-link-qa:check` on the link after the change.
