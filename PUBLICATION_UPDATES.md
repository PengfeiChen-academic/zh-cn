# Publication updates

The `Check ORCID publications` workflow checks public journal articles in
[Pengfei Chen's ORCID record](https://orcid.org/0000-0002-8990-3200) every Monday
at 02:23 UTC (10:23 China Standard Time). GitHub may delay scheduled runs.
It can also be started from Actions > Check ORCID publications > Run workflow.

New candidates are deduplicated against existing links and titles. Crossref
supplies the title, author order, journal, year, volume, issue and article number
or pages. Only journal articles identifying Pengfei Chen are proposed.
Existing publications, download links, and Featured Publications are not changed.
PDF/SI URLs and co-first/corresponding-author markers need manual verification.

If new entries are found, a draft pull request appears in the repository's
Pull requests tab. Review the changes, mark it ready, and merge it to publish.
A human merge triggers the existing Pages deployment. Nothing is automatically
merged. While one update is open, later checks wait for its review.
The report is available in the workflow summary and as a downloadable artifact,
including any DOI records that could not be processed.

The ORCID work and its DOI must be public. This process cannot discover papers
that have not been added to that record, and it never removes website entries
missing from ORCID. Publication databases can lag behind publisher websites.

Google Scholar profile: https://scholar.google.com/citations?user=n4jIiT8AAAAJ
Use this as a manual cross-check or export BibTeX from it for reconciliation.
This workflow does not scrape Google Scholar: its public pages can require
CAPTCHA and are not a reliable unattended data source.

If GitHub blocks creation of pull requests, an update branch and comparison
link remain available in the workflow summary. Repository owners can enable
Settings > Actions > General > Allow GitHub Actions to create and approve pull
requests, then use that comparison link to open the first update manually.
No personal access token or ORCID password is needed.

To stop future checks, disable `Check ORCID publications` in Actions.

