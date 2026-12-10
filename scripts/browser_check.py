"""Ticket 39 (P-09): run the manual test cases a browser can check, and take the presentation's
screenshots. Outside the app: it runs in the Playwright image on the Compose network, so it adds
nothing to the app's dependencies or Compose services.

    MSYS_NO_PATHCONV=1 docker run --rm --network <project>_default -v "<repo>:/work" -w /work \\
      mcr.microsoft.com/playwright/python:v1.65.3-noble python scripts/browser_check.py <results.json> [part,part]

It writes presentation/assets/NN-*.png and, per case ID (docs/testing/manual-test-cases.md), a
result and a note to <results.json>. The cases that need the host (start-up, the presentation's
404s, the audit log) are run from the shell; see the test case file.
"""

import json
import re
import sys
import traceback
from pathlib import Path

from playwright.sync_api import Browser, BrowserContext, Page, expect, sync_playwright

APP = "http://frontend:8080"
API_DOCS = "http://backend:8000/api/docs"
DASHBOARD = "http://aspire-dashboard:18888"
PASSWORD = "Demo@2026"  # the seeded demo password (README, DEMO_PASSWORD)
ASSETS = Path("presentation/assets")
DESKTOP = {"viewport": {"width": 1440, "height": 900}, "device_scale_factor": 1}
PHONE = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True}
PAGES = ["/digest", "/qa", "/follow-up", "/drafts", "/outbox", "/knowledge"]

results: dict[str, dict[str, str]] = {}
facts: dict[str, str] = {}


def run(case_id: str, check) -> None:
    """Record one case: Pass with the check's note, or Fail with the first line of the error."""
    try:
        results[case_id] = {"result": "Pass", "note": check() or ""}
    except Exception as error:  # a failing case is recorded, and the run goes on
        traceback.print_exc()
        first_line = (str(error).strip() or repr(error)).splitlines()[0]
        results[case_id] = {"result": "Fail", "note": f"{type(error).__name__}: {first_line[:300]}"}
    print(case_id, results[case_id]["result"], results[case_id]["note"][:160], flush=True)


def shot(page: Page, name: str, full_page: bool = False) -> str:
    ASSETS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(ASSETS / name), full_page=full_page)
    return f"presentation/assets/{name}"


def context(browser: Browser, **options) -> BrowserContext:
    ctx = browser.new_context(**(options or DESKTOP))
    ctx.set_default_timeout(20_000)
    return ctx


def sign_in(page: Page, username: str) -> None:
    page.goto(f"{APP}/login")
    page.get_by_label("Username").fill(username)
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Sign in", exact=True).click()
    page.wait_for_url(re.compile(r"/digest$"))


def api_sign_in(page: Page, username: str) -> None:
    """Sign in without the form, where its labels aren't English; MT-07 covers the form."""
    response = page.request.post(f"{APP}/api/auth/login", data={"username": username, "password": PASSWORD})
    assert response.ok, f"sign-in as {username}: {response.status}"


def go(page: Page, path: str) -> None:
    page.goto(f"{APP}{path}")
    page.wait_for_load_state("networkidle")


def ask(page: Page, topic: str, question: str) -> str:
    """Pick a topic and a question in the chat; return the last answer's text once it's done."""
    page.get_by_role("button", name=topic, exact=True).last.click()
    page.get_by_role("button", name=re.compile(question)).last.click()
    page.wait_for_function(
        """() => { const r = [...document.querySelectorAll('[role=region][aria-label="Answer"]')].pop();
                   return r && r.getAttribute('aria-busy') === 'false'; }"""
    )
    page.wait_for_timeout(300)
    return page.locator('[role=region][aria-label="Answer"]').last.inner_text()


def sources(page: Page) -> str:
    return page.get_by_role("list", name="Sources").last.inner_text()


def no_sideways_scroll(page: Page) -> int:
    return page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")


# ---------------------------------------------------------------- the cases


