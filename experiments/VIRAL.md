# Viral research (real data only)

## 2026-12-14: Most-viewed Shorts of all time
Source: sortviral.com, view counts checked on YouTube on 4 Dec 2026. Fetched 14 Dec 2026.

| # | Short | Channel | Views | Type |
|---|---|---|---|---|
| 1 | BEST Duo Trick Shots | Colin Amazing | 5.25B | real people, trick shot |
| 2 | If you can't imitate, just stay home! | Monica Toy | 3.74B | **animated** character, imitation challenge |
| 3 | Happy Halloween!!! | Mariyah and Peter | 3.51B | family / kids |
| 4 | Maa Kitna Khayal Rakhti Hai Giggy Ka | Giggy The Brand and Singh Family Show | 3.29B | family |
| 5 | Spider-Man VS T-Rex | Golovin Maestro | 3.09B | kids, characters |
| 6 | Sister love | Sierra Rhia FAM | 2.29B | family |
| 7 | Agility Drill using Cones and Ladder | Kids Basketball Training | 2.20B | kids sport |
| 8 | Christmas Princess | Colorful Creative Kids | 2.11B | kids |
| 9 | Rose Makes Brownies | Bobby Parrish | 2.09B | food |
| 10 | Giving iPhones Instead Of Candy on Halloween | MrBeast | 1.99B | real people, money/generosity |

Other sources:
- Guinness: #1 above, 4.66B views on 10 Mar 2026.
- Another aggregator (trendreport.com, could not be fetched to verify) reports NuNu Tv nursery rhymes at 5.84B, and puts #100 at about 1.3B.

### Patterns
1. Almost all 100M+ Shorts are **real people on camera**: families, kids, trick shots, food, MrBeast-style generosity.
   - Our free code stack cannot film people. This is the main limit.
2. **Kids and family dominate** the top 10. Our content must be kid-friendly and universal: no language barrier, emoji, simple challenges.
3. **The one fully animated hit (Monica Toy #2) is an interactive "imitate" challenge.**
   - It works because the viewer participates, and it loops.
   - Adapted as F21_copy_faces: an original emoji version, with no copied assets.
4. **Seasonal content works** (Halloween and Christmas at #3, #8 and #10). It is December now, so we should make Christmas-themed challenges and quizzes.
5. **Trick-shot and "satisfying" payoffs:** the closest we can make is a physics simulation with an unresolved outcome (THE ARENA).

### Next tests from this research
- Christmas versions: Christmas quiz, Christmas would-you-rather, "find the odd Christmas emoji", "copy the Christmas faces".
- More imitation and participation challenges: copy the dance moves (emoji poses), "do this with your hands".
- Daily: the automatic research step (engine/research_wb.py) pulls the 1M+ Shorts of the last 14 days, per topic, from the YouTube API.
