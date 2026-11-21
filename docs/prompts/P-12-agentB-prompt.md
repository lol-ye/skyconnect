You are Agent B on the SkyConnect project. Read AGENTS.md, then docs/prompts/P-12-part117-spec.md, which is your exact spec.

Write tests/test_compliance.py covering every row of the spec's "Required test cases" table. Write the tests from the spec only: do not read or modify app/compliance/api.py or app/crew/api.py (another agent is implementing them right now). Do not create or modify any other file, and do not run git commands.

Use pytest, fixed UTC datetimes, small helper functions to keep cases readable, and parametrize the boundary cases. Use the existing fixtures in tests/conftest.py. Synthetic data only.

You may not be able to run the tests successfully until the implementation exists; that's expected. Make sure the file at least imports cleanly as Python syntax (`.venv/Scripts/python -m py_compile tests/test_compliance.py`). Finish with a short summary listing the test names.
