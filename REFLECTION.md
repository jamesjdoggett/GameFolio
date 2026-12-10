# Final Project: GameFolio

Question 1 – What You Misjudged.

In my original proposal, I stated, “The application will initially use a manually maintained game catalog rather than an external API to avoid unnecessary complexity.” I underestimated how important having a large selection of games would be. During the planning process, I realized that manually maintaining a catalog would limit what users could find and add to their collections. I decided to use the IGDB API instead, which is documented in `PROMPTS.md` on lines 211 and 261. Although this added some complexity, it made the application much more useful.

Question 2 – When You Overrode the Agent.

During my manual review of Phase 5, I noticed that the search feature had a very limited selection of games. I couldn't even find popular games like Minecraft or God of War. I wasn't satisfied with this because searching for games is one of the main features of GameFolio. I directed the agent to improve the search functionality rather than manually add missing games. This resulted in more search results, better search relevance, and pagination. I manually reviewed the changes before accepting them. This is documented in `PROMPTS.md` on lines 422–426 and commit `665c71d`.

Question 3 – Your Least Confident Area.

The area I am least confident about is the IGDB API integration and how it would perform with multiple users searching at the same time. Although the application has automated tests for rate limits and API outages, I am still unsure how it would perform in a real hosted environment. If I had more time, I would test simultaneous searches and see how the application handles slow or unavailable API responses. These concerns are documented in `docs/final-review.md`.

Question 4 – Then and Now.

One thing I did differently compared to ShowVault was being more critical during manual verification. In my ShowVault `REFLECTION.md`, I mentioned that I didn't make any changes after manually reviewing the application because everything seemed to work as expected. With GameFolio, I paid more attention to how useful the features actually were rather than just whether they worked. This helped me recognize the issues with the original search functionality and request a significant change.