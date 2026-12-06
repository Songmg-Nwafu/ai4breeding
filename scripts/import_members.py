
#!/usr/bin/env python3

import argparse
import csv
import re
import uuid
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]

MEMBER_DIR = ROOT / "content" / "members"
IMAGE_DIR = ROOT / "assets" / "uploads"

ROLES = {
    "pi": "Principal Investigator",
    "faculty": "Faculty",
    "postdoc": "Postdoctoral Researcher",
    "phd": "Ph.D. Student",
    "master": "Master's Student",
}

STATUSES = {"active", "graduated", "departed"}


def parse_int(value, default=None):
    value = str(value or "").strip()
    return int(value) if value else default


def get(row, key, default=""):
    return str(row.get(key) or "").strip() or default


def normalize_name(value):
    return " ".join(str(value or "").split()).casefold()


def load_existing_members():
    existing = []

    for path in MEMBER_DIR.glob("*.yml"):
        with path.open(encoding="utf-8") as f:
            record = yaml.safe_load(f)

        if isinstance(record, dict):
            existing.append(record)

    return existing


def main():
    parser = argparse.ArgumentParser(
        description="Batch import MaLab members"
    )

    parser.add_argument(
        "--csv",
        required=True,
        help="Member metadata CSV file"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate records without writing files"
    )

    args = parser.parse_args()

    MEMBER_DIR.mkdir(parents=True, exist_ok=True)

    existing = load_existing_members()

    existing_names = {
        normalize_name(m.get("name"))
        for m in existing
        if m.get("name")
    }

    existing_emails = {
        str(m["email"]).strip().lower()
        for m in existing
        if m.get("email")
    }

    existing_ids = {
        str(m["id"]).lower()
        for m in existing
        if m.get("id")
    }

    errors = []
    records = []

    with open(args.csv, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)

        for line_no, row in enumerate(reader, start=2):

            try:
                name = get(row, "name")
                name_zh = get(row, "name_zh")

                role = get(row, "role").lower()
                status = get(row, "status", "active").lower()

                email = get(row, "email").lower()

                if not name:
                    raise ValueError("Missing English name")

                if role not in ROLES:
                    raise ValueError(f"Invalid role: {role}")

                if status not in STATUSES:
                    raise ValueError(f"Invalid status: {status}")

                if normalize_name(name) in existing_names:
                    raise ValueError(
                        f"Possible duplicate member: {name}"
                    )

                if email and email in existing_emails:
                    raise ValueError(
                        f"Duplicate email: {email}"
                    )

                if email and not re.fullmatch(
                    r"[^\s<>@]+@[^\s<>@]+\.[^\s<>@]+",
                    email
                ):
                    raise ValueError("Invalid email")

                join_year = parse_int(row.get("join_year"))

                graduation_year = parse_int(
                    row.get("graduation_year")
                )

                expected_year = parse_int(
                    row.get("expected_graduation_year")
                )

                degree = get(row, "degree")

                is_student = role in {"phd", "master"}

                if is_student and not join_year:
                    raise ValueError(
                        "Students require join_year"
                    )

                if status == "active" and graduation_year:
                    raise ValueError(
                        "Active members cannot have graduation_year"
                    )

                if status == "graduated":
                    if not is_student or not graduation_year or not degree:
                        raise ValueError(
                            "Graduated students require role, "
                            "graduation_year and degree"
                        )

                if expected_year and (
                    status != "active" or not is_student
                ):
                    raise ValueError(
                        "Expected graduation year is only "
                        "for active students"
                    )

                for year in (
                    join_year,
                    graduation_year,
                    expected_year
                ):
                    if year is not None and not 1900 <= year <= 2100:
                        raise ValueError(f"Invalid year: {year}")

                for year in (graduation_year, expected_year):
                    if join_year and year and year < join_year:
                        raise ValueError(
                            "Graduation year precedes joining"
                        )

                image_name = get(row, "image")

                if not image_name:
                    raise ValueError("Missing portrait")

                if Path(image_name).name != image_name:
                    raise ValueError(
                        "Image must be a filename, not a full path"
                    )

                image_path = IMAGE_DIR / image_name

                if not image_path.is_file():
                    raise ValueError(
                        f"Portrait not found: {image_path}"
                    )

                if image_path.suffix.lower() not in {
                    ".jpg", ".jpeg", ".png", ".webp"
                }:
                    raise ValueError("Unsupported image format")

                member_id = f"member-{uuid.uuid4()}"

                while member_id in existing_ids:
                    member_id = f"member-{uuid.uuid4()}"

                interests = re.split(
                    r"[,;，；]",
                    get(row, "research_interests")
                )

                interests = [
                    x.strip() for x in interests if x.strip()
                ]

                record = {
                    "id": member_id,
                    "name": name,
                    "name_zh": name_zh,
                    "role": role,
                    "title": get(row, "title", ROLES[role]),
                    "status": status,

                    "join_year": join_year,
                    "graduation_year": graduation_year,
                    "expected_graduation_year": expected_year,
                    "degree": degree,

                    "image": f"/assets/uploads/{image_name}",

                    "research_interests": interests,

                    "email": email,
                    "github_url": get(row, "github_url"),
                    "orcid_url": get(row, "orcid_url"),
                    "scholar_url": get(row, "scholar_url"),
                    "website_url": get(row, "website_url"),

                    "biography": get(row, "biography"),

                    "current_affiliation": get(
                        row, "current_affiliation"
                    ),
                    "current_position": get(
                        row, "current_position"
                    ),

                    "display_order": parse_int(
                        row.get("display_order"), 100
                    ),

                    "visible": True,
                }

                records.append(record)

                existing_names.add(normalize_name(name))
                existing_ids.add(member_id)

                if email:
                    existing_emails.add(email)

            except ValueError as exc:
                errors.append(
                    f"CSV line {line_no}: {exc}"
                )

    # Abort before writing if any records are invalid.
    if errors:
        print("\n".join(errors))
        raise SystemExit(
            f"\nImport aborted: {len(errors)} errors."
        )

    for record in records:

        output = MEMBER_DIR / f"{record['id']}.yml"

        if not args.dry_run:
            with output.open("x", encoding="utf-8") as f:
                yaml.safe_dump(
                    record,
                    f,
                    allow_unicode=True,
                    sort_keys=False,
                    default_flow_style=False,
                    width=100,
                )

        print(
            f"{'[DRY RUN]' if args.dry_run else '[CREATED]'} "
            f"{record['name']} -> {output.name}"
        )

    print(f"\nTotal new members: {len(records)}")


if __name__ == "__main__":
    main()

