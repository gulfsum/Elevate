# Usability journeys (EUNOIA 3.0)

Automated interaction tests for journeys A–H from the 3.0 brief, run against the clickable preview at phone size (390×844), in light and dark mode, with an axe-core WCAG 2.2 AA scan on each key screen.

These are automated checks and an expert inspection. They are not results from real participants.

```
npm run build:demo
(cd demo/dist && python3 -m http.server 8765) &
npm i --no-save axe-core@4         # or set AXE_PATH
node demo/usability/journeys.cjs /tmp/journeys      # PASS/FAIL per check, screenshots, results.json
node demo/usability/screen-metrics.cjs /tmp/metrics light   # how much is on each main screen
```
