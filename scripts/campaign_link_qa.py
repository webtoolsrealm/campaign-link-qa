#!/usr/bin/env python3
"""
Campaign Link & Tracking QA
by Web Tools Realm (https://webtoolsrealm.com)  -  MIT License

Before you spend on ads, check that the click actually gets tracked:

  * Follows the ad / UTM link hop by hop and shows where UTM, gclid, fbclid,
    msclkid or ttclid parameters get dropped by a redirect.
  * Finds the tracking tags on the landing page: GA4, Google Tag Manager,
    Google Ads, Meta Pixel, TikTok, LinkedIn Insight, Microsoft UET, and
    consent tools.
  * Lints UTM naming (missing source/medium/campaign, capitals, spaces).
  * Checks Open Graph tags so the link previews well when shared.

Standard library only. Python 3.8+. Uses a normal browser user agent.

Usage:
  python campaign_link_qa.py "https://example.com/landing?utm_source=facebook&utm_medium=paid_social&utm_campaign=spring"
  python campaign_link_qa.py https://bit.ly/abc123            # test parameters are added automatically
  python campaign_link_qa.py https://example.com --format json
  python campaign_link_qa.py https://example.com --fail-under 80
  python campaign_link_qa.py --utm-lint links.txt             # one URL per line
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

VERSION = "1.0.0"
TIMEOUT = 15
MAX_HOPS = 15
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
UA_MOBILE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1")

UTM_KEYS = ("utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "utm_id")
CLICK_IDS = {
    "gclid": "Google Ads", "gbraid": "Google Ads (iOS)", "wbraid": "Google Ads (iOS web)",
    "fbclid": "Meta (Facebook/Instagram)", "msclkid": "Microsoft Ads",
    "ttclid": "TikTok Ads", "li_fat_id": "LinkedIn Ads", "twclid": "X (Twitter) Ads",
}
TEST_PARAMS = {
    "utm_source": "qa_test", "utm_medium": "qa", "utm_campaign": "link_check",
    "gclid": "QA-gclid-123", "fbclid": "QA-fbclid-123", "msclkid": "QA-msclkid-123",
}

TAGS = [
    # name, regex for id or presence, id group?
    ("Google Tag Manager", r"googletagmanager\.com/gtm\.js\?id=(GTM-[A-Z0-9]+)|['\"](GTM-[A-Z0-9]{4,})['\"]"),
    ("Google Analytics 4", r"googletagmanager\.com/gtag/js\?id=(G-[A-Z0-9]+)|gtag\(\s*['\"]config['\"]\s*,\s*['\"](G-[A-Z0-9]+)"),
    ("Google Ads", r"googletagmanager\.com/gtag/js\?id=(AW-\d+)|['\"](AW-\d+)"),
    ("Meta Pixel", r"connect\.facebook\.net/[^\"']*/fbevents\.js|fbq\(\s*['\"]init['\"]\s*,\s*['\"](\d{8,20})"),
    ("TikTok Pixel", r"analytics\.tiktok\.com/i18n/pixel|ttq\.load\(\s*['\"]([A-Z0-9]+)"),
    ("LinkedIn Insight", r"snap\.licdn\.com/li\.lms-analytics|_linkedin_partner_id\s*=\s*['\"]?(\d+)"),
    ("Microsoft UET", r"bat\.bing\.com/bat\.js|ti\s*:\s*['\"](\d{6,})"),
    ("X (Twitter) Pixel", r"static\.ads-twitter\.com/uwt\.js|twq\(\s*['\"]config['\"]\s*,\s*['\"]([a-z0-9]+)"),
    ("Pinterest Tag", r"s\.pinimg\.com/ct/core\.js|pintrk\(\s*['\"]load['\"]\s*,\s*['\"](\d+)"),
    ("Snap Pixel", r"sc-static\.net/scevent\.min\.js"),
    ("Microsoft Clarity", r"clarity\.ms/tag/([a-z0-9]+)|clarity\.ms/tag"),
    ("Hotjar", r"static\.hotjar\.com|hjid\s*:\s*(\d+)"),
]
CONSENT = [
    ("Google Consent Mode", r"gtag\(\s*['\"]consent['\"]\s*,\s*['\"]default['\"]"),
    ("Cookiebot", r"consent\.cookiebot\.com"),
    ("OneTrust", r"cdn\.cookielaw\.org|otSDKStub"),
    ("CookieYes", r"cdn-cookieyes\.com"),
    ("Complianz", r"complianz"),
    ("Usercentrics", r"usercentrics\.eu|app\.usercentrics"),
    ("Termly", r"app\.termly\.io"),
    ("iubenda", r"cdn\.iubenda\.com"),
]


# ---------------------------------------------------------------- http

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def get(url, ua=UA, max_bytes=1_500_000):
    req = urllib.request.Request(url, headers={
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.8",
    })
    try:
        r = _opener.open(req, timeout=TIMEOUT)
        return r.status, dict(r.headers), r.read(max_bytes), None
    except urllib.error.HTTPError as e:
        try:
            body = e.read(max_bytes)
        except Exception:
            body = b""
        return e.code, dict(e.headers or {}), body, None
    except Exception as e:
        return None, {}, b"", "%s: %s" % (type(e).__name__, e)


def header(h, name):
    for k, v in h.items():
        if k.lower() == name.lower():
            return v
    return ""


def params_of(url):
    q = urllib.parse.urlsplit(url).query
    return {k: v for k, v in urllib.parse.parse_qsl(q, keep_blank_values=True)}


def tracked_keys(params):
    return [k for k in params if k in UTM_KEYS or k in CLICK_IDS]


META_REFRESH = re.compile(r"<meta[^>]+http-equiv=['\"]?refresh['\"]?[^>]*content=['\"]?\s*\d+\s*;\s*url=([^'\">]+)", re.I)
JS_REDIRECT = re.compile(r"(?:window\.)?location(?:\.href)?\s*=\s*['\"](https?://[^'\"]+)['\"]|location\.replace\(\s*['\"](https?://[^'\"]+)['\"]", re.I)


# ---------------------------------------------------------------- checks

def normalize(url):
    url = url.strip()
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    return url


def add_test_params(url):
    p = urllib.parse.urlsplit(url)
    q = urllib.parse.parse_qsl(p.query, keep_blank_values=True)
    existing = {k for k, _ in q}
    q += [(k, v) for k, v in TEST_PARAMS.items() if k not in existing]
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path or "/", urllib.parse.urlencode(q), p.fragment))


def follow(url, ua=UA):
    hops, seen = [], set()
    cur = url
    body, final_headers, final_status = b"", {}, None
    for _ in range(MAX_HOPS):
        status, h, b, err = get(cur, ua)
        hop = {"url": cur, "status": status, "error": err, "params": params_of(cur), "kind": "http"}
        hops.append(hop)
        if err or status is None:
            break
        if status in (301, 302, 303, 307, 308):
            loc = header(h, "location")
            if not loc:
                break
            nxt = urllib.parse.urljoin(cur, loc)
            hop["location"] = nxt
            if nxt in seen:
                hop["loop"] = True
                break
            seen.add(cur)
            cur = nxt
            continue
        body, final_headers, final_status = b, h, status
        # meta refresh / simple JS redirect on a 200 page (common with link shorteners)
        if status == 200:
            html = b[:200_000].decode("utf-8", "replace")
            m = META_REFRESH.search(html)
            kind = "meta refresh"
            target = m.group(1).strip() if m else None
            if not target and len(html) < 20_000:
                j = JS_REDIRECT.search(html)
                if j:
                    target, kind = (j.group(1) or j.group(2)), "javascript"
            if target:
                nxt = urllib.parse.urljoin(cur, target.replace("&amp;", "&"))
                if nxt not in seen and nxt != cur:
                    hop["location"] = nxt
                    hop["client_redirect"] = kind
                    seen.add(cur)
                    cur = nxt
                    continue
        break
    return hops, final_status, final_headers, body


def detect(html):
    found = []
    for name, rx in TAGS:
        ids = set()
        hit = False
        for m in re.finditer(rx, html, re.I):
            hit = True
            for g in m.groups() or ():
                if g:
                    ids.add(g)
        if hit:
            found.append({"tag": name, "ids": sorted(ids)})
    consent = [name for name, rx in CONSENT if re.search(rx, html, re.I)]
    return found, consent


def og_tags(html):
    out = {}
    for prop in ("og:title", "og:description", "og:image", "og:url", "og:type", "twitter:card", "twitter:image"):
        m = re.search(r"<meta[^>]+(?:property|name)=['\"]%s['\"][^>]*content=['\"]([^'\"]*)" % re.escape(prop), html, re.I) \
            or re.search(r"<meta[^>]+content=['\"]([^'\"]*)['\"][^>]*(?:property|name)=['\"]%s['\"]" % re.escape(prop), html, re.I)
        if m:
            out[prop] = m.group(1).strip()
    t = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    out["_title"] = re.sub(r"\s+", " ", t.group(1)).strip() if t else ""
    if re.search(r"<meta[^>]+name=['\"]robots['\"][^>]*content=['\"][^'\"]*noindex", html, re.I):
        out["_noindex"] = True
    return out


def lint_utm(params):
    """Return list of (severity, message, fix)."""
    out = []
    utm = {k: v for k, v in params.items() if k.startswith("utm_")}
    if not utm:
        return out
    for req in ("utm_source", "utm_medium", "utm_campaign"):
        if req not in utm or not utm[req].strip():
            out.append(("High", "%s is missing." % req,
                        "GA4 needs utm_source, utm_medium and utm_campaign together. Without %s the session is misattributed." % req))
    for k, v in utm.items():
        if v != v.lower():
            out.append(("Medium", "%s=%s has capital letters." % (k, v),
                        "GA4 is case-sensitive: '%s' and '%s' become two rows. Use lowercase." % (v, v.lower())))
        if " " in v or "+" in v:
            out.append(("Low", "%s contains spaces." % k, "Use underscores or hyphens instead of spaces."))
        if k not in UTM_KEYS:
            out.append(("Low", "%s is not a standard UTM parameter." % k, "Check the spelling (utm_source, utm_medium, utm_campaign, utm_term, utm_content, utm_id)."))
    med = utm.get("utm_medium", "").lower()
    src = utm.get("utm_source", "").lower()
    paid_social = {"facebook", "fb", "instagram", "ig", "tiktok", "linkedin", "twitter", "x", "pinterest", "snapchat"}
    if med in ("cpc", "ppc", "paid") and src in paid_social:
        out.append(("Low", "utm_medium=%s with a social source." % med,
                    "GA4's default channel groups read paid social best with utm_medium=paid_social (or paid with a social source)."))
    if med in ("social", "social_media", "socialmedia") and src in paid_social:
        out.append(("Low", "utm_medium=%s for what may be a paid ad." % med,
                    "If this link is in a paid ad, use utm_medium=paid_social so GA4 does not count it as organic social."))
    return out


def run(url, ua=UA, add_test=True):
    start = normalize(url)
    had = tracked_keys(params_of(start))
    tested = start if (had or not add_test) else add_test_params(start)
    sent = {k: v for k, v in params_of(tested).items() if k in UTM_KEYS or k in CLICK_IDS}

    hops, status, headers, body = follow(tested, ua)
    html = body.decode("utf-8", "replace") if body else ""
    final_url = hops[-1]["url"] if hops else tested
    final_params = params_of(final_url)

    lost = {}
    changed = {}
    for k, v in sent.items():
        if k not in final_params:
            where = None
            for i, h in enumerate(hops):
                if k not in h["params"]:
                    where = i
                    break
            lost[k] = where
        elif final_params[k] != v:
            changed[k] = final_params[k]

    tags, consent = detect(html) if html else ([], [])
    og = og_tags(html) if html else {}
    report = {
        "tool": "campaign-link-qa", "version": VERSION,
        "input": start, "tested_url": tested, "test_params_added": tested != start,
        "hops": hops, "final_url": final_url, "final_status": status,
        "params_sent": sent, "params_lost": lost, "params_changed": changed,
        "tags": tags, "consent": consent, "og": og,
        "utm_lint": lint_utm(params_of(start)) if had else [],
    }
    report["score"], report["issues"] = score(report)
    return report


# ---------------------------------------------------------------- scoring

def score(r):
    issues = []
    add = lambda sev, msg, fix: issues.append({"severity": sev, "issue": msg, "fix": fix})
    pts = 100
    hops = r["hops"]
    status = r["final_status"]

    if hops and hops[-1].get("loop"):
        add("Critical", "Redirect loop: the link never reaches a page.", "Two URLs redirect to each other. Fix the redirect rules before the ad runs.")
        return 0, issues
    if status is None or status >= 400:
        err = hops[-1].get("error") if hops else "no response"
        add("Critical", "The landing page fails (%s)." % (("HTTP %s" % status) if status else err),
            "Fix the destination URL before the ad runs. Paid clicks to an error page are wasted and can get ads disapproved.")
        return 0, issues

    # parameter survival (40)
    lost, sent = r["params_lost"], r["params_sent"]
    if sent:
        if lost:
            groups = {}
            for k, idx in lost.items():
                groups.setdefault(idx, []).append(k)
            for idx, keys in sorted(groups.items(), key=lambda kv: kv[0] or 0):
                src = hops[idx - 1] if idx and idx > 0 else None
                if src:
                    u = urllib.parse.urlsplit(src["url"])
                    where = "hop %d (%s%s, %s)" % (idx, u.netloc, u.path, src.get("client_redirect") or src["status"])
                else:
                    where = "the first request"
                sev = "Critical" if any(k in CLICK_IDS or k in ("utm_source", "utm_medium", "utm_campaign") for k in keys) else "High"
                who = sorted({CLICK_IDS[k] for k in keys if k in CLICK_IDS}) + (["GA4 campaign reports"] if any(k.startswith("utm_") for k in keys) else [])
                add(sev, "The redirect at %s drops: %s." % (where, ", ".join(keys)),
                    "This breaks attribution for %s. Make that redirect keep the query string (see the fixes below), or point the ad straight at the final URL." % ", ".join(who))
            pts -= round(40 * len(lost) / len(sent))
        if r["params_changed"]:
            add("Medium", "Parameter values change during redirects: %s." % ", ".join(r["params_changed"]),
                "A redirect rewrites or re-encodes parameters. Check the rule does not alter values.")
            pts -= 5

    # redirect chain (15)
    http_hops = [h for h in hops[:-1] if h.get("location")]
    n = len(http_hops)
    if n >= 3:
        add("Medium", "%d redirects before the landing page." % n,
            "Each hop adds delay on mobile and another place to lose parameters. Point the ad at the final URL.")
        pts -= 10
    elif n == 2:
        add("Low", "2 redirects before the landing page.", "Use the final URL in the ad if you can.")
        pts -= 4
    if any(h.get("client_redirect") for h in hops):
        add("Medium", "A meta-refresh or JavaScript redirect is in the chain.",
            "Client-side redirects are slow and often drop parameters or fire tags twice. Use a server 301/302 instead.")
        pts -= 6
    if any(h["url"].startswith("http://") for h in hops):
        add("Low", "A hop uses plain http://.", "Use https:// in ad URLs to skip a redirect and avoid mixed-content warnings.")
        pts -= 3

    # tags (30)
    names = {t["tag"] for t in r["tags"]}
    if status and status < 400:
        if not names:
            add("High", "No analytics or ad tracking tag found in the page HTML.",
                "Add GA4 (or GTM) and the pixel for the ad platform you use. If tags load from a tag manager or consent tool after the page loads, confirm with Google Tag Assistant or Meta Pixel Helper.")
            pts -= 30
        else:
            if "Google Tag Manager" in names:
                add("Info", "Google Tag Manager found. GA4 and pixels inside GTM do not show in the HTML.",
                    "Use GTM Preview / Tag Assistant to confirm GA4 and ad pixels fire on this page.")
            elif "Google Analytics 4" not in names:
                add("Medium", "No GA4 tag found.", "Without GA4 (or GTM) you cannot see UTM campaigns in Google Analytics.")
                pts -= 10
            gtm = "Google Tag Manager" in names
            src = r["params_sent"].get("utm_source", "").lower()
            if (("fbclid" in r["params_sent"] and r["params_sent"]["fbclid"] != TEST_PARAMS["fbclid"]) or src in ("facebook", "fb", "instagram", "ig", "meta")) \
                    and "Meta Pixel" not in names and not gtm:
                add("High", "Meta Pixel not found, but this link looks like a Meta ad.",
                    "Install the Meta Pixel (and ideally the Conversions API) so purchases and leads are counted.")
                pts -= 10
            if "gclid" in r["params_sent"] and r["params_sent"]["gclid"] != TEST_PARAMS["gclid"] \
                    and "Google Ads" not in names and not gtm:
                add("Medium", "No Google Ads conversion tag found, but this link has a gclid.",
                    "Add the Google Ads tag or import GA4 conversions into Google Ads.")
                pts -= 5
        if not r["consent"]:
            add("Low", "No consent tool or Google Consent Mode default found.",
                "If you get visitors from the EU/UK, Google requires Consent Mode v2 for ads measurement and remarketing.")
            pts -= 3

    # OG (10)
    og = r["og"]
    if status and status < 400:
        missing = [k for k in ("og:title", "og:description", "og:image") if not og.get(k)]
        if missing:
            add("Low", "Missing Open Graph tags: %s." % ", ".join(missing),
                "Shared links on Facebook, LinkedIn and WhatsApp will show a poor preview. Add og:title, og:description and a 1200x630 og:image.")
            pts -= 3 * len(missing)
        if og.get("_noindex"):
            add("Info", "The landing page is noindex.", "Fine for ad-only pages. Remove it if the page should also rank in search.")

    # UTM lint
    for sev, msg, fix in r["utm_lint"]:
        add(sev, msg, fix)
        pts -= {"High": 8, "Medium": 4, "Low": 1}.get(sev, 0)

    if any(k in CLICK_IDS or k in ("utm_source", "utm_medium", "utm_campaign") for k in lost):
        pts = min(pts, 40)  # attribution is broken: nothing else matters as much

    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Info": 4}
    issues.sort(key=lambda i: order[i["severity"]])
    return max(0, min(100, pts)), issues


# ---------------------------------------------------------------- output

FIXES = """### How to keep parameters through a redirect

