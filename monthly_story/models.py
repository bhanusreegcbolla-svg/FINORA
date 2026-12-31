from django.db import models
from django.conf import settings


class MonthlyStory(models.Model):

    FUNNY = 'FUNNY'
    REALITY_CHECK = 'REALITY_CHECK'
    MOTIVATIONAL = 'MOTIVATIONAL'

    STORY_MODE_CHOICES = [
        (FUNNY, 'Funny Mode'),
        (REALITY_CHECK, 'Reality Check Mode'),
        (MOTIVATIONAL, 'Motivational Mode'),
    ]

    # User who owns this story
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='monthly_stories'
    )

    # Selected month and year
    month = models.PositiveSmallIntegerField()
    year = models.PositiveSmallIntegerField()

    # Selected storytelling style
    story_mode = models.CharField(
        max_length=20,
        choices=STORY_MODE_CHOICES,
        default=REALITY_CHECK
    )

    # Generated monthly story
    generated_story = models.TextField()

    # Financial data used to generate the story
    financial_data = models.JSONField(default=dict)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-year', '-month']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'month', 'year', 'story_mode'],
                name='unique_monthly_story_per_user_mode'
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.month}/{self.year} - {self.story_mode}"