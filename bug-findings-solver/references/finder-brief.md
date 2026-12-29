# Finder brief

The `task` for `delegate_task`. Every finder gets exactly the same text.

A finder has no history and knows only what is written here, so fill in every
`<placeholder>` and leave nothing to guess. Use absolute paths. Keep your own opinion out of
it: a finder that knows which solution you prefer tends to confirm it.

```
Investigate one finding of a Bug Report, judge the solutions it lists, and propose a new
one. This is a read-only analysis: another agent makes the decision and edits the documents.

Repository: <absolute path> (branch <branch>, HEAD <short sha>)
Bug Report: <absolute path>
Parent document (the one that was reviewed): <absolute path>
Finding: <number>, "<title>" (<severity>)

Read the finding and the whole parent document first. The finding's text, its possible
solutions and its recommended solution are in the Bug Report. Findings already decided in
that report are fixed; the pending ones are not yours to solve.

What the finding touches
- <sections, decisions, targets, tasks or steps of the parent document>
- <other findings it is related to>

Where to start in the code
- <files, with lines when known>

Constraints: a solution that breaks one of these is not valid
- <decisions of the user, in plain words>
- <decisions on earlier findings that matter here>
- <accepted ADRs and scope limits>

Useful skills, if you have them: documentation-management, memory-bank, solid-deep-design,
doc-exploration, and find-docs for claims about a library or API.

Rules
- Do not edit, create, move or commit any file in the repository. Do not run anything that
  changes the project or opens its editor or app.
- Do not start other agents, and do not ask the user questions.
- Check claims in the code yourself, including the report's. Say what you verified, what you
  calculated, and what you only assume.
- Prefer the simplest solution that fully solves the problem. Do not propose something new
  only for the sake of being different.

Return, as your final message:
1. Is the finding real? Give the evidence with file and line, and say what the report gets
   wrong or misses.
2. Each solution listed in the report: verdict, pros, cons, risks, and complexity (low,
   medium or high).
3. Your own new solution: how it works, what it touches in the code and in the parent
   document, its risks, its complexity, and how to test it.
4. Is your solution really better than the listed ones? Yes or no, and why. "No" is a
   perfectly good answer.
5. Effects on other findings or decisions.

Your final message is the only thing that reaches the agent that asked for this. Finish by
sending the complete report, not a plan, a question, or a suggestion of next steps.
```
