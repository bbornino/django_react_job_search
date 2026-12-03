"""Create a "Demo" user with fake job search data for live demos.

Safety rules:
    - Only ever writes rows owned by the Demo user. Existing users' data is never
      read for modification, updated, or deleted.
    - Dropdown options are global in this app, so none are created; Demo uses the
      existing ones.
    - Dry run by default: everything runs inside a transaction that is rolled back.
      Pass --commit to save.
    - Refuses to run if a Demo user already exists, unless --reset is passed.
      --reset deletes only the Demo user (and its rows, via cascade).

Usage (from the backend directory, or inside the container at /app/backend):
    python seed_demo_user.py            # dry run, prints what it would create
    python seed_demo_user.py --commit   # actually create it
    python seed_demo_user.py --reset --commit   # wipe Demo and recreate
"""

import argparse
import os
import random
from datetime import date, datetime, timedelta

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "django_react_job_search.settings")
django.setup()

# pylint: disable=wrong-import-position
from django.db import transaction  # noqa: E402
from django.utils import timezone  # noqa: E402

from job_search.dashboard.dashboard_report import (  # noqa: E402
    DashboardReportSegment,
)
from job_search.email_opportunity.email_opportunity import (  # noqa: E402
    EmailOpportunity,
)
from job_search.job_posting.job_posting import JobPosting  # noqa: E402
from job_search.job_site.job_site import JobSite  # noqa: E402
from job_search.models import CustomUser  # noqa: E402

DEMO_USERNAME = "Demo"
DEMO_PASSWORD = "Demo"
RANDOM_SEED = 20261124
POSTING_COUNT = 240
OPPORTUNITY_COUNT = 90
DATA_START = date(2025, 1, 6)
WORKDAY_START_HOUR = 7
WORKDAY_END_HOUR = 18
LAST_WEEKDAY = 4  # Friday
FIRST_WEEKEND_DAY = 5  # Saturday


class DryRunRollback(Exception):
    """Raised to roll back the transaction on a dry run."""


JOB_SITES = [
    ("LinkedIn", "https://www.linkedin.com/", 1, "Main source of applications",
     "Search: full stack engineer, Remote\nFilter: Past Week, Mid-Senior\nPay: $140k+"),
    ("Indeed", "https://www.indeed.com/", 2, "Lots of volume, mixed quality",
     "Search: python django developer\nSort by date"),
    ("Dice", "https://www.dice.com/", 2, "Tech-only job board", "Good for contract roles"),
    ("Built In", "https://builtin.com/", 2, "Startups and tech companies", "Check SF and LA"),
    ("Wellfound", "https://wellfound.com/", 3, "Startup jobs (formerly AngelList)",
     "Profile updated with portfolio links"),
    ("Glassdoor", "https://www.glassdoor.com/Job/", 3, "Good for salary research", ""),
    ("Hacker News - Who's Hiring", "https://news.ycombinator.com/", 3,
     "Monthly hiring thread", "Check first weekday of each month"),
    ("Greenhouse Boolean Search", "site:boards.greenhouse.io full stack remote", 3,
     "Google boolean search for ATS boards", "Check daily"),
    ("Lever Boolean Search", "site:jobs.lever.co python remote", 3,
     "Google boolean search for ATS boards", "Check daily"),
    ("Robert Half", "https://www.roberthalf.com/us/en/jobs", 3, "Staffing agency", "Check weekly"),
    ("USA Jobs", "https://www.usajobs.gov/", 4, "Federal positions", "Long application process"),
    ("CA State Jobs", "https://calcareers.ca.gov/", 4, "State of California positions", ""),
    ("ZipRecruiter", "https://www.ziprecruiter.com/", 4, "Lots of reposts", ""),
    ("Company Careers Page", "", 2, "Applied directly on company site", ""),
    ("Referral", "", 1, "Applied through a referral", "Best response rate by far"),
]

# (site_name, weight) — how often each site is used for an application
SITE_WEIGHTS = {
    "LinkedIn": 40, "Indeed": 15, "Dice": 8, "Built In": 8, "Wellfound": 6,
    "Glassdoor": 3, "Hacker News - Who's Hiring": 3, "Greenhouse Boolean Search": 6,
    "Lever Boolean Search": 4, "Robert Half": 2, "USA Jobs": 1, "CA State Jobs": 1,
    "ZipRecruiter": 2, "Company Careers Page": 5, "Referral": 2,
}