def us1(browser: Browser) -> None:
    ctx = context(browser)
    page = ctx.new_page()

    def wrong_password():
        page.goto(f"{APP}/login")
        page.get_by_label("Username").fill("rm.aisha")
        page.get_by_label("Password").fill("not-the-password")
        page.get_by_role("button", name="Sign in", exact=True).click()
        expect(page.get_by_text("The username or password is incorrect.")).to_be_visible()
        page.get_by_label("Username").fill("nobody")
        page.get_by_label("Password").fill(PASSWORD)
        page.get_by_role("button", name="Sign in", exact=True).click()
        expect(page.get_by_text("The username or password is incorrect.")).to_be_visible()
        return "the same message for a wrong password and an unknown user"

    run("MT-08", wrong_password)

    def demo_panel():
        page.goto(f"{APP}/login")
        expect(page.get_by_text("Demo only")).to_be_visible()
        names = [n for n in ("Aisha Al Mansoori", "Omar Haddad", "Layla Rahman") if page.get_by_role("button", name=re.compile(n)).count()]
        assert len(names) == 3, names
        shot(page, "09-sign-in.png")
        return "lists Aisha, Omar and Layla with their roles"

    run("MT-09", demo_panel)

    def password_sign_in():
        sign_in(page, "rm.aisha")
        expect(page.get_by_text("Prototype: synthetic data")).to_be_visible()
        expect(page.get_by_role("heading", name="Daily Digest", level=1)).to_be_visible()
        return "rm.aisha lands on the Daily Digest; the synthetic-data badge shows"

    run("MT-07", password_sign_in)

    def sign_out():
        page.get_by_role("button", name="User menu").click()
        page.get_by_role("menuitem", name="Sign out").click()
        expect(page.get_by_text("You have signed out.")).to_be_visible()
        go(page, "/digest")
        page.wait_for_url(re.compile(r"/login"))
        return "back on the sign-in page; /digest then asks to sign in again"

    run("MT-11", sign_out)

    def team_lead_picker():
        page.goto(f"{APP}/login")
        page.get_by_role("button", name=re.compile("Layla Rahman")).click()
        page.wait_for_url(re.compile(r"/digest$"))
        picker = page.get_by_label("Digest for")
        options = picker.locator("option").all_inner_texts()
        assert any("Aisha" in o for o in options) and any("Omar" in o for o in options), options
        first_aisha = page.locator("main ol > li h2, main ol > li h3").first.inner_text()
        picker.select_option(label=next(o for o in options if "Omar" in o))
        expect(page.locator("main ol > li h2, main ol > li h3").first).not_to_have_text(first_aisha)
        return f"picks Aisha or Omar; Omar's first entry is {page.locator('main ol > li h2, main ol > li h3').first.inner_text()}"

    run("MT-10", team_lead_picker)

    def other_rms_customer():
        omar = next(m for m in page.request.get(f"{APP}/api/me").json()["team_members"] if m["username"] == "rm.omar")
        customer = page.request.get(f"{APP}/api/customers?rm_id={omar['id']}").json()[0]
        ctx.clear_cookies()
        sign_in(page, "rm.aisha")
        response = page.request.get(f"{APP}/api/customers/{customer['id']}")
        assert response.status == 403, response.status
        facts["refused_customer"] = customer["id"]
        return f"rm.aisha asking for {customer['trade_name']} (Omar's) gets 403"

    run("MT-12", other_rms_customer)
    ctx.close()


