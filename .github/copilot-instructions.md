# ERCOT grid data project

- Use Python 3.12, pandas 2.3, and pytest 9.
- Implement only the logic I describe. If it has a gap, ask me about it. Don't fill it in.
- Get test data from the `fuel_mix` fixture. Never call live ERCOT data in a test.
- Write one check per test. Name the test after what should be true.
- Make failures say where the problem is, such as the column name.
- Never edit `tests/data_files/` or weaken an assertion to make a test pass. The only exception is if explicitly directed to create a copy of an existing spreadsheet with intentional faults in it.
- When I ask for a change, make the smallest edit that does it. Keep the existing approach and libraries. If you think a bigger change is better, explain why and wait for my answer.
- When reading times, always use `EXPECTED_DATETIME_FORMAT`. Never let pandas work out the format, unless `EXPECTED_DATETIME_FORMAT` is not defined, in which case let me know and wait for my answer.