COMPANIES = [
    "Acme Analytics", "Bluefin Labs", "Cobalt Health", "Driftwood Software", "Evergreen Fintech",
    "Fieldstone AI", "Granite Logistics", "Harbor Payments", "Ironleaf Systems", "Juniper Cloud",
    "Keystone Learning", "Lumen Robotics", "Maplewood Media", "Northstar Insurance",
    "Orchard Commerce", "Pinecrest Data", "Quarry Security", "Redwood Mobility", "Summit Ledger",
    "Tidewater Energy", "Upland Biotech", "Vantage Retail", "Willow Telehealth", "Xenon Devices",
    "Yellowtail Games", "Zephyr Travel", "Brightpath Education", "Canyon Freight",
    "Delta Grove Foods", "Emberly", "Foxglove Studios", "Gullwing Aerospace", "Hollow Pine",
    "Indigo Markets", "Jetstream Ops", "Kitebird", "Lanternfly", "Meridian Civic",
    "Nimbus Notes", "Oakline Realty", "Parcelwise", "Quillworks", "Ridgeback Auto",
    "Saltbox Labs", "Trailhead HR", "Uplift Wellness", "Vireo Climate", "Wavecrest Bank",
]

POSTING_TITLES = [
    "Senior Software Engineer", "Full Stack Software Engineer", "Senior Full Stack Engineer",
    "Software Engineer, Backend", "Senior Python Developer", "Django Developer",
    "Senior Backend Engineer (Python)", "Full Stack Engineer (React / Python)",
    "Software Engineer II", "Staff Software Engineer", "Senior PHP Developer",
    "Full Stack Developer (PHP / Laravel)", "Software Developer", "Senior Web Developer",
    "Platform Engineer", "Software Engineer, Product", "Senior React Engineer",
]

TECH_STACKS = [
    "Python, Django, React, PostgreSQL, AWS",
    "Python, FastAPI, React, TypeScript, Docker",
    "PHP, Laravel, Vue, MySQL",
    "React, TypeScript, Node.js, GraphQL",
    "Python, Flask, Kubernetes, GCP",
    "Django REST Framework, React, Redis, Celery",
    "Java, Spring Boot, React, AWS",
    "Python, Pandas, Airflow, Snowflake",
]

PAY_RANGES = [
    "$120,000 - $150,000", "$130,000 - $165,000", "$140,000 - $180,000",
    "$150,000 - $195,000", "$110,000 - $140,000", "Not listed", "$65 - $80 / hr",
]

CITIES = [
    "San Francisco, CA", "San Jose, CA", "Sunnyvale, CA", "Los Angeles, CA", "Sacramento, CA",
    "Seattle, WA", "Austin, TX", "Denver, CO", "New York, NY", "Boston, MA", "Remote",
]

LOCATION_TYPES = ["Remote", "Remote", "Remote", "Hybrid", "In Office"]
EMPLOYMENT_TYPES = ["Full-time", "Full-time", "Full-time", "Contract"]

# Posting statuses with weights. The dashboard counts a "response" as anything
# other than No Response / Rejected, so keep those rare (~3%).
POSTING_STATUS_WEIGHTS = [
    ("4 - No Response", 78),
    ("3 - Rejected", 19),
    ("2.4 - Post Interview Silence", 1),
    ("2.5 - Post Interview Declined", 1.5),
    ("2 - Awaiting Feedback", 0.5),
]
REJECTED_STAGES = ["Application Submission", "Phone Screen", "Technical Interview"]

OPPORTUNITY_STATUS_WEIGHTS = [
    ("6 - Opportunity Ignored", 62),
    ("4 - Recruiter Ignored Interest", 16),
    ("2.7 - Right to Represent Ignored", 7),
    ("2.5 - Interviewed then Ignored", 4),
    ("2.3 - Rejected", 4),
]

RECRUITER_FIRST = [
    "Alex", "Priya", "Jordan", "Sam", "Taylor", "Ravi", "Morgan", "Casey", "Nina", "Arjun",
    "Jamie", "Deepa", "Chris", "Leah", "Vikram", "Riley", "Anita", "Drew", "Kiran", "Maya",
]
RECRUITER_LAST = [
    "Patel", "Nguyen", "Garcia", "Kim", "Singh", "Lopez", "Chen", "Sharma", "Reyes", "Turner",
    "Kumar", "Brooks", "Iyer", "Foster", "Rao", "Ellis", "Mehta", "Hayes", "Das", "Coleman",
]
RECRUITER_COMPANIES = [
    "Bayline Staffing", "Clearpath Talent", "TechBridge Partners", "Summit IT Solutions",
    "Pacific Talent Group", "Brightway Consulting", "NovaHire", "Keystone Tech Staffing",
    "Apex Recruiting", "BlueRiver Systems",
]
OPPORTUNITY_TITLES = [
    "Full Stack Engineer", "Senior Python Developer", "React Developer", "Django Engineer",
    "Software Engineer (Contract)", "Backend Developer", "Senior Software Engineer",
    "Full Stack Developer (React/Node)", "Python Data Engineer", "Web Application Developer",
    "Embedded Software Engineer", "QA Automation Engineer", "DevOps Engineer",
]
JOB_DURATIONS = ["6 months", "12 months", "12+ months, possible extension", "Permanent", ""]

