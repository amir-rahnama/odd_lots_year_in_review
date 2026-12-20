# Storyline clustering — instructions

Read `data/storyline_input.tsv`: every claim made on the Odd Lots podcast in 2026, one
per line (`idx, date, theme, subject, speaker, claim`). Subject labels were written
per-episode, so the same topic appears under many names ("Brent oil price", "oil price
spike", "crude above $150"…).

Your job: identify the **recurring storylines of the year** — topics that came up in
claims across **at least 3 different episodes (dates)** — and assign claims to them.

Aim for roughly 25-40 storylines. A good storyline is specific enough that its claims
can be checked against one shared reality ("Oil price path during the Iran war",
"Will the Fed cut under Warsh?", "AI and white-collar jobs", "Nvidia after the
Megaspeed scandal", "Private credit: is a default wave coming?"), but broad enough to
span months. Phrase each name as the question the year was arguing about.

Write `data/storylines.json`:

```json
{
  "storylines": [
    {"id": "oil_price_iran_war", "name": "How high would oil go during the Iran war?",
     "description": "1-2 sentences on what was being debated."}
  ],
  "assignments": {"12": "oil_price_iran_war", "87": "oil_price_iran_war"}
}
```

`assignments` maps claim `idx` (as a string) → storyline `id`. Leave claims that don't
belong to any recurring storyline out of `assignments`. Each claim gets at most one
storyline. Be inclusive within a storyline: if a claim is clearly part of the debate,
assign it even if its subject label is worded differently.

Reply with only: number of storylines, number of claims assigned, and the storyline
names with their claim counts.