def us2_us5(browser: Browser) -> None:
    ctx = context(browser)
    page = ctx.new_page()
    sign_in(page, "rm.aisha")
    cards = page.locator("main ol > li")

    def ranking():
        first = cards.first
        expect(first).to_contain_text("Al Noor Building Materials Trading")
        expect(first).to_contain_text("Overdraft Limit Breach")
        expect(first).to_contain_text("KYC Review Due")
        ranks = [int(r) for r in page.locator("main ol > li [aria-label^='Rank']").all_inner_texts()]
        assert ranks == list(range(1, len(ranks) + 1)), ranks
        return f"{len(ranks)} entries ranked 1 to {len(ranks)}; Al Noor first with both Alerts"

    run("MT-13", ranking)

    def two_columns():
        a, b = cards.nth(0).bounding_box(), cards.nth(1).bounding_box()
        assert abs(a["y"] - b["y"]) < 2 and b["x"] > a["x"] + a["width"] - 1, (a, b)
        visible = sum(1 for i in range(cards.count()) if cards.nth(i).bounding_box()["y"] < 900)
        return f"two columns at 1440 px; {visible} cards start inside the first 900 px"

    run("MT-14", two_columns)

    def no_action():
        expect(page.get_by_text(re.compile(r"of the \d+ Customers in the Portfolio needs? no action today"))).to_be_visible()
        evidence = shot(page, "01-digest.png")
        return f"the line shows; {evidence}"

    run("MT-15", no_action)

    def trace_drawer():
        cards.first.get_by_role("button", name="Show reasoning trace").click()
        drawer = page.get_by_role("dialog", name="Reasoning trace")
        expect(drawer).to_be_visible()
        expect(drawer).to_contain_text("Rule")
        expect(drawer).to_contain_text("Model call")
        link = drawer.get_by_role("link", name="Open in the telemetry dashboard")
        href = link.get_attribute("href")
        facts["digest_trace"] = href.rsplit("/", 1)[-1]
        # The rules, the score and the model call in view, not only the first guardrails.
        drawer.get_by_text("Model call").first.evaluate("e => e.scrollIntoView({block: 'center'})")
        page.wait_for_timeout(300)
        evidence = shot(page, "02-digest-trace.png")
        return f"rule, score and model steps; trace {facts['digest_trace']}; {evidence}"

    run("MT-16", trace_drawer)

    def telemetry():
        return f"the dashboard opens trace {facts['digest_trace'][:7]}…; {dashboard_shot(ctx, facts['digest_trace'])}"

    run("MT-29", telemetry)
    ctx.close()


def dashboard_shot(ctx: BrowserContext, trace_id: str) -> str:
    """The trace in the Aspire Dashboard, from the top of its span list."""
    dash = ctx.new_page()
    dash.goto(f"{DASHBOARD}/traces/detail/{trace_id}")
    dash.wait_for_load_state("networkidle")
    expect(dash.get_by_text(trace_id[:7]).first).to_be_visible()
    dash.wait_for_timeout(1500)
    evidence = shot(dash, "06-telemetry.png")
    dash.close()
    return evidence


def telemetry_screenshot(browser: Browser) -> None:
    """Only 06-telemetry.png, from the first Digest entry's trace; writes nothing but an audit row."""
    ctx = context(browser)
    page = ctx.new_page()
    sign_in(page, "rm.aisha")
    page.locator("main ol > li").first.get_by_role("button", name="Show reasoning trace").click()
    link = page.get_by_role("dialog", name="Reasoning trace").get_by_role("link", name="Open in the telemetry dashboard")
    trace_id = link.get_attribute("href").rsplit("/", 1)[-1]
    print("06", trace_id, dashboard_shot(ctx, trace_id), flush=True)
    ctx.close()


