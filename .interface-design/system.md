# Design system

**For:** a Lubbock resident, often on a phone, who wants a plain and neutral answer.
**Feel:** a clear public notice, not a tech dashboard.

## Rules
- **The answer is the headline.** Each page's h1 states the result. The site name stays small.
- **Supply is water.** Blue means water supply, money that lowers bills, or a control. Nothing else.
- **Demand is the text color; the comparison is gray and dashed.** No red, green or orange: color must
  not suggest data centers are good or bad.
- **Sentences, not number boxes.** Key figures are bold inside plain sentences.
- **Label lines directly** and mark every year demand rises above supply.
- Main choices sit on the page. Details go in the side panel, inside expanders.

## Values
- Headings: Overpass 700, 40 / 24 / 20px (h1 is 28px on phones). Body: Public Sans 16px
- Text width: 44rem. Page width: 68rem
- Depth: thin borders only, no shadows. Corners: 6px. Side panel matches the page background
- Colors: `.streamlit/config.toml` and `app/charts.py`. Change both together
- Gaps between sections: `st.space("medium")`
- Chart axes that don't start at zero: the water fill fades out, so it doesn't imply a total
