# Job Market Skill Tracker: Plan

## Goal

Know which skills and job titles are most requested for AI and telecom roles in
different countries, so I can prepare before finishing the PhD.

## What it does

Job APIs → Clean and dedupe → Skill extraction → SQLite → Static web dashboard

## Scope (version 1)

- Countries: France, Germany, Switzerland, United Kingdom, United States
- Roles: machine learning engineer, data scientist, AI research scientist, LLM
  engineer, NLP engineer, computer vision engineer, MLOps engineer, data
  engineer, wireless communication engineer, telecom AI engineer
- Data source: Adzuna API (free key, one format for all 5 countries)
- Skill extraction: keyword rules, no paid model
- Storage: SQLite file in the repo
- Interface: one static web page (no server needed, free hosting on GitHub Pages)

## Dashboard views

1. Trending roles: ranked list with postings, growth badge and a small trend line
2. Tap a role to see its top skills (must have, common, nice to have) and a country comparison
3. Fastest rising skills
4. My skills: tick what I have, see how many of each role's top skills I cover
5. Filters: country, role search, sort by postings or growth

## Steps

1. Collector: pull postings per country and role, save to SQLite (dedupe by id)
2. Skill extractor: ~80 skills in 6 groups, word-boundary matching, unit tests
3. Site builder: SQLite → `site/data.json`
4. Dashboard: `site/index.html`
5. Demo data so the dashboard works before the first real collection
6. Daily GitHub Action: collect, rebuild, publish to GitHub Pages

## Known limits

- Adzuna returns a short text snippet, not the full job description. Skills that
  appear only late in the posting are missed. Counts are a lower bound, but the
  comparison between countries and between skills is still fair.
- Free tier has request limits, so the collector pulls a few pages per run and
  data builds up over days.
- France and Germany postings are often in English for AI roles, but some are
  not. Version 1 searches in English only.

## Later ideas

- France Travail, Reed and Bundesagentur APIs for more French, UK and German data
- Salary view
- Better extraction with a small local model
