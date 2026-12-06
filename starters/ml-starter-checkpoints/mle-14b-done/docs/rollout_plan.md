# Rollout plan: a new prompt for the answerer

**Trigger (written before the canary starts).** Move `@champion` back at once if, over at least 50 requests the candidate served, its share of
answered requests (a valid reply that is not a refusal) is 10 points under the champion's in the same period, or its median latency is over 1.5 times the champion's.
The golden questions are not a trigger here: they decide only whether a canary may start (the gate, a floor), and 16 questions are too few to tell two prompts apart.

**Steps.** Gate on the pull request. Register the text as a new version. Shadow it on logged questions. Give `@candidate` 10 percent of the
requests. Read the two numbers of the trigger after each batch. Raise the share to 50, then move `@champion` to the version.

**Who.** The engineer who opened the pull request decides, and tells the team before the share goes up.

**Roll back.** `uv run python -m ml_starter.prompts alias champion N`, where N is the version before. No restart and no deploy: the service asks the registry on every request.

**Check.** The next answer reports the earlier `prompt_version`, and `uv run python -m ml_starter.prompts list` shows `@champion` on it.

**Afterwards.** Write down which version failed, which check should have caught it, and how many requests it answered.
