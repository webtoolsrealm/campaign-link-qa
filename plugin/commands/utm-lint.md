---
description: Check a list of campaign links for UTM naming mistakes that split or misattribute data in GA4
argument-hint: <links, or a file with one link per line>
---

Check UTM naming for: $ARGUMENTS

Read the links the user pasted, or the file they named (one URL per line). Do not request the URLs; this is a naming check only.

For each link report:
- **High:** utm_source, utm_medium or utm_campaign missing or empty (GA4 then misattributes the session).
- **Medium:** capital letters in any UTM value (GA4 is case-sensitive, so `Facebook` and `facebook` become two rows). Show the lowercase value.
- **Low:** spaces or `+` in a value; a non-standard key such as `utm_campain`; `utm_medium=cpc` with a social source, or `utm_medium=social` on what looks like a paid ad (suggest `paid_social`).
- **Inconsistency across the list:** the same platform written different ways (`fb`, `facebook`, `Facebook`), or the same campaign spelled differently. Suggest one standard value for each.

Output a table (link, issues, suggested fixed link) and a short list of the naming standard to adopt. End with how many links were clean.
