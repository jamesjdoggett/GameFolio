# GameFolio project instructions

- Use the [PRD](prd/gamefolio.md), [research](RESEARCH.md), and [selected collection prototype](prototypes/collection.html) as project references. Implement one approved phase from the [implementation plan](plans/gamefolio.md) at a time.
- Follow the agreed Django, uv, SQLite, Tailwind CSS, DaisyUI, and HTMX stack. Keep authorization server-side, validate input in Django forms, and protect collection invariants with database constraints where applicable. Use ordinary request flows as fallbacks for HTMX.
- Keep custom covers in private media storage and serve them through owner-authorized views. Keep the media directory outside public static-file routes.
- Follow the implement and TDD skills for approved phases. Run the full Django test suite, Django checks, and Ruff lint and format checks before requesting manual review.
- Provide numbered browser verification steps and wait for the user's confirmation that manual review passed. Then log the phase in PROMPTS.md, commit it, and push it. Verify the push succeeded before proceeding to another phase.
- Leave this file unchanged when a phase has no durable project-wide instruction to record. When an update is necessary, keep it to 1–7 changed lines for that phase.
