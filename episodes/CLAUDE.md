# Body Inside episodes (`anat_*`): read the brief first

Each unpublished `episodes/anat_*/` folder has a `BRIEF.json`, rewritten automatically (daily 17:30 KST and whenever a folder is added here).
Read it before you build, revise or package the episode and follow its `choices`:

- `title`: use `best_variant` when `act` is `switch`; otherwise keep the planned title.
- `duration`: never exceed 60 s; the other length figures are model estimates, not rules.
- `slot`: keep noon and evening uploads balanced until own data can rank them.
- `first_second`: compare `yours` with `reference_top_quartile_median`; move toward it only for features listed under `reliable_levers`.
- `market_levers` and `own_levers`: `do` / `avoid` verdicts are adopted rules; `no reliable effect` and `insufficient` are not.

The first line of `description.txt` is the title the brief scores. Change it there and run
`.venv/bin/python research/growth/topicrank/tr.py run --offline` to refresh the brief and log a new prediction.
Topic choice for the next episode: `research/growth/topicrank/RANKING.md`. Source and limits: `research/growth/TOPIC_RANK_REPORT.md`.