- **Apache (.htaccess):** `Redirect` and `RewriteRule` keep the query string by default. Don't add `?` at the end of the target, and avoid the `QSD` flag.
- **Nginx:** use `return 301 https://example.com/new$is_args$args;` (or `$request_uri`), not a bare path.
- **Cloudflare:** in Redirect Rules turn on **Preserve query string**. In Page Rules, Forwarding URL keeps it only if the target has no `?`.
- **WordPress (Redirection plugin):** set **Query parameters** to *Pass parameters to target*.
- **Shopify:** URL redirects keep parameters; check theme or app scripts that rewrite the URL.
- **Link shorteners:** test the short link itself; some strip `fbclid`/`gclid`."""


def to_markdown(r):
    L = ["# Campaign Link & Tracking QA", ""]
    L.append("**Link:** %s  " % r["input"])
    if r["test_params_added"]:
        L.append("**Tested with test parameters:** %s  " % ", ".join(TEST_PARAMS))
    L.append("**Final URL:** %s (HTTP %s)  " % (r["final_url"], r["final_status"]))
    L.append("**Score:** %s / 100" % r["score"])
    L.append("")
    L.append("## Issues")
    if not r["issues"]:
        L.append("No issues found. Parameters survive and tracking is in place.")
    for i in r["issues"]:
        L.append("- **%s:** %s  \n  Fix: %s" % (i["severity"], i["issue"], i["fix"]))
    L.append("")
    L.append("## Redirect chain")
    L.append("")
    L.append("| # | Status | URL | Tracking params kept |")
    L.append("|---|---|---|---|")
    sent = list(r["params_sent"])
    for n, h in enumerate(r["hops"], 1):
        kept = [k for k in sent if k in h["params"]]
        st = h["status"] or h.get("error")
        if h.get("client_redirect"):
            st = "%s (%s)" % (st, h["client_redirect"])
        url = h["url"] if len(h["url"]) <= 90 else h["url"][:87] + "..."
        L.append("| %d | %s | %s | %s |" % (n, st, url, ("%d/%d" % (len(kept), len(sent))) if sent else "-"))
    L.append("")
    if r["params_lost"]:
        L.append("**Lost:** %s" % ", ".join(r["params_lost"]))
        L.append("")
    L.append("## Tracking tags on the landing page")
    L.append("")
    if r["tags"]:
        for t in r["tags"]:
            L.append("- ✅ %s%s" % (t["tag"], (" (" + ", ".join(t["ids"][:3]) + ")") if t["ids"] else ""))
    else:
        L.append("- ❌ None found in the HTML")
    L.append("- Consent: %s" % (", ".join(r["consent"]) if r["consent"] else "none found"))
    L.append("")
    og = r["og"]
    L.append("## Share preview")
    L.append("")
    L.append("- og:title: %s" % (og.get("og:title") or "missing"))
    L.append("- og:description: %s" % (og.get("og:description") or "missing"))
    L.append("- og:image: %s" % (og.get("og:image") or "missing"))
    L.append("")
    if r["params_lost"] or any(h.get("location") for h in r["hops"][:-1]):
        L.append(FIXES)
        L.append("")
    L.append("> Tags are detected in the page HTML. Tags loaded later by a tag manager or consent tool won't show here: "
             "confirm with Google Tag Assistant or Meta Pixel Helper.")
    L.append("")
    L.append("---")
    L.append("Generated by [Campaign Link & Tracking QA](https://github.com/webtoolsrealm/campaign-link-qa). "
             "Trace any redirect chain free: [Redirect Checker](https://webtoolsrealm.com/tool/redirect-checker).")
    return "\n".join(L)


def utm_lint_file(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            u = line.strip()
            if not u or u.startswith("#"):
                continue
            issues = lint_utm(params_of(normalize(u)))
            rows.append((u, issues))
    L = ["# UTM naming check", "", "| Link | Issues |", "|---|---|"]
    bad = 0
    for u, issues in rows:
        if issues:
            bad += 1
        L.append("| %s | %s |" % (u if len(u) < 80 else u[:77] + "...", "; ".join("%s: %s" % (s, m) for s, m, _ in issues) or "✅ OK"))
    L.append("")
    L.append("%d of %d links have naming issues." % (bad, len(rows)))
    return "\n".join(L), bad


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check that ad and UTM links keep their tracking through redirects, and that the landing page is tagged.")
    ap.add_argument("url", nargs="?", help="Ad / UTM / short link to test")
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--mobile", action="store_true", help="Use a mobile browser user agent")
    ap.add_argument("--no-test-params", action="store_true", help="Don't add test UTM/click-id parameters when the link has none")
    ap.add_argument("--fail-under", type=int, default=0, help="Exit 1 if the score is below this (for CI)")
    ap.add_argument("--utm-lint", metavar="FILE", help="Check UTM naming for every URL in FILE (one per line)")
    ap.add_argument("--version", action="version", version=VERSION)
    a = ap.parse_args(argv)

    if a.utm_lint:
        text, bad = utm_lint_file(a.utm_lint)
        print(text)
        return 1 if (a.fail_under and bad) else 0
    if not a.url:
        ap.error("give a URL, or --utm-lint FILE")

    r = run(a.url, UA_MOBILE if a.mobile else UA, add_test=not a.no_test_params)
    if a.format == "json":
        print(json.dumps(r, indent=2, default=str))
    else:
        print(to_markdown(r))
    return 1 if (a.fail_under and r["score"] < a.fail_under) else 0


if __name__ == "__main__":
    sys.exit(main())
