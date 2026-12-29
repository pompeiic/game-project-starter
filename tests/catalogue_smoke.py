"""Run with Playwright and Edge. No server, network requests or real installs."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
SKILLS = json.loads((ROOT / "skills.json").read_text(encoding="utf-8-sig"))
PAGE = (ROOT / "index.html").as_uri()


def check(page):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(3000)
    page.goto(PAGE)
    get = page.locator
    assert page.evaluate("window.starterSkills") == SKILLS
    assert get("#choices button").count() == len(SKILLS)
    assert get("#tasks input").count() == len(SKILLS)
    assert get("#setup h3").count() == 5
    assert "Start Studio Desk.cmd" in get("#setup").inner_text()
    assert get('nav a[href="./library.html"]').count() == 1
    assert not get("#fallback").is_visible()
    # Beginners: a download, three steps, a picture of the app and a way in by symptom.
    assert get('.hero a[href$="main.zip"]').is_visible() and get("#start .steps li").count() == 3
    assert get("#milestones .steps li").count() == 7
    assert get("#start img").evaluate("img => img.decode().then(() => img.naturalWidth)") >= 1200
    names = {s["name"] for s in SKILLS}
    picks = get(".picks a").evaluate_all("links => links.map(a => a.hash.slice(1))")
    assert len(picks) >= 10 and set(picks) <= names, set(picks) - names
    get('.picks a[href="#playtest-handoff"]').click()
    get("#name:text-is('Playtest handoff')").wait_for()
    entries = get(".resource-group li")
    guide = ROOT / "template/.agents/skills/game-resource-index/references/resources.md"
    assert entries.count() == sum("](https://" in line and line.startswith("| ") for line in guide.read_text("utf8").splitlines())
    assert get('.resource-group a[href="#game-marketing"]').count() >= 3
    get('nav a[href="#resources"]').click()
    get("#resource-query").fill("Handcraft wrist")
    assert get(".resource-group li:visible").count() == 1
    get(".resource-group li:visible a").last.click()
    assert page.url.endswith("#animation-prop-interaction")
    get("#resource-query").fill("nomatch1234")
    assert get("#resource-count").text_content() == "0 resources"
    get("#resource-query").fill("")
    assert entries.count() == get(".resource-group li:visible").count()
    for i, skill in enumerate(SKILLS):
        name = skill["name"]
        assert (ROOT / "template/.agents/skills" / name / "SKILL.md").is_file()
        get("#choices button").nth(i).click()
        assert get("#name").text_content() == skill["title"]
        assert get("#description").text_content() == skill["description"]
        assert get("#source").get_attribute("href").endswith(f"/{name}/SKILL.md")
        assert get("#tasks label").nth(i).text_content().endswith(skill["check"])
        assert page.url.endswith("#" + name)
        for host, directory, prefix in [("codex", ".agents", "$"), ("claude", ".claude", "/")]:
            get("#" + host).click()
            assert get("#prompt").text_content() == prefix + name + " " + skill["prompt"]
            cmd = get("#install").text_content()
            assert cmd == rf".\start.ps1 -SkillsOnly -Skill {name} -Destination 'D:\Projects\Example\{directory}\skills'"
    get("#choices button").last.press("Home")
    get("#choices button").first.press("ArrowDown")
    assert get("#choices button").nth(1).evaluate("e => e === document.activeElement")
    # Both permission paths, with no access to the user's clipboard.
    page.evaluate("""Object.defineProperty(navigator, 'clipboard', {
        configurable: true, value: {writeText: async t => {window.copied = t}}
    })""")
    get('[data-copy="install"]').click()
    assert page.evaluate("window.copied") == get("#install").text_content()
    page.evaluate("() => { navigator.clipboard.writeText = async () => { throw Error('denied') } }")
    get('[data-copy="prompt"]').click()
    assert page.evaluate("getSelection().toString()") == get("#prompt").text_content()
    get("#query").fill("nonsense-with-no-results")
    assert get("#empty").is_visible() and not get("#details").is_visible()
    get("#clear").click()
    assert get("#query").evaluate("e => e === document.activeElement")
    for group in {s["category"] for s in SKILLS}:
        get("#category").select_option(group)
        assert get("#choices button:visible").count() == sum(s["category"] == group for s in SKILLS)
    get("#category").select_option("")
    get("#query").fill("UNREAL-REGRESSION")
    assert get("#choices button:visible").count() >= 1
    target = next(i for i, s in enumerate(SKILLS) if s["name"] == "unreal-regression")
    get("#choices button").nth(target).press("Enter")
    assert get("#details").evaluate("e => e === document.activeElement")
    get("#checkLink").click()
    box = get("#tasks input").nth(target)
    box.wait_for()
    assert box.evaluate("e => e === document.activeElement")
    box.press("Space")
    assert get("#progress").evaluate("e => e.value") == 1
    page.reload()
    assert box.is_checked()
    get("#reset").click()
    assert not box.is_checked()
    get("#reset").click()
    assert box.is_checked()
    get("#tasks a").nth(target).click()
    get("#details").wait_for()
    assert page.url.endswith("#unreal-regression")
    page.goto(PAGE + "#research-before-implementation")
    page.reload()
    assert "research-before-implementation" in get("#install").text_content()
    for w in (320, 390, 768, 1280, 1920):
        page.set_viewport_size({"width": w, "height": 800})
        get("#choices button").first.click()
        if w <= 760:
            assert get("#back").is_visible()
            get("#back").click()
            assert get("#choices button").first.evaluate("e => e === document.activeElement")
        for tab in ("#guide", "#browse"):
            get(tab).click()
            page.wait_for_selector(tab + "[aria-current]")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), w
    get("nav a[href='#setup']").click()
    assert get("#setup").bounding_box()["y"] < 100
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge")
        check(browser.new_page())
        # Sandboxed browsers may turn off local storage. The checks still work in memory.
        private = browser.new_page()
        private.add_init_script("Object.defineProperty(window, 'localStorage', {get: () => {throw Error()}})")
        private.goto(PAGE + "#field-guide")
        private.locator("#tasks input").first.check()
        assert "this tab" in private.locator("#storage").text_content()
        assert private.locator("#progress").evaluate("e => e.value") == 1
        static = browser.new_page(java_script_enabled=False)
        static.goto(PAGE)
        assert static.locator("#fallback a").is_visible() and static.locator("#setup").is_visible()
        assert static.locator("#resources li a").first.is_visible()
        browser.close()
    print(f"PASS {len(SKILLS)} skills, both hosts, 5 widths, search, guide, deep links, clipboard and setup")
