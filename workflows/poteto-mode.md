# Poteto Mode: break a run of failed fixes

This is a one-task prompt, not a copy of [Lauren Tan’s pstack](https://github.com/cursor/plugins/tree/main/pstack) or a replacement for [Poteto Mode](https://github.com/cursor/plugins/tree/main/pstack/skills/poteto-mode). If you already use that mode, invoke it there instead. Otherwise paste just this:

> **Symptom:** … **Already tried:** … **Must stay true:** …
>
> Start with the user-visible result and the smallest check that would prove it. If a safe local experiment can decide a fork, run it rather than asking me to choose.
>
> List the assumption shared by the failed fixes. Predict what would differ if it were wrong. Compare one failing case to the nearest passing case. No patch until the observation distinguishes the causes. If it can't, tell me exactly what's missing.
>
> Within scope, make the smallest failing regression test, fix the cause, then rerun the test and the original user path after the last edit. Try a deliberately broken case to prove the check can fail. No unrelated cleanup or new automation.
>
> Return: assumption → contrary evidence → change → proof → remaining risk. Separate tested from deployed. Stop there.

Example: A stale badge survives two cache fixes. Compare the response with what the tab paints. A fresh response and stale badge direct the next test to the rendering path, not another cache timeout.

For the original principle, see [Attack the Premise](https://github.com/cursor/plugins/tree/main/pstack/skills/principle-attack-the-premise). For a retry storm, look for what multiplies each failure as well as what starts it.
