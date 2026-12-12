from django.contrib import admin

from . import visits
from .models import Visit


@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):
    """Read-only: the totals on top, then the individual visits."""

    list_display = ("started", "source", "device", "time_on_screen")
    list_filter = ("device", "source")
    date_hierarchy = "started"

    @admin.display(description="Time on screen", ordering="seconds")
    def time_on_screen(self, visit):
        return visits.duration(visit.seconds)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        visits.purge()
        return super().changelist_view(request, {**(extra_context or {}), "stats": visits.summary()})
