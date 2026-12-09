"""Plain-language explainer of what Lubbock is deciding about data centers.

Update AS_OF and the statuses after each council vote.
"""
import streamlit as st

AS_OF = "December 8, 2026"
HOVER = ("The city passed a water fee on Dec 8, 2026. Cooling and zoning rules, and a 90-day pause "
         "on large projects, are still undecided. Click for a plain-language guide.")

FEE = """
**Status: passed on December 8, 2026.** It takes effect once the public notice is published.

**What it says**
- It covers new industrial and manufacturing projects expected to use **100,000 gallons or more** of
  city water a day.
- They pay each month to hold that water: **20% of what it would cost** at the city's lowest
  business rate. Payments start when they apply to build.
- If they get a building permit within two years, the money is credited to their water bills. If
  not, the city keeps it.

**What it could mean**
- *For residents:* the city learns about big water users early, and keeps some money if a project
  stalls. It doesn't limit how much water anyone can use.
- *For developers:* a cost for holding water they aren't using yet. If they build, they get it back.

**Still unclear:** the fee is written for "industrial and manufacturing" uses. The text that says
data centers must pay it is in the draft zoning rules, which haven't passed.
"""

RULES = """
**Status: not decided.** The council postponed the vote to **January 26, 2027**, and the draft could
change.

**Who it would cover:** "large-scale" data centers. That means a power demand big enough to count as
a "large load" under state rules (reported as 75 megawatts), and/or 100,000 gallons of water a day.

**What the draft says**
- **Cooling:** they must use closed-loop, air or similar cooling that doesn't need a continuous
  supply of city water to remove heat.
- **Studies:** a licensed engineer must report the water and power the finished project would use.
- **Location:** light or general industrial areas only, and the council decides on each project.
- **Neighbors:** noise up to 57 decibels at the property line. Buildings at least 300 feet from the
  property line next to non-industrial land, and 500 feet for on-site power equipment.
- **Growth:** a new application if power or water use grows more than 10%.

**What it could mean**
- *For water:* this is the proposal that would change water use the most. Compare the sealed-loop
  and evaporative presets in this tool to see how much.
- *For power:* cooling with air instead of water usually takes more electricity.
- *For developers:* more studies, less choice of design and location, and a council vote.

**Still unclear:** whether "hybrid" cooling, which uses water only on hot days, would be allowed.
"""

PAUSE = """
**Status: not decided.** A public hearing, with a possible first
vote, is set for **December 10, 2026**. The city has tentatively
planned a second vote for January 12, 2027.

**What it says:** the city would stop handling new applications for large data centers for 90 days.

**What it could mean**
- *For residents:* time for the city to finish its rules before large projects apply.
- *For developers:* a delay. It wouldn't change how much water a finished project uses. To see the
  effect here, move the start year later.
"""

PROJECTS = """
- **Project Infrared (proposed).** A 50,000-square-foot data center in northeast Lubbock, starting at
  6 megawatts and growing to 27 at most. The company, Corva, says it would use about 1,500 gallons of
  water a day. It still needs a power grid connection. At that size and water use, it would fall
  below both the fee and the draft rules.
- **936-acre request, Northeast Loop 289 (withdrawn).** The builder pulled its rezoning request in
  January 2026 but said it planned to try again. No water or power figures were published.
- **Duos Edge, 18th Street (operating).** A small data center. No water or power figures published.
- **Near Lubbock:** Project Caprock, a 540-megawatt campus, is under construction by Abernathy. It is
  in Hale County, so Lubbock's rules don't apply to it.
"""

SOURCES = """
[Fee ordinance text](https://lubbocklights.com/wp-content/uploads/2026/11/lubbock-proposed-water-reservation-fee-ordinance.pdf) ·
[Draft zoning ordinance](https://lubbocklights.com/wp-content/uploads/2026/11/lubbock-proposed-data-center-zoning-ordinance.pdf) ·
[Dec 8 council vote](https://lubbocklights.com/lubbock-city-council-dec-8-2026/) ·
[Dec 1 postponement](https://lubbocklights.com/lubbock-council-delays-data-center-rules-advances-water-reservation-fee/) ·
[Pause timeline](https://lubbocklights.com/lubbock-data-center-rules-water-reservation-fee/) ·
[Project list](https://806connect.com/data-centers)
"""


@st.dialog("What is Lubbock deciding about data centers?", width="medium")
def explain():
    st.markdown(
        "Data centers are buildings full of computers. The computers get hot, and some cooling "
        "systems use a lot of water. Lubbock is deciding how large ones can use city water and "
        "where they can be built. There are **three separate measures**:")
    st.markdown(
        "| Measure | Status | What it affects |\n|---|---|---|\n"
        "| Water reservation fee | **Passed** Dec 8 | Cost to developers |\n"
        "| Cooling and zoning rules | Not decided: vote Jan 26, 2027 | Water use, location, noise |\n"
        "| 90-day pause | Not decided: hearing Dec 10 | Timing |")
    tabs = st.tabs(["Water fee", "Cooling and zoning rules", "90-day pause", "Projects"])
    for tab, text in zip(tabs, (FEE, RULES, PAUSE, PROJECTS)):
        tab.markdown(text)
    st.caption(f"As of {AS_OF}. This is a summary, not legal advice. Sources: {SOURCES}")


def button():
    if st.button("What is Lubbock deciding?", icon=":material/info:", help=HOVER):
        explain()
