import requests
from django.conf import settings
from urllib.parse import quote

BASE_URL = "https://2factor.in/API/V1"


def send_mobile_otp(mobile):
    api_key = settings.TWOFACTOR_API_KEY

    # Add India's country code.
    phone_number = f"91{mobile}"

    url = (
        f"{BASE_URL}/{quote(api_key, safe='')}"
        f"/SMS/{phone_number}/AUTOGEN"
    )

    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()
        data = response.json()

        if data.get("Status") == "Success" and data.get("Details"):
            return {
                "success": True,
                "session_id": data["Details"],
            }

        return {
            "success": False,
            "message": str(data.get("Details", "OTP sending failed.")),
        }

    except (requests.RequestException, ValueError):
        return {
            "success": False,
            "message": "Unable to connect to the SMS service.",
        }


def verify_mobile_otp(session_id, otp):
    api_key = settings.TWOFACTOR_API_KEY

    url = (
        f"{BASE_URL}/{quote(api_key, safe='')}"
        f"/SMS/VERIFY/{quote(str(session_id), safe='')}"
        f"/{quote(str(otp), safe='')}"
    )

    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()
        data = response.json()

        return (
            data.get("Status") == "Success"
            and data.get("Details") == "OTP Matched"
        )

    except (requests.RequestException, ValueError):
        return False