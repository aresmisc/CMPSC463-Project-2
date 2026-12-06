# CareRoute demonstration narration

**Presenters:** Junhao Lin and SiNing Wang

**Target length:** approximately 1 minute 40 seconds. The included MP4 is a
captioned screen demonstration without audio. This script can be read aloud
when recording a narrated version; speaking is not specified as mandatory in
the provided assignment.

| Time | What to show | What to say |
|---|---|---|
| 0:00–0:10 | Open the application with the default search. | Our project is CareRoute, an affordable clinic finder. It uses a graph algorithm to recommend the closest clinic that meets a patient's service, insurance, and appointment budget. |
| 0:10–0:24 | Show the four search fields and the $50 result. | Here I start from Home, select primary care and Community Plan, and enter a fifty-dollar budget. Riverside Clinic is recommended. It is five miles away and the estimated appointment cost is forty dollars. |
| 0:24–0:36 | Show the highlighted route, then the comparison table. | Dijkstra's algorithm calculates the shortest road distances. The table explains why each clinic qualifies or is excluded. Northside is closer, but its eighty-dollar appointment is over budget. Hilltop has no road connection from Home. |
| 0:36–0:50 | Change the budget to $30 and search. | When I reduce the budget to thirty dollars, the recommendation changes to Community Clinic. The appointment costs twenty-five dollars, but the trip is longer at eight miles. |
| 0:50–1:02 | Change the budget to $15 and search. | With a fifteen-dollar budget, no reachable clinic qualifies. The application shows that result clearly instead of recommending an option that breaks the budget. |
| 1:02–1:16 | Use a $50 budget and switch to Standard Plan. | Changing insurance also changes eligibility and the estimated price. Under Standard Plan, Riverside costs thirty-five dollars, while Community Clinic does not accept this option for primary care. |
| 1:16–1:28 | Choose Dental care, Community Plan, and a $50 budget. | For dental care, the system selects Eastside Dental. It is seven miles away, and the estimated appointment cost is thirty dollars. |
| 1:28–1:40 | Return to the default search and show the recommendation. | We verified the algorithm with a manual example, automated tests, and a runtime comparison. All data here is fictional. The project demonstrates how shortest paths and eligibility checks can support healthcare access decisions. |

Keep the demonstration focused on actual searches and results. The detailed
pseudocode, complexity analysis, and test evidence are in the report.
