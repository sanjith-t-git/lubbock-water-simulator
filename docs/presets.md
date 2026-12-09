# Data center presets

All water figures here are **assumed** scenario inputs. No Lubbock data center has published
metered water use.

## Two separate city measures (status on December 8, 2026)

| Measure | Status | What it changes in the app |
|---|---|---|
| **Water reservation fee** | Adopted Dec 8; takes effect after public notice | Cost only. New industrial and manufacturing projects expecting 100,000+ gal/day pay 20% of their estimated water cost at the lowest rate. Credited to water bills if a building permit comes within two years; otherwise the city keeps it |
| **Cooling and zoning rules** | Not adopted; postponed to Jan 26, 2027 | Water use. Large data centers would need closed-loop, air-dry or similar cooling that avoids continuously drawing city water |

A 90-day pause on large projects is also under discussion (hearing Dec 10). It would change a
start date, not water use.

## Water use by cooling type

Gallons per day for each megawatt (MW) of size:

| Cooling | Low | Typical | High | Meets the draft rule? |
|---|---|---|---|---|
| Sealed loop, air-cooled | 56 | 760 | 760 | Yes |
| Hybrid | 1,370 | 2,170 | 2,970 | Unclear: it draws water only on hot days |
| Evaporative (water-cooled) | 11,190 | 14,270 | 23,340 | No |

- **Sealed, low:** Corva's 1,500 gal/day divided by Infrared's 27 MW maximum.
- **Sealed, typical and high; evaporative, high:** Alston et al., *Data Center Cooling Choices Shift
  Water Impacts Across the Grid* (arXiv 2609.25437), Table 2, using U.S. Department of Energy
  report values. Modeled for Michigan, per MW of computing load.
- **Hybrid; evaporative, low:** HARC, *Thirsty Data* slides, slide 20: estimates for the 1,200 MW
  campus in Abilene, Texas. Hybrid and evaporative "typical" are the midpoints of HARC's ranges.

**"Closed loop" does not always mean low water use.** HARC describes Abilene's cooling as a closed
loop inside the building, yet estimates 4.9 to 7.6 billion gal/year if its chillers are
water-cooled. What matters is how heat leaves the building, so the presets are named for that.

## Presets

| Preset | Size | Gal/day, typical | Range | Share of 2025 average use | Over fee threshold? |
|---|---|---|---|---|---|
| Project Infrared, as proposed | 27 MW | 1,500 | 1,500 to 21,000 | 0.0041% | No |
| Infrared-size, evaporative cooling | 27 MW | 385,000 | 302,000 to 630,000 | 1.1% | Yes |
| Large, sealed loop | 100 MW | 76,000 | 5,600 to 76,000 | 0.21% | No |
| Large, hybrid cooling | 100 MW | 217,000 | 137,000 to 297,000 | 0.59% | Yes |
| Large, evaporative cooling | 100 MW | 1,427,000 | 1,119,000 to 2,334,000 | 3.9% | Yes |
| Giant campus, sealed loop | 540 MW | 410,000 | 30,000 to 410,000 | 1.1% | Yes |
| Giant campus, evaporative cooling | 540 MW | 7,706,000 | 6,043,000 to 12,604,000 | 21% | Yes |

**Why these sizes**
- **27 MW:** Project Infrared's stated maximum (it would start at 6 MW). Proposed, not yet certain.
- **100 MW:** the size the city first suggested for "large-scale". The draft ordinance instead uses the
  state's "large load" definition (reported as 75 MW), and/or 100,000 gal/day.
- **540 MW:** Project Caprock, under construction near Abernathy. It is in Hale County and is not a
  Lubbock project; this asks what one that size would mean on city water. Treat it as a stress test.

**Not a preset:** the small Duos Edge center on 18th Street. It is already running and has published
no water or power figures.

**Reality check:** Amarillo agreed in 2025 to supply one data center campus with up to 2.5 million
gal/day, within the range these presets cover.

## Limits
- Sizes are treated as fully used all year, so real use is likely lower.
- The sources measure MW differently (computing load or whole site). The ranges are wide partly
  for that reason.
- Evaporative and hybrid cooling use more water in summer. The peak-day check needs its own
  factor: 1.0 sealed, 1.5 evaporative, 6.5 hybrid (assumed, adjustable in the app).
- Water used to generate the electricity is not counted; it mostly isn't Lubbock city water.
- The city's fee example ($2,264 a month at 100,000 gal/day) doesn't match our calculation from the
  October 2026 rate ($3,005). The app follows the ordinance text and shows both figures.

## Sources
- https://lubbocklights.com/lubbock-city-council-dec-8-2026/ (fee adopted)
- https://lubbocklights.com/lubbock-data-center-rules-water-reservation-fee/ (draft cooling rule)
- https://806connect.com/data-centers (project sizes, "large-scale" definition, Amarillo agreement)
- https://www.kedt.org/texas-news/2026-09-11/planning-and-zoning-commission-wary-of-hindering-development-after-city-council-calls-for-data-center-regulations (75 MW; read as a search summary only)
- https://www.uh.edu/energy/_docs/thirsty-data.pdf (HARC)
- https://arxiv.org/abs/2609.25437 (Alston et al.)