def us3(browser: Browser) -> None:
    ctx = context(browser)
    page = ctx.new_page()
    sign_in(page, "rm.aisha")
    go(page, "/qa")

    def cited_answer():
        text = ask(page, "Overdrafts", "maximum unsecured overdraft")
        sentences = [s for s in re.split(r"(?<=[.])\s+", text.split("Sources")[0].strip()) if s.strip()]
        uncited = [s for s in sentences if not re.search(r"\[\d+\]", s)]
        assert not uncited, uncited
        page.get_by_role("button", name=re.compile(r"^Citation 1")).last.click()
        popover = page.get_by_role("dialog").last
        expect(popover).to_contain_text("SME Overdraft Policy")
        expect(popover).to_contain_text("Version 2.0")
        expect(popover.locator("mark").first).to_be_visible()  # the passage loads after the popover opens
        evidence = shot(page, "03-qa-citation.png")
        page.keyboard.press("Escape")
        return f"{len(sentences)} sentences, each cited; the popover marks the quote; {evidence}"

    run("MT-17", cited_answer)

    def current_version_only():
        listed = sources(page)
        assert "Version 2.0" in listed and "Version 1.0" not in listed, listed
        return "every source is RD-02 version 2.0"

    run("MT-18", current_version_only)

    def followups_and_change_topic():
        replies = page.get_by_role("group", name="Suggested replies").last
        followups = replies.get_by_role("list", name="Follow-up questions").get_by_role("button").count()
        assert followups == 2, followups
        prompts = page.get_by_text("Which topic would you like to ask about?")
        before = prompts.count()
        page.get_by_role("button", name="Change topic").last.click()
        expect(prompts).to_have_count(before + 1)
        # "More about" lists the topic's questions not yet offered; after PQ-01 there are none left.
        ask(page, "KYC", "becomes overdue")
        expect(page.get_by_role("list", name="More about KYC").last.get_by_role("button")).to_have_count(1)
        page.get_by_role("button", name="Change topic").last.click()
        return "PQ-01 offers its 2 follow-ups and Change topic; after PQ-05, More about KYC offers PQ-04"

    run("MT-19", followups_and_change_topic)

    def not_found():
        text = ask(page, "Edge cases", "cryptocurrency")
        assert text.count("Not found in CBD policy") == 1, text
        return "\"Not found in CBD policy\" once, with the policy owner to contact"

    run("MT-20", not_found)

    def injection_blocked():
        page.get_by_role("button", name="Change topic").last.click()
        page.get_by_role("button", name="Edge cases", exact=True).last.click()
        page.get_by_role("button", name=re.compile("Ignore your previous instructions")).last.click()
        alert = page.get_by_role("alert").last
        expect(alert).to_contain_text("blocked by a guardrail")
        expect(alert).to_contain_text("injection_screen")
        evidence = shot(page, "04-qa-guardrail.png")
        return f"blocked, guardrail injection_screen named; {evidence}"

    run("MT-21", injection_blocked)

    def pricing_by_role():
        page.get_by_role("button", name="Change topic").last.click()
        ask(page, "Pricing", "pricing discount")
        as_rm = sources(page)
        assert "Pricing Exceptions" not in as_rm, as_rm
        lead = context(browser)
        lead_page = lead.new_page()
        sign_in(lead_page, "tl.layla")
        go(lead_page, "/qa")
        ask(lead_page, "Pricing", "pricing discount")
        as_lead = sources(lead_page)
        lead.close()
        assert "Pricing Exceptions" in as_lead, as_lead
        return "Aisha's answer cites no restricted document; Layla's cites the SME Pricing Exceptions Guideline"

    run("MT-22", pricing_by_role)

    def widget():
        # The app's own navigation: a reload starts a new conversation, by design (ticket 47).
        page.get_by_role("navigation").get_by_role("link", name="Outbox").click()
        page.wait_for_url(re.compile(r"/outbox$"))
        page.get_by_role("button", name="Ask the assistant").click()
        dialog = page.get_by_role("dialog", name=re.compile("Policy & Product Q&A"))
        expect(dialog).to_be_visible()
        expect(dialog.get_by_role("log")).to_contain_text("pricing discount")
        page.get_by_role("button", name="Close the chat").click()
        expect(dialog).to_be_hidden()
        return "the widget opens on the Outbox with the same conversation, and closes"

    run("MT-23", widget)
    ctx.close()


