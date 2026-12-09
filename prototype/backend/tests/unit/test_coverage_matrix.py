"""The coverage matrix reads requirement IDs from spec.md and from test names (plan §11)."""

from tests.coverage_matrix import build_matrix, ids_in_test_name, spec_ids, names_in_test_source

SPEC = """
- **FR-024** Below the threshold the assistant says it can't find an answer.
- **FR-130** Every acceptance scenario has an automated test.
- **AS-1.1a** Given the sign-in page, when I enter a seeded username...
- **AS-3.6** Given two versions, only the effective one is used.
- **AS-4.1** Given Follow-up, I can paste, upload or (c) dictate.
- **AS-8.5** Given the images are built, offline still works.
- **NFR-005 Separate stores:** CRM data and the rest are separate.
- **SC-006** In a test that tries every write path...
Mentions such as FR-999 or AS-9.9 in running text are not definitions.
"""


def test_spec_ids_reads_only_definitions_in_document_order():
    assert spec_ids(SPEC) == ["FR-024", "FR-130", "AS-1.1a", "AS-3.6", "AS-4.1", "AS-8.5", "NFR-005", "SC-006"]


def test_ids_in_python_test_names():
    assert ids_in_test_name("test_FR_024_not_found_below_threshold") == {"FR-024"}
    assert ids_in_test_name("test_AS_3_6_superseded_version_excluded") == {"AS-3.6"}
    assert ids_in_test_name("test_AS_1_1a_password_sign_in") == {"AS-1.1a"}
    assert ids_in_test_name("test_AS_2_4_and_FR_016_order_is_fixed") == {"AS-2.4", "FR-016"}
    assert ids_in_test_name("test_NFR_005_and_SC_006_write_paths") == {"NFR-005", "SC-006"}
    assert ids_in_test_name("test_health_reports_databases") == set()


def test_ids_in_frontend_test_titles():
    assert ids_in_test_name("FR-131: language switch mirrors the layout") == {"FR-131"}
    assert ids_in_test_name("AS-7.2 generated text stays left to right") == {"AS-7.2"}


def test_names_in_python_and_typescript_sources():
    py = "def helper():\n    pass\n\nasync def test_FR_024_refusal(client):\n    ...\ndef test_plain():\n    ...\n"
    ts = 'describe("DigestEntryCard", () => {\n  it("FR-131: shows chips", () => {});\n  test(\'AS-7.2 ltr\', () => {});\n});\n'
    assert names_in_test_source(py, "test_x.py") == ["test_FR_024_refusal", "test_plain"]
    assert names_in_test_source(ts, "Card.test.tsx") == ["DigestEntryCard", "FR-131: shows chips", "AS-7.2 ltr"]


def test_titles_of_vitest_each_tables_are_read():
    source = """
    it.each([
      ["an RM", RM, kb.rm],
      ["the Team Lead", LEAD, kb.lead],
    ])("AS-6.2: %s sees no Restricted Document", async (_, user) => {});
    test.each(cases)('FR-111: %s stays English', () => {});
    it("AS-6.3: runs are listed", () => {});
    """
    assert names_in_test_source(source, "kb.test.tsx") == [
        "AS-6.2: %s sees no Restricted Document", "FR-111: %s stays English", "AS-6.3: runs are listed",
    ]


def test_build_matrix_marks_covered_manual_and_missing():
    rows = build_matrix(
        spec_ids(SPEC),
        {"test_FR_024_not_found": "tests/a.py", "test_AS_4_1_paste_and_upload": "tests/b.py"},
        manual={"AS-4.1c": "dictation", "AS-8.5": "offline"},
    )
    status = {row.id: row.status for row in rows}
    assert status["FR-024"] == "covered"
    assert status["AS-4.1"] == "covered"
    assert status["AS-4.1c"] == "manual"  # a listed manual part gets its own row
    assert status["AS-8.5"] == "manual"
    assert status["FR-130"] == "missing"
    assert [r.tests for r in rows if r.id == "FR-024"] == [["test_FR_024_not_found"]]
