# Euonymous

An AI generated Meal Planning app.

The name 'Euonymous' refers to one of the plants in my garden. I have too many projects called 'meal-planning-app.

## Background
When I first started using Cursor, I went straight into development using Agent mode and Plan mode. Progress was quicker, but not quick enough to really disrupt my current way of working. I was also burning through a lot of tokens and was on track to use up my monthly quota in less than 3 weeks.


## Process

### Wrote a domain definition
- A one sentence summary of the app
- What's in scope
- What's not in scope
- Core questions that the system needs to answer
- User benefits
- Glossary
- Domain Map
- Business Rules
- Relationships
- User stories

### Refined the Domain Definition
- Asked the LLM to identify ambiguities in the domain definition using prompts like
"""
*Read definition.md and list all ambiguities*
"""

This was a long process with many iterations. It takes human judgement to define what's 'good enough'. The more iterations I went through, the more I realised that we weren't going to reach the point where the LLM goes 'all good'.

There was some confusion about which version of the file was being reviewed as the LLM was raising issues after they had been fixed. I found the best workaround for this was to use a new chat per iteration so that the LLM referred to the most recent file, rather than the context of the previous chat.

### Defined a coding style

I asked a LLM to summarise the book 'Clean Architecture' by Robert Martin providing the domain definition as context. I then prompted the LLM to produce a coding style guide to implement the principles using examples from the domain definition. This was saved to `contributing/django-coding-charter.md`.

## Created AGENTS.md

I asked the LLM to write a draft AGENTS.md, a file that the LLM will refer to for all prompts.

It added an instruction to use `domain-definition.md` as the source of truth.

### Chose a tech stack.

I knew I wanted to use Django as its familiarity will help me evaluate the quality of generated code. However, I did throw in some unfamiliar tooling like pytest and Django REST Framework to mix things up.

For the front-end, I deliberately chose something new to see if the LLM could guide me through an unfamiliar stack. I chose React as the front-end framework, but I found I had to rely on the LLM make suggestions for React-compatible libraries and tooling. These included 'Tanstack Query' and 'React Hook Form + Zod' which I had never heard of before.

The LLM also suggested using httpCookies for refresh tokens to avoid the need to store authentication cookies in localStorage.

The stack suggestions were copied into `AGENTS.md`.

## Generated documentation
I got the LLM to generate:
- Aggregate boundaries
- Commands
- Glossary
- Workflows
- Implementation Plan

These documents allow me to evaluate the LLM's understanding of the domain and p

### Created an implementation plan
"""
*Create an implementation plan and write the result to `documentation/implementation-plan.md`*
"""

### Created a CHANGELOG.md

Added to AGENTS.md:

"""
When changes to any file in the `documentation` directory are made, then please add an entry to `documentation/CHANGELOG.md`. Include the prompt that triggered the change, the changed file, a timestamp and a short summary of the change.
"""

I tested this by telling the LLM to update the implementation plan to use Docker. It didn't work but I was able to instruct the LLM to update CHANGELOG.md in a separate prompt.

### Refined the implementation plan.
```
*Please create an implementation plan for Phase 0 of @documentation/implementation-plan.md . Write the plan to `documentation/implementation-plan/phase-0.md.*
```

This prompt created `phase-0.md` and automatically updated `CHANGELOG.md` :tada:.

### Executed Phase 0
"""
*Please execute Step 1 of `phase-0.md`*
"""

It worked for 14m33s (though some of that time was due to Eleanor waking from her nap) and used about 3M tokens.

I noticed it completed Step 0 and then recommended going onto Step 3 next.

I then asked *"How far through Phase 0 are we?"*. It produced a summary of the the steps implemented and the Exit Criteria.

I then asked *"Please write a summary of what you have done to `documentation/implementation-plan/phase-0/summary.md`"*.

### Executed Phase 1

As before, I instructed the LLM to generate an implmentation plan for Phase 1 and then instructed it to implement it.

At the end of the implmentation, I was able to run the frontend and backend servers and log in.

### Executed Phase 2
More of the same...

### And so on...
...Phase 3...
...Phase 4...
...Phase 5...
...Phase 6...
...Phase 7...

This was a very tedious process. Because I'm not ready to authorise Cursor to run commands without asking me first, I had to keep a close eye on the agent as it would request authorisation for something several times per prompt.

If you do a YouTube search for 'Matt Pocock Ralph Wiggum', he presents a bash script where you can instruct the agent to execute multiple phases automatically, but for that, you'd need the confidence to authorise the Agent to run shell commands without asking you first.

### Did some testing

#### Code First Impressions
- I gave the LLM a coding style based on the book 'Clean Architecture' by Robert Martin. It did follow the proposed folder structure to a degree. The `domain` directory is a bit sparse but I'm not sure if it's because the app is so CRUD heavy.

- On the frontend, I was very impressed by the React app. API requests were well structured using `useQuery` and easy to read.

- I did notice the LLM preferred to put all markup into the pages rather than break it down into resusable components.


#### UI First impressions
The UI is basic but fully interactive. I didn't really give any UI specific instructions during the domain definition phase and it was refreshing that the LLM was able to make sensible decisions, even if I'll almost definitely refine it later.

- Spotted a bug in the generation of menus. Created a bug report in `documentation/bug-reports` including Steps to Reproduce, Expected Results and Actual Results. I asked the LLM to investigate and append its investigation to the document. I then instructed it to write a plan to fix it. Reviewed the plan and then instructed the LLM to fix it. Bug was fixed in a single pass.

- Spotted a cosmetic issue with the formatting of dates. Created a brief in `documentation/cosmetic-changes/`. Asked the LLM to plan a fix and then execute it.

### Changed the scope

I wanted to add the concept of 'leftovers' so that if you cook once for multiple days, then generated shopping lists won't repeat the ingredients.

I wrote a brief and then instructed the LLM to ask clarifying questions. I then updated the brief accordingly. I tested the LLM's understanding by instructing it to update `documentation`. After reviewing `documentation`, I was happy that the LLM understood the assignment and instructed it to implement the plan.