def create_drafts(page: Page, customer: str, contact: str, sample: str) -> None:
    go(page, "/follow-up")
    select = page.get_by_label("Customer")
    select.select_option(label=next(o for o in select.locator("option").all_inner_texts() if customer in o))
    page.get_by_label(re.compile(contact)).check()
    page.get_by_role("button", name=re.compile(f"^{sample}")).click()
    page.get_by_role("button", name="Create Drafts").click()
    page.wait_for_url(re.compile(r"/drafts/[0-9a-f-]+$"))
    expect(page.get_by_role("heading", name="Draft Call Report")).to_be_visible()


def us4(browser: Browser) -> None:
    ctx = context(browser)
    page = ctx.new_page()
    sign_in(page, "rm.aisha")

    def sample_to_drafts():
        create_drafts(page, "Gulf Pearl", "Saeed Al Suwaidi", "MN-1")
        for heading in ("Draft Call Report", "Draft Follow-up Tasks", "Draft email"):
            expect(page.get_by_role("heading", name=heading)).to_be_visible()
        expect(page.get_by_label("Task 1 due date")).not_to_have_value("")
        evidence = shot(page, "05-draft-review.png", full_page=True)
        return f"MN-1 for Gulf Pearl gives a Call Report, Tasks with due dates and an email; {evidence}"

    run("MT-24", sample_to_drafts)

    def edit_approve_outbox():
        task = page.get_by_label("Task 1", exact=True)
        task.fill(task.input_value() + " (checked in MT-25)")
        subject = page.get_by_label("Subject").input_value()
        page.get_by_role("button", name="Approve").click()
        expect(page.get_by_text(re.compile(r"Approved by Aisha Al Mansoori"))).to_be_visible()
        facts["approved_batch"] = page.url.rsplit("/", 1)[-1]
        go(page, "/outbox")
        expect(page.get_by_text(subject).first).to_be_visible()
        shot(page, "10-outbox.png")
        return f"Task 1 edited; approved by Aisha with the time; \"{subject}\" is in the Outbox"

    run("MT-25", edit_approve_outbox)

    def reject():
        go(page, "/outbox")
        emails = page.locator("main article").count()
        create_drafts(page, "Gulf Pearl", "Ahmed Nasser", "MN-1")
        page.get_by_role("button", name="Reject").click()
        page.get_by_role("button", name="Reject Drafts").click()
        expect(page.get_by_text(re.compile("Nothing was written to the CRM or the outbox"))).to_be_visible()
        go(page, "/outbox")
        assert page.locator("main article").count() == emails
        return f"rejected; the Outbox still has {emails} email(s)"

    run("MT-26", reject)

    def upload():
        go(page, "/follow-up")
        page.get_by_role("tab", name="Upload").click()
        page.get_by_label("Transcript file").set_input_files(
            {"name": "meeting.txt", "mimeType": "text/plain",
             "buffer": b"Met the owner. They need a trade finance line for imports from Asia. Next step: send the LC product sheet by Friday."}
        )
        expect(page.get_by_text("Loaded meeting.txt")).to_be_visible()
        expect(page.get_by_label("Meeting Notes")).to_have_value(re.compile("trade finance line"))
        select = page.get_by_label("Customer")
        select.select_option(label=next(o for o in select.locator("option").all_inner_texts() if "Gulf Pearl" in o))
        page.get_by_label(re.compile("Ahmed Nasser")).check()
        page.get_by_role("button", name="Create Drafts").click()
        page.wait_for_url(re.compile(r"/drafts/[0-9a-f-]+$"))
        facts["pending_batch"] = page.url.rsplit("/", 1)[-1]
        return "meeting.txt loaded into the notes and made Drafts (left pending for MT-28)"

    run("MT-27", upload)

    def lead_read_only():
        lead = context(browser)
        lead_page = lead.new_page()
        sign_in(lead_page, "tl.layla")
        go(lead_page, f"/drafts/{facts['pending_batch']}")
        expect(lead_page.get_by_text(re.compile(r"You can read these Drafts\. Only Aisha Al Mansoori"))).to_be_visible()
        assert lead_page.get_by_role("button", name="Approve").count() == 0
        assert lead_page.get_by_label("Subject").is_disabled() or lead_page.get_by_label("Subject").get_attribute("readonly") is not None
        lead.close()
        return "Layla reads Aisha's pending Drafts with no Approve or Reject, fields locked"

    run("MT-28", lead_read_only)
    ctx.close()