SEGMENTS = [
    ("All", date(2025, 1, 6), None),
    ("Spray and Pray", date(2025, 1, 6), date(2025, 4, 30)),
    ("Tailored Resumes", date(2025, 5, 1), date(2025, 9, 30)),
    ("2025 Full Year", date(2025, 1, 1), date(2025, 12, 31)),
    ("Referral Push", date(2025, 10, 1), date(2026, 3, 31)),
    ("2026 Full Year", date(2026, 1, 1), None),
    ("Portfolio Site Added", date(2026, 6, 1), None),
]

JOB_DESCRIPTION = (
    "<p>We're looking for an engineer to build and ship features across our web platform. "
    "You'll work with product and design to take ideas from concept to production.</p>"
    "<ul><li>5+ years building web applications</li>"
    "<li>Strong Python or PHP backend experience</li>"
    "<li>Comfortable with React and modern frontend tooling</li>"
    "<li>Experience with SQL databases and REST APIs</li></ul>"
)


def build_comment(comment_id: int, when: datetime, comment_type: str, content: str) -> dict:
    """Build a comment dict in the shape the Comments component expects.

    Args:
        comment_id: Position of the comment in the list.
        when: When the comment was made.
        comment_type: One of the comment types offered by the UI.
        content: HTML body of the comment.

    Returns:
        A comment dict for the `comments` JSON field.
    """
    return {
        "id": comment_id,
        "commented_at": when.isoformat(),
        "comment_type": comment_type,
        "comment_content": content,
    }


def random_workday_datetime(rng: random.Random, start: date, end: date) -> datetime:
    """Pick a random weekday date and working-hours time between two dates.

    Args:
        rng: Seeded random generator.
        start: Earliest date (inclusive).
        end: Latest date (inclusive).

    Returns:
        A timezone-aware datetime in the project's time zone.
    """
    span_days = (end - start).days
    day = start + timedelta(days=rng.randint(0, span_days))
    if day.weekday() >= FIRST_WEEKEND_DAY:
        day -= timedelta(days=day.weekday() - LAST_WEEKDAY)
    naive = datetime(
        day.year, day.month, day.day,
        rng.randint(WORKDAY_START_HOUR, WORKDAY_END_HOUR - 1), rng.randint(0, 59),
    )
    return timezone.make_aware(naive)


def pick_weighted(rng: random.Random, weighted: list[tuple[str, float]]) -> str:
    """Pick a value from (value, weight) pairs.

    Args:
        rng: Seeded random generator.
        weighted: Pairs of value and relative weight.

    Returns:
        The chosen value.
    """
    values = [value for value, _ in weighted]
    weights = [weight for _, weight in weighted]
    return rng.choices(values, weights=weights, k=1)[0]


def create_demo_user() -> CustomUser:
    """Create the Demo user.

    Returns:
        The new user. The password is set directly, which skips the strong
        password validators on purpose.
    """
    user = CustomUser(
        username=DEMO_USERNAME,
        first_name="Demo",
        last_name="User",
        email="demo@example.com",
        bio="Demo account with sample data.",
        user_greeting="Demo",
        color_mode="light",
    )
    user.set_password(DEMO_PASSWORD)
    user.save()
    return user


def create_job_sites(user: CustomUser, rng: random.Random) -> dict[str, JobSite]:
    """Create the Demo user's job sites.

    Args:
        user: The Demo user.
        rng: Seeded random generator.

    Returns:
        Job sites keyed by site name.
    """
    today = timezone.localdate()
    sites = {}
    for name, url, rating, headline, description in JOB_SITES:
        visited = random_workday_datetime(rng, today - timedelta(days=60), today)
        sites[name] = JobSite.objects.create(
            user=user,
            site_name=name,
            site_url=url,
            rating=rating,
            resume_format="PDF",
            github_field=rng.random() < 0.5,
            project_site_field=rng.random() < 0.3,
            last_visited_at=visited,
            resume_updated_at=visited - timedelta(days=rng.randint(0, 90)),
            headline=headline,
            description=description,
        )
    return sites


