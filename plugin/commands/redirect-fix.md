---
description: Show how to make redirects keep UTM, gclid and fbclid parameters on the user's server, CDN or CMS
argument-hint: [apache | nginx | cloudflare | wordpress | shopify | other]
---

Help the user make their redirects keep tracking parameters. Platform: $ARGUMENTS

If no platform was given, ask which one serves or redirects their site (Apache/.htaccess, Nginx, Cloudflare, WordPress plugin, Shopify, Wix/Squarespace, a link shortener, or other).

Give the exact change for that platform:

- **Apache (.htaccess):** `Redirect 301 /old https://example.com/new` and `RewriteRule ^old$ https://example.com/new [R=301,L]` keep the query string by default. It is lost if the target ends with `?` or the rule uses the `QSD` flag. To merge with a query in the target, use `[QSA]`.
- **Nginx:** `return 301 https://example.com/new$is_args$args;` (or `$request_uri` for same-path moves). A bare `return 301 https://example.com/new;` drops parameters.
- **Cloudflare:** Rules > Redirect Rules > enable **Preserve query string**. Legacy Page Rules Forwarding URL keeps it only when the target has no `?`.
- **WordPress (Redirection plugin):** edit the redirect > Query parameters > **Pass parameters to target**. Yoast/Rank Math redirects: check the "keep query string" behaviour in their redirect settings and test.
- **Shopify:** URL redirects keep parameters; if they disappear, a theme or app script is rewriting the URL. Check for scripts that call `history.replaceState`.
- **Wix / Squarespace:** test with `/campaign-link-qa:check`; their URL redirect managers generally keep query strings, but custom JavaScript redirects may not.
- **Link shorteners:** some strip `fbclid`/`gclid`. Test the short link, or link ads straight to the final URL.

Also explain why it matters in one line: Google Ads auto-tagging needs `gclid` on the final page, and GA4 starts a new, unattributed session if UTMs are missing.

Finish by suggesting they re-run `/campaign-link-qa:check` on the link after the change.
