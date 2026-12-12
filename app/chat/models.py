from django.db import models


class Visit(models.Model):
    """One page load. It holds no IP address, no browser string and nothing anyone typed."""

    DEVICES = [("desktop", "Desktop"), ("phone", "Phone"), ("tablet", "Tablet")]

    visit_id = models.CharField(max_length=64, unique=True)
    started = models.DateTimeField(auto_now_add=True, db_index=True)
    seconds = models.PositiveIntegerField("seconds on screen", default=0)
    source = models.CharField(max_length=100, default="direct", db_index=True)
    device = models.CharField(max_length=10, choices=DEVICES, default="desktop")

    class Meta:
        ordering = ["-started"]

    def __str__(self):
        return f"{self.source} at {self.started:%Y-%m-%d %H:%M}"