def build_posting(
    user: CustomUser, site: JobSite, rng: random.Random, applied_at: datetime, status: str
) -> JobPosting:
    """Build one unsaved job posting.

    Args:
        user: The Demo user.
        site: Job site the application went through.
        rng: Seeded random generator.
        applied_at: When the application was sent.
        status: Posting status string.

    Returns:
        An unsaved JobPosting.
    """
    company = rng.choice(COMPANIES)
    slug = company.lower().replace(" ", "")
    tech = rng.choice(TECH_STACKS)
    location_type = rng.choice(LOCATION_TYPES)
    interviewed_at = None
    rejected_at = None
    stage = "Application Submission"
    comments = []

    if status == "3 - Rejected":
        rejected_at = applied_at + timedelta(days=rng.randint(3, 30))
        stage = pick_weighted(rng, [(s, w) for s, w in zip(REJECTED_STAGES, [85, 10, 5])])
    elif status != "4 - No Response":
        interviewed_at = applied_at + timedelta(days=rng.randint(5, 14))
        stage = rng.choice(["Phone Screen", "Technical Interview"])
        comments = [
            build_comment(0, applied_at + timedelta(days=3), "Recruiter emailed Me",
                          f"<p>Recruiter from {company} reached out to schedule a call.</p>"),
            build_comment(1, interviewed_at, "Phone Call Notes",
                          "<p>30 minute screen. Asked about Django, React, and a recent "
                          "project. Next step is a technical round.</p>"),
        ]

    return JobPosting(
        user=user,
        job_site_id=site,
        company_name=company,
        posting_title=rng.choice(POSTING_TITLES),
        posting_status=status,
        posting_url_full=f"https://jobs.example.com/{slug}/{rng.randint(10000, 99999)}",
        posting_url_domain="jobs.example.com",
        pay_range=rng.choice(PAY_RANGES),
        location_type=location_type,
        location_city="Remote" if location_type == "Remote" else rng.choice(CITIES[:-1]),
        employment_type=rng.choice(EMPLOYMENT_TYPES),
        applied_at=applied_at,
        interviewed_at=interviewed_at,
        rejected_at=rejected_at,
        rejected_after_stage=stage,
        time_spent=rng.choice([10, 15, 20, 30, 45]),
        technology_string=tech,
        technology_stack=[],
        comments=comments,
        posting_application_questions=[],
        job_description=JOB_DESCRIPTION,
    )


def create_job_postings(
    user: CustomUser, sites: dict[str, JobSite], rng: random.Random
) -> int:
    """Create the Demo user's job postings, including a few active ones.

    Args:
        user: The Demo user.
        sites: Job sites keyed by name.
        rng: Seeded random generator.

    Returns:
        Number of postings created.
    """
    today = timezone.localdate()
    site_weights = list(SITE_WEIGHTS.items())
    postings = []
    for _ in range(POSTING_COUNT):
        site = sites[pick_weighted(rng, site_weights)]
        applied_at = random_workday_datetime(rng, DATA_START, today - timedelta(days=1))
        postings.append(
            build_posting(user, site, rng, applied_at, pick_weighted(rng, POSTING_STATUS_WEIGHTS))
        )

    # A few recent, active applications so the dashboard's Active list isn't empty.
    for status, days_ago, site_name in [
        ("1 - Actively Engaged", 9, "Referral"),
        ("2 - Awaiting Feedback", 16, "LinkedIn"),
        ("1 - Actively Engaged", 4, "Built In"),
    ]:
        applied_at = random_workday_datetime(
            rng, today - timedelta(days=days_ago), today - timedelta(days=days_ago)
        )
        postings.append(build_posting(user, sites[site_name], rng, applied_at, status))

    JobPosting.objects.bulk_create(postings)
    return len(postings)


