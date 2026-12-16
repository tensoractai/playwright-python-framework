from asyncio import timeout
import csv
from datetime import datetime
import inspect
import json
import os
import allure
import time
from dotenv import load_dotenv
import logging
import re
import pytest
import requests
import msal
from PIL import Image, ImageChops, ImageEnhance

class Helpers:
    _screenshot_failures = []
    _used_otp_message_ids = set()

    def assert_screenshot_comparisons(self):
        if Helpers._screenshot_failures:
            failures = "\n".join(Helpers._screenshot_failures)
            Helpers._screenshot_failures.clear()
            raise AssertionError(f"Screenshot comparison failures:\n{failures}")

    def __init__(self, page):
        self.page = page
        self.REPORT_FILE = f"reports/TestResults_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        self.logger = logging.getLogger(__name__)
        load_dotenv()

    def fetch_dotenv(self, key):
        value = os.getenv(key)
        if value is None:
            raise ValueError(f"{key} not found in .env")
        if value.startswith("QA_"):
            referenced_value = os.getenv(value)
            if referenced_value is None:
                raise ValueError(f"Referenced variable '{value}' not found in .env")
            return referenced_value
        return value

    def write_test_results(self, status, message=""):
        test_name = inspect.stack()[1].function
        os.makedirs("reports", exist_ok=True)
        file_exists = os.path.exists(self.REPORT_FILE)
        with open(self.REPORT_FILE, "a", newline="") as file:
            writer = csv.writer(file)
            if not file_exists:
                writer.writerow([
                    "Test Name",
                    "Status",
                    "Execution Time",
                    "Message"
                ])
            writer.writerow([
                test_name,
                status,
                datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
                message
            ])

    def handle_failure(self, message=""):
        self.logger.error(f"Test failed: {message}")

        try:
            self.attach_screenshot(name="Last Seen Screenshot", full_page=True)
        except Exception as screenshot_error:
            self.logger.error(f"Failed to capture failure screenshot: {screenshot_error}")
        try:
            self.attach_allure(name="Failure Stack Trace", text=message)
        except Exception as allure_error:
            self.logger.error(f"Failed to attach failure log to Allure: {allure_error}")

    def attach_screenshot(self, name="Screenshot", full_page=True):
        try:
            test_folder = getattr(pytest, "current_test_folder", "")
            test_file = getattr(pytest, "current_test_file", "")
            if test_folder and test_file:
                screenshot_dir = os.path.join("screenshots", test_folder, test_file)
            else:
                screenshot_dir = "screenshots"
            os.makedirs(screenshot_dir, exist_ok=True)

            safe_name = re.sub(r'[^\w\-_\. ]', '_', name)
            file_path = os.path.join(screenshot_dir, f"{safe_name}.png")

            screenshot_bytes = self.page.screenshot(path=file_path, full_page=full_page)
            allure.attach(
                screenshot_bytes,
                name=name,
                attachment_type=allure.attachment_type.PNG
            )
            self.logger.info(f"Screenshot saved locally at: {file_path} and visible to Allure: {name}")
            return file_path
        except Exception as e:
            self.logger.error(f"Failed to capture screenshot. Error: {e}")
            raise

    def compare_screenshot(self, name, locator=None, threshold=0.01):
        """
        Validates screenshot comparison against a base screenshot.
        Folder pattern:
          Base:   ScreenshotValidation/Base_Screenshots/<folder>/<testcase>/<name>.png
          Actual: ScreenshotValidation/Actual_Screenshots/<folder>/<testcase>/<name>.png
          Diff:   ScreenshotValidation/Diff_Screenshots/<folder>/<testcase>/<name>.png

        - If Base screenshot does not exist, saves current screenshot as Base screenshot and logs to allure.
        - If Base screenshot exists, compares Actual vs Base screenshot. If mismatch exceeds threshold,
          generates Diff image, attaches Base, Actual, and Diff images to Allure report, and fails test.
        """
        folder_name = getattr(pytest, "current_test_folder", "") or "default_folder"
        testcase_name = getattr(pytest, "current_test_file", "") or "default_testcase"

        safe_name = re.sub(r'[^\w\-_\. ]', '_', name)
        if not safe_name.endswith(".png"): filename = f"{safe_name}.png"
        else: filename = safe_name

        base_dir = os.path.join("ScreenshotValidation", "Base_Screenshots", folder_name, testcase_name)
        actual_dir = os.path.join("ScreenshotValidation", "Actual_Screenshots", folder_name, testcase_name)
        diff_dir = os.path.join("ScreenshotValidation", "Diff_Screenshots", folder_name, testcase_name)

        os.makedirs(base_dir, exist_ok=True)
        os.makedirs(actual_dir, exist_ok=True)
        os.makedirs(diff_dir, exist_ok=True)

        base_path = os.path.join(base_dir, filename)
        actual_path = os.path.join(actual_dir, filename)
        diff_path = os.path.join(diff_dir, filename)

        # Capture current screenshot
        if locator is not None:
            locator.wait_for(state="visible", timeout=10000)
            self.page.wait_for_timeout(300)
            img_rect = locator.evaluate(
                "el => { const r = el.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; }"
            )
            is_in_iframe = locator.evaluate("() => window !== window.parent")
            if is_in_iframe:
                iframe_box = self.page.locator("iframe").first.bounding_box() or {"x": 0, "y": 0}
                clip = {
                    "x": max(0, iframe_box["x"] + img_rect["x"]),
                    "y": max(0, iframe_box["y"] + img_rect["y"]),
                    "width": img_rect["width"],
                    "height": img_rect["height"],
                }
            else:
                clip = {
                    "x": max(0, img_rect["x"]),
                    "y": max(0, img_rect["y"]),
                    "width": img_rect["width"],
                    "height": img_rect["height"],
                }

            if clip["width"] > 0 and clip["height"] > 0:
                screenshot_bytes = self.page.screenshot(path=actual_path, clip=clip)
            else:
                screenshot_bytes = locator.screenshot(path=actual_path)
        else:
            screenshot_bytes = self.page.screenshot(path=actual_path, full_page=True)

        # 1. Base screenshot creation if not existing
        if not os.path.exists(base_path):
            with open(base_path, "wb") as f:
                f.write(screenshot_bytes)
            self.logger.info(f"Base screenshot created at: {base_path}")
            allure.attach.file(
                base_path,
                name=f"Base Screenshot Created - {safe_name}", attachment_type=allure.attachment_type.PNG)
            return True

        # 2. Compare Base vs Actual screenshot
        base_img = Image.open(base_path).convert("RGB")
        actual_img = Image.open(actual_path).convert("RGB")

        if base_img.size != actual_img.size:
            actual_img = actual_img.resize(base_img.size)

        diff = ImageChops.difference(base_img, actual_img)
        bbox = diff.getbbox()

        if bbox is None:
            self.logger.info(f"Screenshot comparison PASSED for '{name}' (0 diff pixels).")
            allure.attach.file(actual_path, name=f"Screenshot Comparison PASSED - {safe_name}", attachment_type=allure.attachment_type.PNG)
            return True

        diff_bytes = diff.tobytes()
        non_zero_bytes = sum(1 for b in diff_bytes if b > 10)
        total_bytes = len(diff_bytes)
        diff_ratio = non_zero_bytes / total_bytes if total_bytes > 0 else 0.0

        if diff_ratio <= threshold:
            self.logger.info(f"Screenshot comparison PASSED for '{name}' (diff ratio: {diff_ratio:.4f} <= threshold {threshold}).")
            allure.attach.file(actual_path, name=f"Screenshot Comparison PASSED - {safe_name}", attachment_type=allure.attachment_type.PNG)
            return True

        # Generate Diff image highlighting differences
        diff_enhanced = ImageEnhance.Brightness(diff).enhance(3.0)
        diff_enhanced.save(diff_path)

        # Attach Base, Actual, and Diff screenshots to Allure Report
        allure.attach.file(base_path, name=f"BASE Screenshot - {safe_name}", attachment_type=allure.attachment_type.PNG)
        allure.attach.file(actual_path, name=f"ACTUAL Screenshot - {safe_name}", attachment_type=allure.attachment_type.PNG)
        allure.attach.file(diff_path, name=f"DIFF Screenshot (Mismatch: {diff_ratio:.2%}) - {safe_name}", attachment_type=allure.attachment_type.PNG)

        error_msg = f"Screenshot comparison FAILED for '{name}'. Base and Actual screenshots do not match (Diff Ratio: {diff_ratio:.2%})."
        self.logger.error(error_msg)
        allure.attach(
            error_msg,
            name=f"Screenshot Comparison FAILED - {safe_name}",
            attachment_type=allure.attachment_type.TEXT
        )
        self._screenshot_failures.append(error_msg)
        return False

    def attach_allure(self, name="Attachment", text=""):
        try:
            allure.attach(text, name=name,
                attachment_type=allure.attachment_type.TEXT
            )
            self.logger.info(f"Allure attachment added: {name}")
        except Exception as e:
            self.logger.error(f"Failed to attach text to Allure report. Error: {e}")
            raise

    def fetch_otp_from_microsoft(self, timeout=120):
        """
        Fetch OTP from the dedicated Microsoft 365 automation mailbox.

        Required in .env:
            MICROSOFT_TENANT_ID
            MICROSOFT_CLIENT_ID
            MICROSOFT_CLIENT_SECRET
            MICROSOFT_OTP_EMAIL
        """

        tenant_id = self.fetch_dotenv("MICROSOFT_TENANT_ID")
        client_id = self.fetch_dotenv("MICROSOFT_CLIENT_ID")
        client_secret = self.fetch_dotenv("MICROSOFT_CLIENT_SECRET")
        otp_email = self.fetch_dotenv("MICROSOFT_OTP_EMAIL") or os.getenv("MICROSOFT_OTP_EMAIL")
        if not tenant_id: raise ValueError("MICROSOFT_TENANT_ID is not configured in .env")
        if not client_id: raise ValueError("MICROSOFT_CLIENT_ID is not configured in .env")
        if not client_secret: raise ValueError("MICROSOFT_CLIENT_SECRET is not configured in .env")
        if not otp_email: raise ValueError("MICROSOFT_OTP_EMAIL is not configured in .env")

        authority = f"https://login.microsoftonline.com/{tenant_id}"
        scope = ["https://graph.microsoft.com/.default"]
        app = msal.ConfidentialClientApplication(
            client_id=client_id,
            client_credential=client_secret,
            authority=authority
        )
        start_time = time.time()
        min_received_time = start_time - 5
        while time.time() - start_time < timeout:
            print("Checking Microsoft mailbox for new OTP...")
            try:
                token_result = app.acquire_token_for_client(scopes=scope)
                if "access_token" not in token_result:
                    error = token_result.get("error")
                    description = token_result.get("error_description")
                    raise Exception(f"Microsoft authentication failed: {error} - {description}")
                access_token = token_result["access_token"]
                headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}
                endpoint = f"https://graph.microsoft.com/v1.0/users/{otp_email}/mailFolders/inbox/messages"
                params = {
                    "$top": "10",
                    "$orderby": "receivedDateTime desc",
                    "$select": "id,subject,from,receivedDateTime,bodyPreview,body"
                }
                response = requests.get(endpoint, headers=headers, params=params, timeout=30)
                response.raise_for_status()
                messages = response.json().get("value", [])
                for message in messages:
                    msg_id = message.get("id")
                    if msg_id and msg_id in Helpers._used_otp_message_ids:
                        continue
                    received_time = message.get("receivedDateTime", "")
                    if received_time:
                        try:
                            received_dt = datetime.fromisoformat(
                                received_time.replace("Z", "+00:00")
                            )
                            if received_dt.timestamp() < min_received_time:
                                continue
                        except Exception as e:
                            print(f"Unable to parse received time: {e}")

                    subject = message.get("subject", "")
                    body_preview = message.get("bodyPreview", "")
                    body_content = message.get("body", {}).get("content", "")
                    clean_body = re.sub(r'<[^>]+>', ' ', body_content)
                    combined_text = f"{subject} {body_preview} {clean_body}"

                    otp_match = (
                        re.search(r"(?:one-time password|otp|verification code).*?\b(\d{4,8})\b", combined_text, re.IGNORECASE | re.DOTALL) or
                        re.search(r"\b(\d{6})\b", combined_text) or
                        re.search(r"\b(\d{4,8})\b", combined_text)
                    )
                    if otp_match:
                        otp_value = otp_match.group(1) if otp_match.groups() else otp_match.group(0)
                        if msg_id:
                            Helpers._used_otp_message_ids.add(msg_id)
                        print(f"NEW OTP received successfully: {otp_value}")
                        return otp_value
            except requests.RequestException as e:
                err_msg = str(e)
                if hasattr(e, 'response') and e.response is not None:
                    try:
                        err_msg += f" | Details: {e.response.text}"
                    except Exception:
                        pass
                print(f"Microsoft Graph API error: {err_msg}")
            except Exception as e:
                print(f"Microsoft OTP fetch error: {e}")
            print("New OTP email not received yet. Waiting 5 seconds...")
            time.sleep(5)
        raise Exception(f"OTP not received within {timeout} seconds.")


    def resolve_next_index(self, existing_list, pattern):
        if "{i}" not in pattern:
            return 1
        i = 1
        while pattern.format(i=i) in existing_list:
            i += 1
        return i

    def resolve_latest_index(self, existing_list, pattern):
        if "{i}" not in pattern:
            return 1
        matched_indices = []
        for name in existing_list:
            prefix, suffix_pat = pattern.split("{i}", 1)
            escaped_prefix = re.escape(prefix)
            escaped_suffix = re.escape(suffix_pat)
            match = re.match(rf"^{escaped_prefix}(\d+){escaped_suffix}$", name)
            if match:
                matched_indices.append(int(match.group(1)))
        if matched_indices:
            return max(matched_indices)
        return 1

    def save_runtime_data(self, key, value, filepath="reports/execution_state.json"):
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        data = {}
        if os.path.exists(filepath):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                data = {}
        data[key] = value
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)

    def get_runtime_data(self, key, default=None, filepath="reports/execution_state.json"):
        if os.path.exists(filepath):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get(key, default)
            except Exception:
                pass
        return default