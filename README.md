# After the Vote

[Follow a Vancouver council motion](https://coolcode.ca/afterthevote/) from the recorded division to staff priorities, public records and the next open question. This edition follows 15 items from the two appendices in the [March 2026 review](https://council.vancouver.ca/20260310/documents/r7.pdf). It includes 25 recorded divisions. The files are a selection across topics and outcomes, so their distribution cannot measure overall council performance.

<!-- coolcode:guide -->
Try A47 or vote 11254 to trace the request for speaker updates beyond X. Expand the tally to see how each member voted. Compare A47 with Halloween street safety to see how a second public channel and a postponed referral left different records. Days measure the span of the available evidence. A staff reply alone cannot prove delivery.
<!-- /coolcode:guide -->

## How to read it

- Start with the [motion index](https://coolcode.ca/afterthevote/motions/). Each permanent page works with scripting disabled. The interactive reader supports links such as [A47 and B26 together](https://coolcode.ca/afterthevote/?file=speaker-updates&with=halloween#compare). Print one file or [download all dates and sources](https://coolcode.ca/afterthevote/evidence.csv).
- The date of a division is the local meeting date supplied in the [City voting dataset](https://opendata.vancouver.ca/explore/dataset/council-voting-records/). The division may be at a standing committee. The minutes explain the wording that passed. A failed amendment has its own recorded outcome. Absences and declared conflicts stay separate from opposition.
- The March 2 staff report reviewed directions outstanding at the end of 2025. [Council’s March 10 vote](https://council.vancouver.ca/20260310/documents/regu20260310min.pdf#page=16) considered resource allocation as a whole. Postponed and scaled back describe specific proposals in Appendix B. The review did not hold 15 new votes.
- Staff response means a reply addressed the request. Later decision indicates another vote. Public evidence means a reported action or visible service. Read each file’s limitation. A planned date, a changed heading or an omission from a future list cannot on its own establish completion or lateness. Observation dates can differ from event dates.
- Search runs in this tab without storage. Only public file IDs enter share links. On request, links to Municipal Ballot carry a public name or office, election year and municipality. Other links open the publisher or a related tool. The root loads the shared CoolCode measurement and finder script. Permanent pages load the finder alone.
- Contains information licensed under the [Open Government Licence – Vancouver](https://opendata.vancouver.ca/pages/licence/). Editorial summaries and the City Hall graphic were prepared for this tool. The City does not endorse these interpretations.

## Expand or customize

1. Edit the public register in `web/files.json`. Add a case with an unused appendix item from the same report and a stable, lowercase hyphenated slug. Keep the original division numbers in order, with the final carried vote last. Include the source minutes and PDF page, office, plain-language request, evidence category, supporting chronology, checkpoint and limits. The `default` slug selects the first file. The `related` dictionary maps named destinations to link labels and public CoolCode paths. Controls, pages, CSV and sitemap derive from the register.
2. Match the original wording against the report appendix, [meeting minutes](https://council.vancouver.ca/) and [public memos](https://vancouver.ca/your-government/city-managers-emails-and-memos-to-mayor-and-council.aspx). Check each date, link and number. Read the motion as amended. Record any discrepancies and what remains unknown. Use an explicit observation date when checking an undated public service. Keep earlier evidence when newer records appear. When adding a different review period, retain this edition and give the new period its own report, page ranges and allocation decision in `scripts/motions.py`.
3. Download a semicolon-separated City CSV with the official header. Extract the selected votes into a new file. This example covers the current selection. Use an earlier start date if required.

```sh
work=$(mktemp -d)
curl --fail --location --get 'https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/council-voting-records/exports/csv' \
  --data-urlencode "where=vote_date >= date'2023-01-01'" --data-urlencode 'delimiter=;' --output "$work/votes.csv"
python3 scripts/ballots.py "$work/votes.csv" "$work/selected.json"
diff -u web/divisions.json "$work/selected.json"
```

4. Review any changes. The extractor strips the role prefix from the City member key and checks 11 distinct votes for every selected division. Unknown choices, conflicting dates and incomplete rosters stop the refresh. Once reviewed, run `cp "$work/selected.json" web/divisions.json`. Check name links against the 2022 election before expanding the match table. Update the register date and the short source note in `tool.json` only after the source checks. This is an editorial snapshot with no scheduled collector. Earlier snapshots are retained in Git.

## Test and publish

The build uses Python’s standard library. Browser tests need Playwright and Chromium. Run from the repository root with a recent Python and Node.

```sh
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 tests/browser_smoke.py
python3 -m http.server 8000 --directory dist
```

## Publish and register

Review the phone and desktop captures in `browser-checks/`. Keep the final navigation pass after all page generation and use relative asset links. Commit only reviewed source, data, tests and documentation. Push the tested branch to main with GitHub Pages set to GitHub Actions. Verify the live root, index, an individual file, CSV and sitemap. The hub supplies the shared scripts and commitments link. Confirm those integrations on the live domain.

Follow the [CoolCode lifecycle](https://github.com/jsdyer/jsdyer.github.io/blob/main/docs/tool-lifecycle.md). In the hub, register the reviewed tool metadata, sync the README excerpt with `python3 scripts/sync_guides.py --tool afterthevote`, regenerate the catalogue, confirm Worker registration and receipt, check watchdog and sitemap coverage, and verify the published discovery links.
