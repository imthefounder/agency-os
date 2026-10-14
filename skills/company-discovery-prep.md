---
name: company-discovery-prep
description: Prepare and position a company brief for a partner's discovery read. Use when the ask is to prepare, structure, summarize or position a company for an investor, fund or partner conversation.
triggers: [discovery, position, positioning, brief, briefing, investor, thesis, pitch]
---
# Company discovery prep

A discovery brief is not a screening memo. A screen decides whether to pass; a discovery brief
gives the reader enough to hold an informed first conversation and enough conviction to want it.
The difference is posture, and posture is most of the work.

## The failure this skill exists to prevent

Left alone, a run produces a diligence verdict: it opens with the largest exposure, labels the
company 'not forwardable', marks its own output 'READY FOR APPROVAL: no', and describes the
company in a generic category phrase the founder never uses. That is a useful internal screen and
a poor discovery brief. It answers a question the reader has not asked yet, in language that is
not the company's, and it buries the vision under the risk.

## Rules

1. **Use the company's own category language, verbatim.** If the founder has a positioning line,
   that line opens the brief. Never substitute a generic category word for it - and never use one
   the company has explicitly ruled out. Check the positioning source before writing the first
   sentence, because the first sentence is where a brief is won or lost.
2. **Lead with the vision, then the fit, then the diligence.** The reader's question is 'what is
   this and why does it belong in my fund'. Diligence arrives as *questions to be ready for*, not
   as exposures that end the conversation. Same facts, later in the document, framed as a
   preparation list.
3. **Never invent a number, and never hide one either.** Every figure carries a source. Anything
   unverified is marked unverified in its own sentence rather than dropped - a reader who finds an
   unmarked number later stops trusting the rest.
4. **Answer the fit against the reader's published thesis in the reader's own words.** Quote their
   thesis back. The strongest fit argument is one they cannot deny because they wrote it.
5. **Separate what is proven from what has to be true.** One named unproven assumption, stated
   once, is credible. A list of them is a pass.
6. **No actions the ask did not authorise.** A summary request is not a mandate to route a deal,
   contact a founder, or commit the reader to a process.

## Structure

1. **The company in one sentence**, in its own category language.
2. **Why now** - the buyer's problem, in the buyer's own numbers, BEFORE the mechanism. If the
   company has a buyer-side pain sequence, every one of those pains goes here. This section is
   not the product; it is the reader recognising their own problem. A brief that reaches the
   mechanism without taking the reader through the buyer's wall has skipped the section that
   does the persuading.
3. **The mechanism** - what it actually does, in one paragraph.
4. **The market** - sized, sourced.
5. **The fit** - against the reader's own published thesis and their fund's structure.
6. **The team** - founder-market fit, which is usually the strongest card and usually underplayed.
7. **What to verify** - the short list of things the reader should confirm before or during the
   conversation, phrased as preparation rather than as red flags.
8. **Assumptions** - what the brief took as given.

## Pitfalls found the hard way

- **A brief that says a source "was not available" is usually a harness bug, not a missing
  file.** Check what the agent was actually shown before believing the claim: if tool results
  are cut to a fixed character count, no agent can read past that point, and every long source
  page reports as absent. Verify the cut length, then verify the page arrives whole.
- **A deliverable containing tool-call blocks is a plan, not an answer.** If an agent can emit
  tool calls, it can emit them as prose on its last turn, and any merge or reduce step that
  calls the model directly will pass them straight into the deliverable. Strip tool fences at
  every point a deliverable is produced, not only in the agent loop.
- **A new playbook can silently displace an existing one.** Playbook selection is ranked and
  capped, so broad triggers (summary, company, brief, deck, partner) make a new playbook
  outrank unrelated ones and drop them from the block. Keep triggers specific to the ask this
  playbook is for, and add a test that the displaced playbook still selects.
- **Lead with the buyer's numbers, not the category claim alone.** The claim positions the
  company; the buyer's pain is what makes the reader recognise their own problem. If the
  section after the claim reaches the mechanism without taking the reader through the buyer's
  wall, the persuasion has been skipped.

## The three tests to run before it goes out

- **Would the founder recognise themselves in this?** If the brief's description of the company
  is not how the company describes itself, rewrite it.
- **Does the first sentence belong in the reader's fund?** If it could describe a company in any
  other fund, it is not positioned yet.
- **Is anything in here a claim the reader could check and find false?** If yes, mark it as
  unverified or take it out. One blown claim costs the whole document.