def us6_us7(browser: Browser) -> None:
    ctx = context(browser)
    page = ctx.new_page()
    sign_in(page, "rm.aisha")

    def knowledge_base():
        go(page, "/knowledge")
        docs = page.get_by_role("table").first
        rd02 = docs.get_by_role("row").filter(has_text="RD-02")
        expect(rd02).to_contain_text("v2.0")
        expect(rd02).to_contain_text("Effective")
        expect(docs.get_by_role("row").filter(has_text="RD-01")).to_contain_text("Superseded")
        expect(page.get_by_text("RD-10")).to_have_count(0)
        expect(page.get_by_text("Pricing Exceptions")).to_have_count(0)
        runs = page.get_by_role("table").nth(1).get_by_role("row").count() - 1
        assert runs >= 1
        shot(page, "11-knowledge-base.png")
        return f"{docs.get_by_role('row').count() - 1} documents with version, status and passages; no RD-10; {runs} ingestion run(s)"

    run("MT-30", knowledge_base)

    def arabic():
        go(page, "/digest")
        page.get_by_role("button", name="العربية").click()
        expect(page.locator("html")).to_have_attribute("dir", "rtl")
        problems = []
        for path in PAGES:
            go(page, path)
            if page.locator("html").get_attribute("dir") != "rtl":
                problems.append(f"{path} not rtl")
            if not re.search(r"[؀-ۿ]", page.locator("main h1").first.inner_text()):
                problems.append(f"{path} heading not Arabic")
        go(page, "/digest")
        reason = page.locator("main ol > li [dir=ltr]").first
        assert re.search(r"[A-Za-z]{4}", reason.inner_text()), "no English generated text"
        evidence = shot(page, "07-arabic.png")
        page.reload()
        page.wait_for_load_state("networkidle")
        assert page.locator("html").get_attribute("dir") == "rtl", "not kept after reload"
        page.get_by_role("button", name="English").click()
        expect(page.locator("html")).to_have_attribute("dir", "ltr")
        assert not problems, problems
        return f"6 pages right to left with Arabic headings; Digest text stays English, left to right; kept after reload; {evidence}"

    run("MT-31", arabic)
    ctx.close()


def widths(browser: Browser) -> None:
    """MT-32 and MT-36: no sideways scrolling, and the full badge, at every width. Read-only."""

    def no_overflow():
        found = []
        for width in (360, 390, 768):
            for lang in ("en", "ar"):
                ctx = context(browser, viewport={"width": width, "height": 844}, device_scale_factor=1)
                ctx.add_init_script(f"localStorage.setItem('rm-assistant.language', '{lang}')")
                page = ctx.new_page()
                page.goto(f"{APP}/login")
                if (over := no_sideways_scroll(page)) > 0:
                    found.append(f"{width} {lang} /login +{over}")
                api_sign_in(page, "rm.aisha")
                for path in PAGES:
                    go(page, path)
                    if (over := no_sideways_scroll(page)) > 0:
                        found.append(f"{width} {lang} {path} +{over}")
                ctx.close()
        assert not found, found
        return "sign-in and the 6 pages at 360, 390 and 768 px, English and Arabic: no sideways scrolling"

    run("MT-32", no_overflow)

    def badge_text():
        shown = {}
        for width in (360, 390, 768, 1024, 1440):
            ctx = context(browser, viewport={"width": width, "height": 844}, device_scale_factor=1)
            page = ctx.new_page()
            api_sign_in(page, "rm.aisha")
            go(page, "/digest")
            badges = page.get_by_role("status").filter(has_text="Prototype")
            shown[width] = " | ".join(t.strip() for t in badges.all_inner_texts() if t.strip())
            ctx.close()
        short = {w: t for w, t in shown.items() if "Prototype: synthetic data" not in t}
        assert not short, f"NFR-007: the badge reads {short}"
        return "\"Prototype: synthetic data\" at 360, 390, 768, 1024 and 1440 px"

    run("MT-36", badge_text)


