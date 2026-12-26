import os
import re
import time
from openai import OpenAI
from playwright.sync_api import sync_playwright

# Rotate this key on cloud.cerebras.ai since it was posted in chat
CEREBRAS_KEY = os.environ.get("CEREBRAS_API_KEY", "CUT OUT MY API KEY")

# Make sure api. is in front and /v1 is at the end
CEREBRAS_BASE_URL = "https://api.cerebras.ai/v1"

SYSTEM_PROMPT = (
    "You are playing a fast trivia word game. Reply with ONLY ONE valid answer—"
    "no punctuation, no quotes, no sentences, no extra words."
)

PROVIDERS = [
    # --- Cerebras Shared Inference Models (3 separate rate-limit pools) ---
    {
        "name": "Cerebras-Qwen-27B",
        "client": OpenAI(api_key=CEREBRAS_KEY, base_url=CEREBRAS_BASE_URL, timeout=1.5, max_retries=0),
        "model": "qwen-3.8-27b",       # ~1,850 tokens/s
        "extra": {"max_tokens": 300},
    },
    {
        "name": "Cerebras-Inkling-2-Small",
        "client": OpenAI(api_key=CEREBRAS_KEY, base_url=CEREBRAS_BASE_URL, timeout=1.5, max_retries=0),
        "model": "inkling-2-small",    # ~1,500 tokens/s
        "extra": {"max_tokens": 300},
    },
    {
        "name": "Cerebras-GPT-OSS-120B",
        "client": OpenAI(api_key=CEREBRAS_KEY, base_url=CEREBRAS_BASE_URL, timeout=1.5, max_retries=0),
        "model": "gpt-oss-120b",       # ~3,000 tokens/s
        "extra": {"reasoning_effort": "low", "max_tokens": 300},
    },
]


def ask_fast_ai(category: str, used_answers: list[str]) -> str:
    """Tries Cerebras models in order, failing over immediately on rate limits."""
    used_str = ", ".join(used_answers) if used_answers else "none"
    user_prompt = f"Category: '{category}'. Already used: {used_str}. Give ONE valid answer:"

    for provider in PROVIDERS:
        try:
            response = provider["client"].chat.completions.create(
                model=provider["model"],
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.7,
                **provider["extra"],
            )
            content = response.choices[0].message.content or ""
            answer = content.strip().strip('"*-. \n')
            if answer:
                return answer
        except Exception as e:
            print(f"[{provider['name']} skipped: {type(e).__name__} - {e}]")
            continue

    return "pass"


def is_match_over(page) -> bool:
    if page.get_by_text("GAME OVER", exact=True).is_visible():
        return True

    end_buttons = page.locator("button").filter(
        has_text=re.compile(r"NEW OPPONENT|REMATCH|JOIN NEXT GAME|PLAY AGAIN", re.I)
    )
    if end_buttons.count() > 0 and end_buttons.first.is_visible():
        return True

    return False


with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=False,
        channel="chrome",
        ignore_default_args=["--enable-automation"],
        args=["--disable-blink-features=AutomationControlled"],
    )
    page = browser.new_page()
    page.goto("https://krillion.io")
    page.locator("button:has(svg path[d^='M2 3h16v3H2'])").click()
    page.get_by_role("link", name="My Krillion").click()
    page.get_by_role("button", name="Continue with Google").click()
    input("Sign in manually in the browser, then press Enter here to let the bot take over...")

    while True:
        try:
            print("\nNavigating to Puffer Party lobby...")
            page.locator("button:has(svg path[d^='M2 3h16v3H2'])").click()
            page.get_by_role("link", name="Puffer Party").click()
            page.get_by_placeholder("what the ring calls you").fill("Bachi")
            page.get_by_role("radio", name="1V1").click()
            page.get_by_role("button", name="RATED").click(force=True)

            print("Waiting for matchmaking to find an opponent...")
            page.locator("div.prompt").last.wait_for(state="visible", timeout=9000000)

            current_prompt = ""
            used_answers = []

            while True:
                if is_match_over(page):
                    print("\nMatch ended! Resetting via main menu...")
                    time.sleep(1.5)
                    break

                answer_box = page.get_by_placeholder("your puffer — type!")
                if not answer_box.is_visible():
                    time.sleep(0.2)
                    continue

                latest_prompt = page.locator("div.prompt").last.inner_text().strip()
                if latest_prompt != current_prompt:
                    current_prompt = latest_prompt
                    used_answers.clear()
                    print(f"\n=== New Round: {current_prompt} ===")

                ai_answer = ask_fast_ai(current_prompt, used_answers)

                if is_match_over(page):
                    print("\nMatch ended while generating answer! Resetting via main menu...")
                    time.sleep(1.5)
                    break

                used_answers.append(ai_answer)
                print(f"Submitting: {ai_answer}")

                try:
                    answer_box.clear(timeout=1500)
                    answer_box.fill(ai_answer, timeout=1500)
                    answer_box.press("Enter", timeout=1500)
                except Exception:
                    print("Input box disappeared right before typing — re-checking match state...")
                    continue

                time.sleep(1.1)

        except Exception as e:
            print("Error during match loop:", e)
            break

    input("Press Enter to close")
    browser.close()