import os
import random
import string
import sys
import time
from colorama import Fore, init
from playwright.sync_api import sync_playwright

# تفعيل الألوان في الطرفية
init(autoreset=True)

GLOBAL_COUNTRIES = [
    "us",
    "gb",
    "de",
    "fr",
    "ca",
    "nl",
    "br",
    "in",
    "jp",
    "sg",
    "au",
    "eg",
    "tr",
    "it",
    "es",
    "pl",
    "se",
    "ch",
    "mx",
    "ar",
]


def parse_phone_number(raw_number):
    clean = raw_number.strip()
    if not clean.startswith("+"):
        clean = "+" + clean

    known_prefixes = [
        "+996",
        "+966",
        "+971",
        "+965",
        "+974",
        "+973",
        "+968",
        "+962",
        "+961",
        "+963",
        "+964",
        "+970",
        "+972",
        "+249",
        "+212",
        "+213",
        "+216",
        "+218",
        "+20",
        "+90",
        "+44",
        "+49",
        "+33",
        "+39",
        "+34",
        "+7",
        "+1",
    ]

    for pref in known_prefixes:
        if clean.startswith(pref):
            return pref, clean[len(pref):]

    return clean[:4], clean[4:]


def process_single_number(p, proxy_country_input, phone_prefix, local_number):
    if proxy_country_input == "all":
        current_country = random.choice(GLOBAL_COUNTRIES)
    else:
        current_country = proxy_country_input

    proxy_config = {
        "server": "http://proxy.geonode.io:9000",
        "username": f"geonode_NM8uz1Cb0c-country-{current_country}",
        "password": "f87855bf-9a20-4a48-94c6-9b836e92fc45",
    }

    browser = None
    try:
        browser = p.chromium.launch(
            headless=True,
            proxy=proxy_config,
            args=[
                "--ignore-certificate-errors",
                "--disable-gpu",
                "--no-sandbox",
                "--disable-dev-shm-usage",
            ],
        )

        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                " (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
            ),
            ignore_https_errors=True,
        )

        page = context.new_page()
        page.goto(
            "https://dodopizza.me/en/podgorica",
            wait_until="domcontentloaded",
            timeout=60000,
        )

        # 1. النقر على زر Log in
        login_btn = page.locator("button:has-text('Log in')").first
        login_btn.wait_for(state="visible", timeout=25000)
        login_btn.click(force=True)

        # 2. اختيار كود الدولة
        prefix_btn = page.locator("button:has-text('+')").first
        prefix_btn.wait_for(state="visible", timeout=15000)
        prefix_btn.click(force=True)
        page.wait_for_timeout(1000)

        target_option = page.locator(f"text='{phone_prefix}'").first
        if target_option.is_visible(timeout=3000):
            target_option.click(force=True)
        else:
            search_input = page.locator(
                "input[placeholder*='Search'], input[type='text']"
            ).last
            if search_input.is_visible(timeout=2000):
                search_input.fill(phone_prefix.replace("+", ""))
                page.wait_for_timeout(1000)
                page.locator(f"text='{phone_prefix}'").first.click(force=True)
            else:
                return False, "Prefix not found"

        page.wait_for_timeout(1000)

        # 3. إدخال الرقم المحلي
        phone_input = page.locator("input[placeholder='Cell phone']").first
        phone_input.wait_for(state="visible", timeout=10000)
        phone_input.click()
        phone_input.fill(local_number)

        # 4. الضغط على Continue
        continue_btn = page.locator("button:has-text('Continue')").first
        continue_btn.wait_for(state="visible", timeout=8000)
        continue_btn.click(force=True)

        # 5. التحقق الصارم من ظهور خانة الرمز
        page.wait_for_timeout(4000)
        try:
            code_input = page.locator(
                "input[autocomplete='one-time-code'], "
                "input[placeholder*='Code'], "
                "input[maxlength='4'], "
                "input[maxlength='6'], "
                "input[data-testid*='code']"
            ).first

            if code_input.is_visible(timeout=6000):
                return True, "Success"
        except:
            pass

        return False, "Code input did not appear"

    except Exception as e:
        return False, str(e)
    finally:
        if browser:
            try:
                browser.close()
            except:
                pass


def main():
    file_path = "number.txt"

    if not os.path.exists(file_path):
        print(f"{Fore.RED}[!] File '{file_path}' not found!")
        return

    with open(file_path, "r", encoding="utf-8") as f:
        numbers = [line.strip() for line in f if line.strip()]

    if not numbers:
        print(f"{Fore.RED}[!] '{file_path}' is empty!")
        return

    # قراءة كود الدولة من متغيرات البيئة (مناسب للعمل التلقائي على GitHub Actions)
    proxy_country = os.getenv("PROXY_COUNTRY", "all").strip().lower()
    print(f"{Fore.CYAN}[*] Using Proxy Country: {proxy_country}")

    print(f"\n{Fore.CYAN}[*] Processing {len(numbers)} numbers...\n")
    print("=" * 45)

    success_count = 0
    fail_count = 0
    current_index = 0

    try:
        with sync_playwright() as p:
            for raw_num in numbers:
                current_index += 1
                prefix, local_num = parse_phone_number(raw_num)
                success, err_msg = process_single_number(
                    p, proxy_country, prefix, local_num
                )

                progress_str = f"[{current_index}/{len(numbers)}]"

                if success:
                    success_count += 1
                    print(
                        f"{progress_str} {Fore.GREEN}[✔] {raw_num}"
                        f" {Fore.LIGHTBLACK_EX}-> Sent Successfully"
                    )
                else:
                    fail_count += 1
                    short_err = err_msg.split("\n")[0][:35]
                    print(
                        f"{progress_str} {Fore.RED}[✖] {raw_num}"
                        f" {Fore.YELLOW}-> Failed ({short_err})"
                    )

                time.sleep(1.5)

    except KeyboardInterrupt:
        print(f"\n\n{Fore.YELLOW}[!] Process interrupted by user.")

    print("\n" + "=" * 45)
    print(f"{Fore.CYAN}                 SUMMARY STATS                ")
    print("=" * 45)
    print(f"{Fore.GREEN} [☺] Successful : {success_count}")
    print(f"{Fore.RED} [X] Failed     : {fail_count}")
    print("=" * 45)


if __name__ == "__main__":
    main()
