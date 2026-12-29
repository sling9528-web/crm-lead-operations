"""Process CRM lead data, manage contact identities, and validate CSV exports."""

import csv
from pathlib import Path
from normalise_email import normalise_email

CONTACT_FIELDS = [
    "contact_id",
    "full_name",
    "company",
    "email",
    "submission_count",
    "contact_permission",
    "eligible_for_followup",
]

PROCESSED_FIELDS = [
    "submission_id",
    "full_name",
    "company",
    "email",
    "source",
    "submitted_at",
    "consent_to_contact",
    "cleaned_email",
    "email_status",
    "contact_permission",
]

SUBMISSION_FIELDS = PROCESSED_FIELDS + ["contact_id", "link_status"]

CONTACT_ID_FIELDS = ["email", "contact_id"]


def load_leads(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        rows = list(reader)
    return rows


def write_csv(path, rows, fieldnames):
    """Write a list of dictionaries to a CSV file using the specified field names."""
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def get_email_status(cleaned_email):
    """Classify an email as missing, needs_review, or present."""
    if cleaned_email == "":
        return "missing"
    elif cleaned_email.count("@") != 1:
        return "needs_review"

    local_part, domain = cleaned_email.split("@")

    if local_part == "" or domain == "":
        return "needs_review"

    if " " in cleaned_email:
        return "needs_review"

    if "." not in domain:
        return "needs_review"

    return "present"


def get_latest_permissions(candidate_rows):
    """Retrieve the latest contact permission for each email."""
    sorted_candidates = sorted(candidate_rows, key=lambda row: row["submitted_at"])

    permission_by_email = {}

    for row in sorted_candidates:
        email = row["cleaned_email"]
        permission = row["contact_permission"]

        permission_by_email[email] = permission

    return permission_by_email


def get_latest_profiles(candidate_rows):
    """Retrieve the latest non-empty full name and company for each email."""
    sorted_candidates = sorted(candidate_rows, key=lambda row: row["submitted_at"])

    profile_by_email = {}

    for row in sorted_candidates:
        email = row["cleaned_email"]

        if email not in profile_by_email:
            profile_by_email[email] = {"full_name": "", "company": ""}

        full_name = row["full_name"].strip()
        company = row["company"].strip()

        if full_name != "":
            profile_by_email[email]["full_name"] = full_name

        if company != "":
            profile_by_email[email]["company"] = company

    return profile_by_email


def run_crm(csv_path):
    """Process raw lead data, export CRM records to CSV files, and validate the results."""
    rows = load_leads(csv_path)

    mapping_path = csv_path.with_name("contact_id_mapping.csv")

    contact_id_by_email = {}

    if mapping_path.exists():
        mapping_rows = load_leads(mapping_path)

        for row in mapping_rows:
            email = row["email"]
            contact_id = row["contact_id"]

            contact_id_by_email[email] = contact_id

    print("Existing contact IDs:", len(contact_id_by_email))

    existing_numbers = []

    for contact_id in contact_id_by_email.values():
        number = int(contact_id[1:])
        existing_numbers.append(number)

    next_id = max(existing_numbers, default=0) + 1

    print(f"Loaded {len(rows)} records")
    # print("First record:", rows[0])
    # print(repr(rows[0]["email"]))

    processed_rows = []
    for row in rows:
        raw_email = row["email"]

        cleaned_email = normalise_email(raw_email)
        email_status = get_email_status(cleaned_email)

        consent = row["consent_to_contact"].strip().lower()
        if consent == "true":
            contact_permission = "allowed"
        else:
            contact_permission = "not_allowed"

        processed_row = row.copy()
        processed_row["cleaned_email"] = cleaned_email
        processed_row["email_status"] = email_status
        processed_row["contact_permission"] = contact_permission

        processed_rows.append(processed_row)

        # print(row["submission_id"], repr(raw_email), repr(cleaned_email), email_status, contact_permission)

    print("Processed records:", len(processed_rows))
    # print(processed_rows[0])

    output_path = csv_path.with_name("leads_processed.csv")
    write_csv(output_path, processed_rows, PROCESSED_FIELDS)

    print("Saved to:", output_path)

    candidate_rows = []

    for row in processed_rows:
        if row["email_status"] == "present":
            candidate_rows.append(row)

    print("Candidate records:", len(candidate_rows))

    submission_by_email = {}

    for row in candidate_rows:
        email = row["cleaned_email"]
        submission_id = row["submission_id"]

        if email not in submission_by_email:
            submission_by_email[email] = []

        submission_by_email[email].append(submission_id)

    print("Email groups:", len(submission_by_email))
    # print(submission_by_email)

    unique_emails = list(submission_by_email.keys())
    print("Unique emails:", len(unique_emails))

    profile_by_email = get_latest_profiles(candidate_rows)
    # print(profile_by_email)

    contacts = []

    for email in unique_emails:
        if email not in contact_id_by_email:
            contact_id_by_email[email] = f"C{next_id:03d}"
            next_id += 1

        contact_id = contact_id_by_email[email]
        submission_count = len(submission_by_email[email])

        contact = {
            "contact_id": contact_id,
            "full_name": profile_by_email[email]["full_name"],
            "company": profile_by_email[email]["company"],
            "email": email,
            "submission_count": submission_count,
        }

        contacts.append(contact)
        # print(contact_id,email,submission_count)

    print("Total contacts:", len(contacts))
    # print("First contact:", contacts[0])
    mapping_rows = []

    for email, contact_id in contact_id_by_email.items():
        mapping_row = {"email": email, "contact_id": contact_id}

        mapping_rows.append(mapping_row)
    # print(contact_id_by_email)

    write_csv(mapping_path, mapping_rows, CONTACT_ID_FIELDS)

    print("Contact ID mapping saved to:", mapping_path)

    linked_rows = []

    for row in processed_rows:
        email = row["cleaned_email"]
        contact_id = contact_id_by_email.get(email, "")

        if contact_id != "":
            link_status = "linked"
        else:
            link_status = "unlinked"

        linked_row = row.copy()
        linked_row["contact_id"] = contact_id
        linked_row["link_status"] = link_status
        linked_rows.append(linked_row)

        # print(row["submission_id"],repr(contact_id),link_status)

    print("Total submission:", len(linked_rows))
    # print("First submission:", linked_rows[0])

    permission_by_email = get_latest_permissions(candidate_rows)

    # print(permission_by_email)

    for contact in contacts:
        email = contact["email"]

        contact["contact_permission"] = permission_by_email[email]

        if contact["contact_permission"] == "allowed":
            contact["eligible_for_followup"] = True
        else:
            contact["eligible_for_followup"] = False

        # print(contact)

    eligible_contacts = []

    for contact in contacts:
        if contact["eligible_for_followup"] == True:
            eligible_contacts.append(contact)

    print("Eligible contacts:", len(eligible_contacts))

    contacts_path = csv_path.with_name("contacts.csv")
    write_csv(contacts_path, contacts, CONTACT_FIELDS)

    print("Contacts saved to:", contacts_path)

    submissions_path = csv_path.with_name("submissions.csv")
    write_csv(submissions_path, linked_rows, SUBMISSION_FIELDS)

    print("submissions saved to:", submissions_path)

    eligible_contacts_path = csv_path.with_name("eligible_contacts.csv")

    write_csv(eligible_contacts_path, eligible_contacts, CONTACT_FIELDS)

    print("Eligible contacts saved to:", eligible_contacts_path)

    assert len(processed_rows) == len(rows), "Processing count mismatch"
    assert len(contacts) == len(unique_emails), "Contact count mismatch"
    assert len(eligible_contacts) <= len(contacts), "Eligible count error"
    assert len(rows) == len(linked_rows), "Submission count mismatch"

    for contact in eligible_contacts:
        assert contact["contact_permission"] == "allowed", "Permission error"
        assert contact["eligible_for_followup"] == True, "Eligibility error"

    print("All data quality checks passed!")

    exported_contacts = load_leads(contacts_path)
    exported_submissions = load_leads(submissions_path)
    exported_eligible_contacts = load_leads(eligible_contacts_path)

    print("Exported contacts:", len(exported_contacts))
    print("Exported submissions:", len(exported_submissions))
    print("Exported eligible contacts:", len(exported_eligible_contacts))

    assert len(exported_contacts) == len(contacts), "Contact export mismatch"
    assert len(exported_submissions) == len(linked_rows), "Submission export mismatch"
    assert len(exported_eligible_contacts) == len(
        eligible_contacts
    ), "Eligible export mismatch"

    print("All export checks passed!")

    # print(repr(contacts[0]["eligible_for_followup"]))
    # print(repr(exported_contacts[0]["eligible_for_followup"]))

    for contact in exported_eligible_contacts:
        assert contact["contact_permission"] == "allowed", "Permission error"
        assert contact["eligible_for_followup"] == "True", "Eligibility error"

    print("All eligibility checks passed")


if __name__ == "__main__":
    csv_path = Path(__file__).resolve().parent / "raw_leads.csv"
    run_crm(csv_path)