def build_opportunity(
    user: CustomUser, rng: random.Random, received_at: datetime, status: str
) -> EmailOpportunity:
    """Build one unsaved recruiter email opportunity.

    Args:
        user: The Demo user.
        rng: Seeded random generator.
        received_at: When the recruiter's email arrived.
        status: Opportunity status string.

    Returns:
        An unsaved EmailOpportunity.
    """
    recruiter = f"{rng.choice(RECRUITER_FIRST)} {rng.choice(RECRUITER_LAST)}"
    location_type = rng.choice(LOCATION_TYPES)
    comments = [
        build_comment(0, received_at, "Recruiter emailed Me",
                      f"<p>{recruiter} sent a role that looks like a decent match.</p>"),
    ]
    if status != "6 - Opportunity Ignored":
        comments.append(
            build_comment(1, received_at + timedelta(hours=5), "I e-mailed recruiter",
                          "<p>Replied with interest and my updated resume.</p>")
        )
    return EmailOpportunity(
        user=user,
        job_title=rng.choice(OPPORTUNITY_TITLES),
        opportunity_status=status,
        recruiter_name=recruiter,
        recruiter_company=rng.choice(RECRUITER_COMPANIES),
        email_received_at=received_at,
        employment_type=rng.choice(["Contract", "Contract", "Full-time"]),
        job_duration=rng.choice(JOB_DURATIONS),
        location_type=location_type,
        location_city="Remote" if location_type == "Remote" else rng.choice(CITIES[:-1]),
        comments=comments,
        job_description=JOB_DESCRIPTION,
    )


def create_opportunities(user: CustomUser, rng: random.Random) -> int:
    """Create the Demo user's recruiter opportunities, including a few active ones.

    Args:
        user: The Demo user.
        rng: Seeded random generator.

    Returns:
        Number of opportunities created.
    """
    today = timezone.localdate()
    opportunities = [
        build_opportunity(
            user, rng,
            random_workday_datetime(rng, DATA_START, today - timedelta(days=1)),
            pick_weighted(rng, OPPORTUNITY_STATUS_WEIGHTS),
        )
        for _ in range(OPPORTUNITY_COUNT)
    ]
    for status, days_ago in [
        ("1 - Actively Engaged", 3),
        ("1 - Actively Engaged", 11),
        ("2 - Awaiting Feedback", 6),
        ("3 - Right to Represent Signed", 5),
        ("5 - Showed Opportunity Interest", 2),
        ("5 - Showed Opportunity Interest", 1),
    ]:
        day = today - timedelta(days=days_ago)
        opportunities.append(
            build_opportunity(user, rng, random_workday_datetime(rng, day, day), status)
        )
    EmailOpportunity.objects.bulk_create(opportunities)
    return len(opportunities)


def create_segments(user: CustomUser) -> int:
    """Create the Demo user's dashboard report segments.

    Args:
        user: The Demo user.

    Returns:
        Number of segments created.
    """
    DashboardReportSegment.objects.bulk_create(
        DashboardReportSegment(user=user, name=name, start_date=start, end_date=end)
        for name, start, end in SEGMENTS
    )
    return len(SEGMENTS)


def seed(is_reset: bool) -> None:
    """Create the Demo user and all of its data.

    Args:
        is_reset: Delete an existing Demo user (and only its data) first.

    Raises:
        SystemExit: If a Demo user exists and is_reset is False.
    """
    existing = CustomUser.objects.filter(username__iexact=DEMO_USERNAME)
    if existing.exists():
        if not is_reset:
            raise SystemExit(
                f"User '{existing.first().username}' already exists. "
                "Use --reset to delete and recreate it."
            )
        for old_user in existing:
            print(f"Deleting existing user '{old_user.username}' (id={old_user.pk}) "
                  "and its data...")
            old_user.delete()

    rng = random.Random(RANDOM_SEED)
    user = create_demo_user()
    print(f"Created user '{user.username}' (id={user.pk})")
    sites = create_job_sites(user, rng)
    print(f"  job sites:     {len(sites)}")
    print(f"  job postings:  {create_job_postings(user, sites, rng)}")
    print(f"  opportunities: {create_opportunities(user, rng)}")
    print(f"  segments:      {create_segments(user)}")


def main() -> None:
    """Parse arguments and run the seed inside a transaction."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--commit", action="store_true", help="Save changes (default: dry run)")
    parser.add_argument("--reset", action="store_true", help="Delete existing Demo user first")
    args = parser.parse_args()

    other_users_before = CustomUser.objects.exclude(username__iexact=DEMO_USERNAME).count()
    try:
        with transaction.atomic():
            seed(is_reset=args.reset)
            other_users_after = CustomUser.objects.exclude(
                username__iexact=DEMO_USERNAME
            ).count()
            if other_users_after != other_users_before:
                raise RuntimeError("Non-demo user count changed. Rolling back.")
            if not args.commit:
                raise DryRunRollback()
    except DryRunRollback:
        print("\nDRY RUN: rolled back, nothing saved. Re-run with --commit to save.")
        return
    print("\nCommitted. Log in as Demo / Demo.")


if __name__ == "__main__":
    main()
