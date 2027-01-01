import io
import json

from django.conf import settings

from google import genai
from google.genai import types

from docx import Document
from openpyxl import load_workbook


SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".xlsx",
    ".png",
    ".jpg",
    ".jpeg",
}


def extract_text_from_word(file_bytes):
    """Extract text from a Word document."""

    document = Document(io.BytesIO(file_bytes))

    paragraphs = [
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    return "\n".join(paragraphs)


def extract_text_from_excel(file_bytes):
    """Extract text from an Excel workbook."""

    workbook = load_workbook(
        io.BytesIO(file_bytes),
        data_only=True,
        read_only=True
    )

    extracted_text = []

    for sheet in workbook.worksheets:

        extracted_text.append(
            f"\nSheet: {sheet.title}\n"
        )

        for row in sheet.iter_rows(values_only=True):

            values = [
                str(value)
                for value in row
                if value is not None
            ]

            if values:
                extracted_text.append(" | ".join(values))

    workbook.close()

    return "\n".join(extracted_text)


def extract_financial_events(uploaded_file):

    extension = (
        uploaded_file.name.rsplit(".", 1)[-1].lower()
        if "." in uploaded_file.name
        else ""
    )

    extension = f".{extension}"

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported document format.")

    api_key = settings.GEMINI_API_KEY

    if not api_key:
        raise ValueError("Gemini API key is not configured.")

    file_bytes = uploaded_file.read()

    if not file_bytes:
        raise ValueError("The uploaded document is empty.")

    client = genai.Client(api_key=api_key)

    prompt = """
    You are FINORA's financial document extraction assistant.

    Analyse the supplied financial document and identify financial events.

    Extract the following information for every event:

    1. title
    2. event_type: INCOME, EXPENSE or REMINDER
    3. amount
    4. category
    5. due_date in YYYY-MM-DD format
    6. notes

    IMPORTANT RULES:

    - Extract only information supported by the document.
    - Never invent financial amounts or dates.
    - Do not assume a payment has been completed.
    - Upcoming bills and payments should be EXPENSE.
    - Expected salary, refunds or other incoming money should be INCOME.
    - General financial deadlines can be REMINDER.
    - If an amount is unavailable, return null.
    - If a date is unavailable, return null.
    - Do not guess missing information.
    - Do not treat historical transactions as upcoming events.
    - Preserve the original financial values.
    - If the document contains multiple relevant events, extract each separately.

    Return only valid JSON using this structure:

    {
        "events": [
            {
                "title": "Electricity Bill",
                "event_type": "EXPENSE",
                "amount": 1500.00,
                "category": "Bills & Payments",
                "due_date": "2027-01-15",
                "notes": "Extracted from the uploaded document."
            }
        ]
    }

    If no relevant financial events are found, return:

    {
        "events": []
    }
    """

    try:

        if extension in [".pdf", ".png", ".jpg", ".jpeg"]:

            mime_types = {
                ".pdf": "application/pdf",
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
            }

            document_part = types.Part.from_bytes(
                data=file_bytes,
                mime_type=mime_types[extension]
            )

            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=[
                    prompt,
                    document_part
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    max_output_tokens=3000,
                )
            )

        elif extension == ".docx":

            extracted_text = extract_text_from_word(file_bytes)

            if not extracted_text.strip():
                raise ValueError(
                    "No readable text found in the Word document."
                )

            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt + "\n\nDOCUMENT CONTENT:\n" + extracted_text,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    max_output_tokens=3000,
                )
            )

        elif extension == ".xlsx":

            extracted_text = extract_text_from_excel(file_bytes)

            if not extracted_text.strip():
                raise ValueError(
                    "No readable data found in the Excel document."
                )

            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt + "\n\nDOCUMENT CONTENT:\n" + extracted_text,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    max_output_tokens=3000,
                )
            )

        else:
            raise ValueError("Unsupported document format.")

        result = json.loads(response.text)

        if not isinstance(result, dict):
            raise ValueError("Invalid AI response format.")

        events = result.get("events")

        if not isinstance(events, list):
            raise ValueError("AI response does not contain a valid events list.")

        return events

    except json.JSONDecodeError as error:
        raise ValueError(
            "Gemini returned an invalid JSON response."
        ) from error

    except Exception as error:
        raise RuntimeError(
            f"Document extraction failed: {error}"
        ) from error