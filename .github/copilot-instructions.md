# ERCOT grid data project

- Use Python 3.12, pandas 2.3, and pytest 9.
- Implement only the logic I describe. If it has a gap, such as an empty file or an unreadable value, ask me about it before you write any code. Don't fill it in.
- Write the shortest code that is still easy to explain line by line. Do each step once; don't repeat it for each value.
- Match the style of the existing tests. Work on whole pandas columns instead of looping through rows or handling values one at a time.
- Before you show me code, reread it and remove anything my design doesn't need.
- Get test data from the `fuel_mix` fixture. Never call live ERCOT data in a test.
- Write one check per test. Name the test after what should be true.
- Make failures say where the problem is, such as the column name.
- Never edit existing files in `tests/data_files/`. If I ask for a broken sample, make a new copy and put the faults in the copy.
- Never weaken an assertion to make a test pass.
- When I ask for a change, make the smallest edit that does it. Keep the existing approach and libraries. If you think a bigger change is better, explain why and wait for my answer.
- When reading times, always use `EXPECTED_DATETIME_FORMAT`. Never let pandas work out the format. If `EXPECTED_DATETIME_FORMAT` isn't defined, tell me and wait for my answer.
