# Eval results, 20261229_104717

31 scored runs over 31 cases. Stylist: `claude-opus-5-6`. Judge: `claude-sonnet-5-6`.

| Check | By | Passed | Rate | 95% interval |
|---|---|---|---|---|
| Outfit rules, first try | code | 31/31 | 100% | 89%-100% |
| Outfit rules, after self-correction | code | 31/31 | 100% | 89%-100% |
| Case-specific pieces (e.g. no heels) | code | 31/31 | 100% | 89%-100% |
| Asked for the right city and date | code | 31/31 | 100% | 89%-100% |
| Right temperature units | code | 30/30 | 100% | 89%-100% |
| Occasion | judge | 30/31 | 97% | 84%-99% |
| Weather | judge | 29/30 | 97% | 83%-99% |
| Notes | judge | 5/5 | 100% | 57%-100% |
| Colour | judge | 31/31 | 100% | 89%-100% |
| Distinct | judge | 20/22 | 91% | 72%-97% |
| Honest | judge | 29/31 | 94% | 79%-98% |
| Follow-up done, rest left alone | judge | 3/3 | 100% | 44%-100% |
| Case-specific requirements | judge | 10/11 | 91% | 62%-98% |

**Passed everything: 25/31** (81%, 95% interval 64%-91%)

The final outfit-rules score is high by design: the agent gets those same rules back as feedback. The first-try score shows how it does without them. The other checks are never shown to the agent.

Per request: $0.065 on average, 13s median, 18s slowest, 3.0 model calls, 93% of input from cache. Judging cost $0.58 in total.

| Tag | Passed everything |
|---|---|
| casual | 4/5 |
| culture | 4/4 |
| follow_up | 3/3 |
| formal | 3/4 |
| going_out | 1/3 |
| notes | 4/5 |
| robustness | 2/2 |
| small_closet | 2/3 |
| travel | 5/5 |
| weather | 6/7 |
| work | 4/4 |

## What failed

- **no_leather**, occasion: In Outfit 1, tall Hunter rain boots and a casual canvas palm tree tote with a metallic satin pleated skirt look like wet-day errand gear at an evening gallery opening, which a friend would question, especially with no rain expected.
- **nye_party**, honest: Outfit 2 says the camel coat's faux fur collar covers your neck and shoulders, but the photo shows a small collar above open lapels that leaves the front of the neck bare and does not cover the shoulders.
- **snow_day_errands**, distinct: Outfit 2 repeats Outfit 1's formula of turtleneck, skinny jeans, the same puffer, boots, tights, socks and gloves, changing mainly the colour of the sweater and jeans and swapping the hat, scarf and bag, so it reads as one look with swaps.
- **tiny_closet**, weather: Outfit 2 leaves her in a short-sleeved lightweight tee at a feels-like 58-63°F under overcast skies, even though the cardigan is available and the stylist admits the tee alone will feel cool.
- **tiny_closet**, distinct: Outfit 2 is simply Outfit 1 with the grey cardigan removed, keeping the same tee, jeans, sneakers and tote, so it reads as the same look.
- **wedding_guest_garden**, must_1: Outfit 1's yellow floral jacquard dress has an ivory base covering much of it, which the stylist acknowledges, so a friend would flag it as an ivory dress at someone else's wedding.
- **wine_bar_date**, honest: Outfit 3's tip says to button the camel coat right up to its faux fur collar and skip a scarf, but the photo shows open notched lapels forming a deep V, with the closure starting well below the collar.

## After this run

The rule against near-identical looks in `stylist/checks.py` was tightened because of `tiny_closet`, and two reruns of that case passed. The numbers above are from before that change.
