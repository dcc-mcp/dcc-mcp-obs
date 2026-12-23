# Red, green, refactor

Inspect the production contract and existing tests first. For an explicit TDD request, write a meaningful regression test and observe its natural failure before implementation. For other changes, choose regression coverage according to behavior and risk; a typo or presentation-only edit does not require an artificial failing test.

1. Define expected behavior against production APIs. Avoid tests that mirror implementation, duplicated cases, fabricated failures, or hardcoded developer paths.
2. Run the targeted test. Confirm a failure is caused by the behavior under repair, not setup or syntax.
3. Make the smallest fix, run the test again, and refactor while keeping it green. Use repository-required checks plus checks justified by the changed boundary.
4. Report actual commands and outcomes. If the required environment is unavailable, keep that verification explicitly pending; a static check does not prove a host/integration result. Use an available appropriate runner or the project's CI procedure without claiming unrun tests passed.

Use existing task tracking only when useful. No mandatory TaskCreate/TodoWrite dependency and no routine confirmation between red and green. Commit according to the project's contract; avoid pushing deliberately broken changes unless an authorized CI-only validation procedure requires it. Stop re-running unchanged passing checks without a new reason.
