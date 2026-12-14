---
name: findmeajob-setup
description: Use when someone says "set me up", wants to set up findmeajob, or wants to update their findmeajob facts, voice or base resumes. Builds their fact bank from their resume and LinkedIn PDF, learns their voice from things they wrote, and builds their base resumes.
---

# findmeajob setup

Help the person finish setting up findmeajob, one step at a time, in a friendly, plain way. Their files are in `$FINDMEAJOB_HOME` (default `~/findmeajob-data`). If `profile.yaml` is missing there, tell them to run `findmeajob setup` in a terminal first.

Read `rules/voice-and-facts.md` from the installed findmeajob package (run `python3 -c "import findmeajob, pathlib; print(pathlib.Path(findmeajob.__file__).parent / 'rules')"` to find it) and follow it the whole time.

## Steps (one at a time, wait for them each time)

1. **Check the basics.** Show what's in `profile.yaml` (where they live, where they can work from, roles, languages). Ask about anything missing: languages with honest levels, planned moves, deal-breakers (onsite, travel, salary floor). Update `profile.yaml`.

2. **Resume.** Ask them to drop their resume file (PDF or DOCX) into the chat or into the `samples/` folder.
   - If the PDF has no selectable text (it's an image), tell them plainly: "Your resume is a picture, so applicant tracking systems can't read any of it. That's probably costing you interviews." Read it anyway (from the image or screenshots).

3. **LinkedIn.** Ask for their LinkedIn profile as a PDF: on their profile page, click "More" (or "Resources"), then "Save to PDF". Screenshots also work. Never log in to LinkedIn or scrape it.

4. **Build the fact bank.** From the resume and LinkedIn, draft `facts.yaml` in this shape:
   ```yaml
   jobs:   {acme: {title: "...", company: "...", dates: "2021 – Present"}}
   facts:  {acme_newsletter: {job: acme, text: "One claim, in their words, with real numbers."}}
   highlights: ["Short result lines they approved"]
   skills: ["Every skill term they may list"]
   education: "..."
   languages: "..."
   versions: {}
   ```
   Show the facts back in small groups and ask them to confirm or fix each one. Ask for the numbers behind vague claims ("how many users?"). Nothing enters `facts.yaml` without their OK. Never add anything they didn't say.

5. **Voice.** Ask for things they wrote: blog posts, LinkedIn or Instagram captions, YouTube transcripts, past application answers. Links or files in `samples/`. Write `voice.md`: how they write (sentence length, words they use, tone, humor), words to avoid, and the rules from `rules/voice-and-facts.md`. Then draft answers to 3 common questions ("Why this company?", "Tell us about a project you're proud of", "What sets you up for remote work?") from their facts. Ask them to rewrite each one in their own words. Save their versions in `voice.md` under "Approved answers". Their wording wins.

6. **Base resumes.** Ask which 2 to 4 kinds of roles they want. For each, add a version under `versions:` in `facts.yaml` (headline, summary, highlights, jobs as `[job key, [fact keys]]`, skills as `[label, "comma, separated"]`). Write a spec `{"name": "<Role>", "base": "<version key>"}` and run `findmeajob resume <spec.json> --out <data dir>/resumes`. If it prints REJECTED, fix the version and run again. Show them the PDFs.

7. **Finish.** Suggest `findmeajob schedule` for fresh jobs every morning, and tell them: "When you apply, paste the job or the form questions here and I'll help in your voice."
