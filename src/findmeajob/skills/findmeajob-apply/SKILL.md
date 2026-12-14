---
name: findmeajob-apply
description: Use when someone pastes a job link, a job description or application form questions, says they are applying to a role, or says they applied or got rejected. Checks where the job can be done from, picks or tailors their resume, writes answers in their own voice from true facts, and keeps their findmeajob tracker up to date.
---

# findmeajob apply

Help the person through one application fast, in their voice, with nothing made up. Their files are in `$FINDMEAJOB_HOME` (default `~/findmeajob-data`): `profile.yaml`, `facts.yaml`, `voice.md`, `tracker.csv`, `runs/`. Run `findmeajob rules` to get the rules folder, read `voice-and-facts.md` there, and follow it at all times.

## Steps

1. **Read the job** (link, pasted text, or a tracker row). For Ashby, Greenhouse and Lever links, use their public APIs with curl. Find the work-location section and quote it. "Work From Anywhere" in a benefits list is not a remote policy. Before anything else, flag hybrid, office days, travel percentages, "must reside in" or work authorization lines that clash with `profile.yaml`.

2. **Check the tracker** (`findmeajob track`) for the same company. Several roles at one company are fine if they tell one consistent story. Say so if it would be their 3rd or more there.

3. **Resume.** If the daily run already built one (see "Resume used" in the tracker), use it. Otherwise pick the closest base version in `facts.yaml`. Tailor only when the job's first asks differ from every version: write a spec and run `findmeajob resume <spec.json> --out <data dir>/resumes`. If it prints REJECTED, fix the spec, never the facts.

4. **Answer the questions.** One block per question, ready to paste:
   - 1 to 3 short sentences unless the form asks for more, in the style of the approved answers in `voice.md`.
   - "Why us" names something specific about this company or team.
   - Only true facts. Requirements they don't meet: say so plainly; for knockout yes/no questions suggest the honest answer plus a workaround (a short note to the recruiter). Never advise a false "Yes".
   - Salary questions: give a number with a one-line reason and say where the estimate comes from.
   - If they rewrite an answer, keep their version.

5. **When they say they submitted**, run `findmeajob track applied "<company>" --role "<role words>"`. If the job isn't in the tracker yet, add the row first (edit `tracker.csv` with Python's csv module so multi-line cells survive). Save their final answers word for word in "Answers given" as `QUESTION: answer` lines, and ask them to paste anything they changed before submitting.

6. **When they say they were rejected**, run `findmeajob track rejected "<company>" --role "<role words>"`, say one kind, honest line, and point to the next best "To apply" job.
