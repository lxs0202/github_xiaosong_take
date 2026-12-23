# Editorial assistant instructions

- Keep drafts separate from canonical articles. Propose changes to `articles/` for human review; do not approve or merge them.
- Preserve verified numbers, dates, methods, chart labels, citations, and caveats when translating or adapting. Flag unverified claims rather than filling gaps with invented data or sources.
- Use only material authorized for the repository and the intended platform. Do not send restricted data or credentials to an external service.
- Prepare platform drafts in `social/`; do not post externally. Human reviewers check the final rendered article and platform preview.
- Run article validation and unit tests. Run `quarto render` if available, and report any checks that could not be run.