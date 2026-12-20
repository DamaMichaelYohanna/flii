from django.db import migrations


OPPORTUNITY_SUBCATEGORIES = [
    {
        "slug": "fellowships",
        "name": "Fellowships",
        "section": "opportunities",
        "description": "Leadership, policy, research, and professional fellowship programmes worldwide.",
        "badge_color": "bg-emerald-50 text-emerald-700 border-emerald-200",
        "icon": "award",
    },
    {
        "slug": "training-bootcamps",
        "name": "Training & Bootcamps",
        "section": "opportunities",
        "description": "Funded workshops, technical bootcamps, summer schools, and capacity-building cohorts.",
        "badge_color": "bg-sky-50 text-sky-700 border-sky-200",
        "icon": "laptop",
    },
    {
        "slug": "internships-jobs",
        "name": "Internships & Jobs",
        "section": "opportunities",
        "description": "International internships, graduate schemes, and early-career roles.",
        "badge_color": "bg-blue-50 text-blue-700 border-blue-200",
        "icon": "briefcase",
    },
    {
        "slug": "conferences-events",
        "name": "Conferences & Events",
        "section": "opportunities",
        "description": "Funded summits, youth forums, academic conferences, and travel grants.",
        "badge_color": "bg-purple-50 text-purple-700 border-purple-200",
        "icon": "mic",
    },
    {
        "slug": "competitions-challenges",
        "name": "Competitions & Challenges",
        "section": "opportunities",
        "description": "Global hackathons, essay contests, case challenges, and prize competitions.",
        "badge_color": "bg-amber-50 text-amber-700 border-amber-200",
        "icon": "trophy",
    },
    {
        "slug": "grants-funding",
        "name": "Grants & Funding",
        "section": "opportunities",
        "description": "Project grants, innovation funds, seed microgrants, and research funding.",
        "badge_color": "bg-emerald-50 text-emerald-700 border-emerald-200",
        "icon": "coins",
    },
    {
        "slug": "exchange-volunteer",
        "name": "Exchange & Volunteer Programmes",
        "section": "opportunities",
        "description": "Cultural exchanges, mobility programmes, and funded international volunteering.",
        "badge_color": "bg-rose-50 text-rose-700 border-rose-200",
        "icon": "globe",
    },
]

GUIDE_SUBCATEGORIES = [
    {
        "slug": "scholarship-tips",
        "name": "Scholarship Application Tips",
        "section": "guides",
        "description": "Winning strategies, interview prep, and reviewer insights for scholarship applicants.",
        "badge_color": "bg-emerald-50 text-emerald-700 border-emerald-200",
        "icon": "lightbulb",
    },
    {
        "slug": "sop-essays",
        "name": "SOP & Essay Guides",
        "section": "guides",
        "description": "Step-by-step advice for writing Statements of Purpose, motivation letters, and CVs.",
        "badge_color": "bg-blue-50 text-blue-700 border-blue-200",
        "icon": "pen-tool",
    },
    {
        "slug": "document-verification",
        "name": "Document Verification & Recognition",
        "section": "guides",
        "description": "Transcript authentication, degree evaluation, apostille, and attestation walkthroughs.",
        "badge_color": "bg-purple-50 text-purple-700 border-purple-200",
        "icon": "file-check-2",
    },
    {
        "slug": "country-study-guides",
        "name": "Country Study Guides",
        "section": "guides",
        "description": "Country-specific admissions, living costs, blocked accounts, and study pathways.",
        "badge_color": "bg-sky-50 text-sky-700 border-sky-200",
        "icon": "map",
    },
]


def seed_sections_and_subcategories(apps, schema_editor):
    PostCategory = apps.get_model("blog", "PostCategory")
    Post = apps.get_model("blog", "Post")

    # Ensure existing posts mirror their category's section
    for post in Post.objects.select_related("category").all():
        if post.category_id and post.section != post.category.section:
            post.section = post.category.section
            post.save(update_fields=["section"])

    for item in OPPORTUNITY_SUBCATEGORIES + GUIDE_SUBCATEGORIES:
        PostCategory.objects.get_or_create(
            slug=item["slug"],
            defaults={
                "name": item["name"],
                "section": item["section"],
                "description": item["description"],
                "badge_color": item["badge_color"],
                "icon": item["icon"],
            },
        )


def unseed_sections_and_subcategories(apps, schema_editor):
    PostCategory = apps.get_model("blog", "PostCategory")
    slugs = [item["slug"] for item in OPPORTUNITY_SUBCATEGORIES + GUIDE_SUBCATEGORIES]
    PostCategory.objects.filter(slug__in=slugs).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("blog", "0004_post_opportunity_apply_url_post_opportunity_deadline_and_more"),
    ]

    operations = [
        migrations.RunPython(
            seed_sections_and_subcategories,
            reverse_code=unseed_sections_and_subcategories,
        ),
    ]
