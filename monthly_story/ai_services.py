import json

from django.conf import settings
from google import genai
from google.genai import types


STORY_MODES = {
    "FUNNY": "Funny Mode",
    "REALITY_CHECK": "Reality Check Mode",
    "MOTIVATIONAL": "Motivational Mode",
}


def generate_monthly_story(financial_data, story_mode):

    if story_mode not in STORY_MODES:
        raise ValueError("Invalid storytelling mode selected.")

    api_key = settings.GEMINI_API_KEY

    if not api_key:
        raise ValueError("Gemini API key is not configured.")

    client = genai.Client(api_key=api_key)

    mode_name = STORY_MODES[story_mode]

    instructions = """
    You are FINORA's creative personal finance storytelling assistant.

    Transform the user's actual monthly financial data into an
    engaging, personalised and memorable financial story.

    IMPORTANT RULES:

    1. Use only the financial information provided.
    2. Never invent transactions, amounts, dates or achievements.
    3. Never modify financial figures.
    4. Do not make unsupported assumptions.
    5. Never shame or judge the user.
    6. If information is unavailable, do not guess.
    7. Use simple, natural and engaging English.
    8. Avoid repetitive sentences and generic advice.
    9. Make the story specific to the selected month.
    10. Do not expose sensitive personal information.

    STORY STRUCTURE:

    1. CREATIVE MONTHLY TITLE
       Create a unique and catchy title.

    2. THE MONTH IN A NUTSHELL
       Start with an interesting opening sentence.

    3. THE INCOME CHAPTER
       Describe income and its sources using actual data.

    4. WHERE THE MONEY WENT
       Explain expenses using actual categories and figures.

    5. THE BIGGEST PLOT TWIST
       Highlight an interesting observation supported by the data.

    6. YOUR MONEY MILESTONE
       Identify a genuine positive achievement, if one exists.

    7. THE REALITY CHECK
       Mention an area deserving attention without judging the user.

    8. YOUR NEXT CHAPTER
       End with an encouraging and realistic message.

    STORYTELLING STYLE:

    - Make the story captivating and conversational.
    - Use creative section headings.
    - Use occasional emojis where appropriate.
    - Avoid sounding like a banking statement.
    - Keep paragraphs short and readable.
    - Make observations relevant to actual financial data.
    - Do not force achievements or surprising insights.
    - Avoid unnecessarily repeating financial figures.
    """

    prompt = f"""
    Create a FINORA Monthly Money Story.

    SELECTED STORY MODE:
    {mode_name}

    ACTUAL MONTHLY FINANCIAL DATA:
    {json.dumps(financial_data, indent=2)}

    ADDITIONAL STORYTELLING REQUIREMENTS:

    - Begin with a memorable opening sentence.
    - Create a title reflecting the financial journey.
    - Include interesting income and expense observations.
    - Compare with the previous month if the data is available.
    - Identify genuine financial achievements where supported.
    - Include an interesting observation based on actual data.
    - End with a memorable closing message.

    Never invent comparisons, achievements or surprises.

    MODE-SPECIFIC PERSONALITY:
    """

    if story_mode == "FUNNY":
        prompt += """
        Use light-hearted humour, playful expressions and friendly jokes.
        Make the financial journey entertaining.
        Use occasional emojis.
        Never mock the user's financial situation.
        """

    elif story_mode == "REALITY_CHECK":
        prompt += """
        Be honest, insightful and straightforward.
        Highlight genuine spending patterns and financial observations.
        Use a mature, practical and thought-provoking tone.
        """

    elif story_mode == "MOTIVATIONAL":
        prompt += """
        Be inspiring, warm and encouraging.
        Celebrate genuine progress and financial achievements.
        End with a powerful but realistic motivational message.
        """

    prompt += """
    Return the complete story with clear section headings,
    short paragraphs and readable formatting.

    Do not return JSON or programming code.
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=instructions,
                max_output_tokens=1600,
            ),
        )

        story = (response.text or "").strip()

        if not story:
            raise ValueError("Gemini returned an empty story.")

        return story

    except Exception as error:
        raise RuntimeError(
            f"Gemini API Error: {error}"
        ) from error