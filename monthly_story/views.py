import calendar
from datetime import date
from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_http_methods

from .models import MonthlyStory
from .services import get_monthly_financial_data
from .ai_services import generate_monthly_story
from .pdf_services import generate_story_pdf


@login_required
@require_http_methods(["GET", "POST"])
def monthly_story_view(request):

    today = date.today()

    months = [
        (number, calendar.month_name[number])
        for number in range(1, 13)
    ]

    years = list(range(2025, today.year + 2))

    if request.method == "POST":

        try:
            selected_month = int(request.POST.get("month"))
            selected_year = int(request.POST.get("year"))

        except (TypeError, ValueError):

            messages.error(
                request,
                "Please select a valid month and year."
            )

            selected_month = today.month
            selected_year = today.year

        story_mode = request.POST.get(
            "story_mode",
            "REALITY_CHECK"
        )

        valid_modes = [
            choice[0]
            for choice in MonthlyStory.STORY_MODE_CHOICES
        ]

        if story_mode not in valid_modes:
            story_mode = "REALITY_CHECK"

        if (
            not 1 <= selected_month <= 12
            or not 2000 <= selected_year <= today.year + 1
        ):

            messages.error(
                request,
                "Invalid month or year selected."
            )

            selected_month = today.month
            selected_year = today.year

        try:

            financial_data = get_monthly_financial_data(
                request.user,
                selected_month,
                selected_year
            )

            generated_story = generate_monthly_story(
                financial_data,
                story_mode
            )

            MonthlyStory.objects.update_or_create(
                user=request.user,
                month=selected_month,
                year=selected_year,
                story_mode=story_mode,
                defaults={
                    "generated_story": generated_story,
                    "financial_data": financial_data,
                }
            )

            messages.success(
                request,
                "Your Monthly Money Story has been generated!"
            )

        except Exception as error:

            financial_data = get_monthly_financial_data(
                request.user,
                selected_month,
                selected_year
            )

            generated_story = ""

            messages.error(
                request,
                f"Unable to generate your story: {error}"
            )

    else:

        # Do not automatically display previously generated stories.

        selected_month = today.month
        selected_year = today.year
        story_mode = "REALITY_CHECK"

        financial_data = get_monthly_financial_data(
            request.user,
            selected_month,
            selected_year
        )

        generated_story = ""

    context = {
        "months": months,
        "years": years,
        "selected_month": selected_month,
        "selected_year": selected_year,
        "selected_mode": story_mode,
        "financial_data": financial_data,
        "generated_story": generated_story,
    }

    return render(
        request,
        "monthly_story/monthly_story.html",
        context
    )


@login_required
def download_monthly_story_pdf(request):

    try:

        selected_month = int(request.GET.get("month"))
        selected_year = int(request.GET.get("year"))

        story_mode = request.GET.get(
            "story_mode",
            "REALITY_CHECK"
        )

        if not 1 <= selected_month <= 12:
            raise ValueError("Invalid month.")

        if story_mode not in [
            choice[0]
            for choice in MonthlyStory.STORY_MODE_CHOICES
        ]:
            raise ValueError("Invalid story mode.")

        monthly_story = get_object_or_404(
            MonthlyStory,
            user=request.user,
            month=selected_month,
            year=selected_year,
            story_mode=story_mode
        )

        pdf_content = generate_story_pdf(
            month=calendar.month_name[selected_month],
            year=selected_year,
            story_mode=story_mode,
            story=monthly_story.generated_story
        )

        filename = (
            f"FINORA_Monthly_Story_"
            f"{selected_month}_{selected_year}.pdf"
        )

        return FileResponse(
            BytesIO(pdf_content),
            as_attachment=True,
            filename=filename,
            content_type="application/pdf"
        )

    except (ValueError, TypeError):

        messages.error(
            request,
            "Invalid story details."
        )

        return redirect("monthly_story:monthly_story")