"""Visitor counting: what one visit records, and the totals shown in the admin."""

import re
from datetime import timedelta

from django.db.models import Avg, Count
from django.db.models.functions import TruncDate
from django.utils import timezone

from .models import Visit

KEEP_DAYS = 90
MAX_SECONDS = 4 * 60 * 60
# A page reports every 15 seconds; this leaves room for a few visitors behind one address.
REPORTS_PER_MINUTE = 60

# Anything else (an email address, markup) is not a source name and is ignored.
_SOURCE = re.compile(r"[a-z0-9][a-z0-9 ._-]{0,99}")
# One name per place, whichever address or app it sends visitors from.
PLACES = {
    "linkedin": ("linkedin.com", "lnkd.in", "com.linkedin.android"),
    "x": ("x.com", "t.co", "twitter.com", "twitter", "com.twitter.android"),
    "github": ("github.com", "com.github.android"),
    "website": ("mugunthjc.dev",),
}
_BOT = re.compile(r"bot\b|crawl|spider|slurp|headless|facebookexternalhit", re.IGNORECASE)


def is_bot(agent):
    return not agent or bool(_BOT.search(agent))


def device_of(agent):
    if "iPad" in agent or "Tablet" in agent or ("Android" in agent and "Mobile" not in agent):
        return "tablet"
    return "phone" if "Mobi" in agent or "iPhone" in agent else "desktop"


def _clean(value):
    value = str(value or "").strip().lower().removeprefix("www.")
    return value if _SOURCE.fullmatch(value) else ""


def _name(source):
    """The place's name if it is one we know (subdomains included), else the source unchanged."""
    for name, domains in PLACES.items():
        if any(source == domain or source.endswith("." + domain) for domain in domains):
            return name
    return source


def source_of(utm, referrer, host):
    """A utm_source tag if the link had one, else the referring site, else "direct"."""
    own = host.split(":")[0].lower().removeprefix("www.")
    referrer = _clean(referrer)
    return _name(_clean(utm) or (referrer if referrer != own else "") or "direct")


def purge(now=None):
    Visit.objects.filter(started__lt=(now or timezone.now()) - timedelta(days=KEEP_DAYS)).delete()


def record(visit_id, seconds, source, device):
    seconds = max(0, min(seconds, MAX_SECONDS))
    visit, created = Visit.objects.get_or_create(
        visit_id=visit_id, defaults={"seconds": seconds, "source": source, "device": device})
    if created:
        purge()
    else:
        # Reports can arrive out of order, so the time only ever grows.
        Visit.objects.filter(pk=visit.pk, seconds__lt=seconds).update(seconds=seconds)


def duration(seconds):
    minutes, seconds = divmod(round(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h {minutes:02d}m"
    return f"{minutes}m {seconds:02d}s" if minutes else f"{seconds}s"


def _bars(rows):
    """Add each row's bar length, as a percentage of the longest."""
    top = max((row["count"] for row in rows), default=0)
    return [{**row, "percent": round(100 * row["count"] / top) if top else 0} for row in rows]


def summary(now=None):
    today = timezone.localdate(now or timezone.now())

    def last(days):
        return Visit.objects.filter(started__date__gt=today - timedelta(days=days))

    month = last(30)
    per_day = dict(last(14).annotate(day=TruncDate("started")).values("day")
                   .annotate(count=Count("id")).order_by().values_list("day", "count"))
    days = [today - timedelta(days=back) for back in range(14)]
    return {
        "totals": [("Today", last(1).count()), ("Last 7 days", last(7).count()), ("Last 30 days", month.count())],
        "average": duration(month.aggregate(value=Avg("seconds"))["value"] or 0),
        "sources": _bars(list(month.values("source").annotate(count=Count("id"))
                              .order_by("-count", "source")[:10])),
        "days": _bars([{"date": day, "count": per_day.get(day, 0)} for day in days]),
    }