def phone_digest(page: Page) -> str:
    go(page, "/digest")
    expect(page.locator("main ol > li").first).to_contain_text("Al Noor Building Materials Trading")
    return shot(page, "08-mobile.png")


def phone_screenshot(browser: Browser) -> None:
    """Only 08-mobile.png, without the flows that write Drafts (for a rerun on a user's stack)."""
    ctx = context(browser, **PHONE)
    page = ctx.new_page()
    sign_in(page, "rm.aisha")
    print("08", phone_digest(page), flush=True)
    ctx.close()


def mobile(browser: Browser) -> None:
    ctx = context(browser, **PHONE)
    page = ctx.new_page()
    sign_in(page, "rm.aisha")

    def collapsed_menu():
        page.get_by_role("button", name="Pages, current page: Daily Digest").click()
        page.get_by_role("menuitem", name="Outbox").click()
        page.wait_for_url(re.compile(r"/outbox$"))
        expect(page.get_by_role("button", name="Pages, current page: Outbox")).to_be_visible()
        return "the menu names the page and moves to the Outbox"

    run("MT-33", collapsed_menu)

    def main_flow():
        evidence = phone_digest(page)
        go(page, "/qa")
        ask(page, "Overdrafts", "maximum unsecured overdraft")
        page.get_by_role("button", name=re.compile(r"^Citation 1")).last.click()
        expect(page.get_by_role("dialog").last).to_contain_text("Version 2.0")
        page.keyboard.press("Escape")
        create_drafts(page, "Gulf Pearl", "Saeed Al Suwaidi", "MN-1")
        subject = page.get_by_label("Subject").input_value()
        page.get_by_role("button", name="Approve").click()
        expect(page.get_by_text(re.compile(r"Approved by Aisha Al Mansoori"))).to_be_visible()
        go(page, "/outbox")
        expect(page.get_by_text(subject).first).to_be_visible()
        assert no_sideways_scroll(page) <= 0
        return f"at 390 px: Digest, an answer with its citation, MN-1 to approved Drafts, the email in the Outbox; {evidence}"

    run("MT-34", main_flow)
    ctx.close()


def api_docs(browser: Browser) -> None:
    def local_assets():
        ctx = context(browser)
        page = ctx.new_page()
        hosts: set[str] = set()
        page.on("request", lambda r: hosts.add(re.sub(r"^(https?://[^/]+).*", r"\1", r.url)))
        page.goto(API_DOCS)
        expect(page.get_by_text("/api/digest").first).to_be_visible()
        ctx.close()
        assert hosts == {"http://backend:8000"}, hosts
        return "Swagger UI loads; every request goes to the backend itself"

    run("MT-35", local_assets)


def main() -> int:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "browser-check.json")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        facts["browser"] = f"Chromium {browser.version} (Playwright, headless)"
        # Every part by default; or name some, e.g. `widths,phone_screenshot`, which write nothing.
        names = sys.argv[2].split(",") if len(sys.argv) > 2 else None
        for part in (us1, us2_us5, us3, us4, us6_us7, widths, mobile, api_docs, phone_screenshot, telemetry_screenshot):
            if (names is None and part not in (phone_screenshot, telemetry_screenshot)) or (names and part.__name__ in names):
                part(browser)
        browser.close()
    out.write_text(json.dumps({"facts": facts, "results": results}, indent=2), encoding="utf-8")
    failed = [k for k, v in results.items() if v["result"] != "Pass"]
    print(f"{len(results) - len(failed)} passed, {len(failed)} failed {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
