from datetime import timedelta

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.utils import timezone

from . import safety, visits
from .models import Visit

LAPTOP = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/140.0 Safari/537.36"
PHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148"
TABLET = "Mozilla/5.0 (Linux; Android 15; SM-X700) AppleWebKit/537.36 Chrome/140.0 Safari/537.36"
BOT = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
ID = "0123456789abcdef0123456789abcdef"


class VisitApiTests(TestCase):
    def setUp(self):
        safety.limiter.reset()

    def report(self, agent=LAPTOP, **body):
        body = {"id": ID, "seconds": 0, "referrer": "", "utm": "", **body}
        return self.client.post("/api/visit", body, content_type="application/json", headers={"user-agent": agent})

    def test_records_source_and_device(self):
        response = self.report(PHONE, referrer="www.linkedin.com")
        self.assertEqual(response.status_code, 204)
        visit = Visit.objects.get()
        self.assertEqual((visit.source, visit.device, visit.seconds), ("linkedin", "phone", 0))

    def test_later_reports_grow_the_time_and_never_shrink_it(self):
        self.report(seconds=0, referrer="news.ycombinator.com")
        self.report(seconds=45)
        self.report(seconds=30)
        visit = Visit.objects.get()
        self.assertEqual((visit.seconds, visit.source), (45, "news.ycombinator.com"))

    def test_time_is_capped_and_cannot_be_negative(self):
        self.report(seconds=10 ** 9)
        self.assertEqual(Visit.objects.get().seconds, visits.MAX_SECONDS)
        self.report(id="f" * 32, seconds=-5)
        self.assertEqual(Visit.objects.get(visit_id="f" * 32).seconds, 0)

    def test_utm_source_wins_over_referrer(self):
        self.report(referrer="t.co", utm="Resume")
        self.assertEqual(Visit.objects.get().source, "resume")

    def test_known_places_share_one_name_however_the_visitor_arrived(self):
        for referrer, utm, name in (
                ("www.linkedin.com", "", "linkedin"), ("lnkd.in", "", "linkedin"), ("com.linkedin.android", "", "linkedin"),
                ("t.co", "", "x"), ("x.com", "", "x"), ("", "twitter", "x"), ("github.com", "", "github"),
                ("mugunthjc.dev", "", "website"), ("", "Website", "website"), ("netflix.com", "", "netflix.com")):
            self.assertEqual(visits.source_of(utm, referrer, "testserver"), name, (referrer, utm))

    def test_own_host_empty_and_junk_count_as_direct(self):
        for number, body in enumerate(({"referrer": "testserver"}, {}, {"referrer": "<script>", "utm": "a@b.com"})):
            self.report(id=str(number) * 32, **body)
        self.assertEqual(list(Visit.objects.values_list("source", flat=True)), ["direct"] * 3)

    def test_bots_and_signed_in_staff_are_not_counted(self):
        self.assertEqual(self.report(BOT).status_code, 204)
        self.client.force_login(User.objects.create_user("boss", is_staff=True))
        self.assertEqual(self.report().status_code, 204)
        self.assertEqual(Visit.objects.count(), 0)

    def test_bad_bodies_are_refused(self):
        for body in ("not json", "[1]", {"id": "short", "seconds": 1}, {"id": ID, "seconds": "soon"}):
            response = self.client.post("/api/visit", body, content_type="application/json")
            self.assertEqual(response.status_code, 400, body)
        self.assertEqual(Visit.objects.count(), 0)

    def test_needs_a_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post("/api/visit", {"id": ID}, content_type="application/json")
        self.assertEqual(response.status_code, 403)

    def test_is_rate_limited_without_using_up_questions(self):
        codes = [self.report().status_code for _ in range(visits.REPORTS_PER_MINUTE + 1)]
        self.assertEqual(codes[-2:], [204, 429])
        self.assertTrue(safety.limiter.allow("127.0.0.1", 1, 60))

    def test_new_visit_deletes_records_past_the_keeping_time(self):
        old = Visit.objects.create(visit_id="a" * 32)
        Visit.objects.filter(pk=old.pk).update(started=timezone.now() - timedelta(days=visits.KEEP_DAYS + 1))
        self.report()
        self.assertEqual(list(Visit.objects.values_list("visit_id", flat=True)), [ID])

    def test_tablet_is_told_apart(self):
        self.report(TABLET)
        self.assertEqual(Visit.objects.get().device, "tablet")


class VisitStatsTests(TestCase):
    def add(self, number, days_ago=0, **fields):
        visit = Visit.objects.create(visit_id=f"{number:032d}", **fields)
        Visit.objects.filter(pk=visit.pk).update(started=self.now - timedelta(days=days_ago))

    def setUp(self):
        self.now = timezone.now().replace(hour=12)

    def test_summary_counts_days_sources_and_average_time(self):
        self.add(1, seconds=10, source="linkedin.com")
        self.add(2, seconds=30, source="linkedin.com")
        self.add(3, days_ago=3, seconds=20)
        self.add(4, days_ago=20, seconds=60, source="github.com")
        stats = visits.summary(self.now)
        self.assertEqual([count for _, count in stats["totals"]], [2, 3, 4])
        self.assertEqual(stats["average"], "30s")
        self.assertEqual(stats["sources"][0], {"source": "linkedin.com", "count": 2, "percent": 100})
        self.assertEqual(len(stats["days"]), 14)
        self.assertEqual((stats["days"][0]["count"], stats["days"][0]["percent"]), (2, 100))
        self.assertEqual(stats["days"][3]["count"], 1)

    def test_summary_of_nothing(self):
        stats = visits.summary(self.now)
        self.assertEqual((stats["average"], stats["sources"]), ("0s", []))

    def test_times_read_as_minutes_and_hours(self):
        self.assertEqual([visits.duration(s) for s in (5, 65, 3725)], ["5s", "1m 05s", "1h 02m"])

    def test_admin_page_needs_a_login_and_shows_the_numbers(self):
        url = "/admin/chat/visit/"
        self.assertEqual(self.client.get(url).status_code, 302)
        self.add(1, seconds=65, source="linkedin.com")
        self.client.force_login(User.objects.create_superuser("boss"))
        response = self.client.get(url)
        self.assertContains(response, "Visits per day")
        self.assertContains(response, "linkedin.com")
        self.assertContains(response, "1m 05s")
        self.assertEqual(self.client.get("/admin/chat/visit/add/").status_code, 403)
