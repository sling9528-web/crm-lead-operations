"""Test CRM data processing, contact management, and CSV exports."""

import tempfile
import csv
from pathlib import Path
from read_leads import run_crm, write_csv, load_leads
from normalise_email import normalise_email
from read_leads import (
    CONTACT_FIELDS,
    CONTACT_ID_FIELDS,
    PROCESSED_FIELDS,
    SUBMISSION_FIELDS,
    get_email_status,
    get_latest_permissions,
    get_latest_profiles,
    load_leads,
    run_crm,
    write_csv,
)


def get_csv_headers(path):
    """Return the column names of a CSV file."""
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return reader.fieldnames


def create_candidate_rows():
    """Create sample lead records for testing contact permission changes."""
    return [
        {
            "cleaned_email": "alex@example.invalid",
            "submitted_at": "2026-11-01T09:00:00Z",
            "contact_permission": "allowed",
        },
        {
            "cleaned_email": "alex@example.invalid",
            "submitted_at": "2026-11-05T09:00:00Z",
            "contact_permission": "not_allowed",
        },
    ]


def test_normalise_email():
    """Verify that email addresses are trimmed and converted to lowercase."""
    assert normalise_email(" ALEX@example.invalid ") == "alex@example.invalid"
    assert normalise_email("") == ""
    assert normalise_email("   ") == ""

    assert normalise_email("Alex.Chen@Example.COM") == "alex.chen@example.com"
    assert normalise_email("sam@example.com ") == "sam@example.com"
    assert normalise_email("alex chen@example.com") == "alex chen@example.com"

    print("Email normalisation tests passed!")


def test_email_status():
    """Verify that email addresses are correctly classified as missing, needs_review, or present."""
    assert get_email_status("") == "missing"
    assert get_email_status("alex.example.com") == "needs_review"
    assert get_email_status("alex@example.com") == "present"

    assert get_email_status("@example.com") == "needs_review"
    assert get_email_status("alex@") == "needs_review"
    assert get_email_status("@") == "needs_review"
    assert get_email_status("alex chen@example.com") == "needs_review"
    assert get_email_status("alex@example") == "needs_review"
    assert get_email_status("alex@@example.com") == "needs_review"

    print("Email status tests passed!")


def test_permission_withdrawal():
    """Verify that contact permission is set to not_allowed after consent is withdrawn."""
    candidate_rows = create_candidate_rows()

    result = get_latest_permissions(candidate_rows)

    assert result["alex@example.invalid"] == "not_allowed", "Withdrawal test failed"

    print("Permission withdrawal test passed!")


def test_permission_regranted():
    """Verify that contact permission is set to allowed after consent is granted again."""
    candidate_rows = create_candidate_rows()

    candidate_rows.append(
        {
            "cleaned_email": "alex@example.invalid",
            "submitted_at": "2026-11-08T09:00:00Z",
            "contact_permission": "allowed",
        }
    )

    result = get_latest_permissions(candidate_rows)

    assert result["alex@example.invalid"] == "allowed", "Regranted test failed"

    print("Permission granted test passed!")


def test_permission_out_of_order():
    """Verify that the latest contact permission is retrieved even when records are out of order."""
    candidate_rows = create_candidate_rows()

    candidate_rows.reverse()

    result = get_latest_permissions(candidate_rows)

    assert result["alex@example.invalid"] == "not_allowed", "Order test failed"

    print("Permission order test passed!")


def test_latest_profiles():
    """Verify that the latest non-empty full name and company are retained independently."""
    candidate_rows = [
        {
            "cleaned_email": "sam@example.invalid",
            "submitted_at": "2026-11-08T09:00:00Z",
            "full_name": "Samuel Li",
            "company": "",
        },
        {
            "cleaned_email": "sam@example.invalid",
            "submitted_at": "2026-11-01T09:00:00Z",
            "full_name": "Sam Li",
            "company": "Company A",
        },
        {
            "cleaned_email": "sam@example.invalid",
            "submitted_at": "2026-11-05T09:00:00Z",
            "full_name": "",
            "company": "Company B",
        },
    ]

    result = get_latest_profiles(candidate_rows)

    assert (
        result["sam@example.invalid"]["full_name"] == "Samuel Li"
    ), "Latest profile test failed"
    assert (
        result["sam@example.invalid"]["company"] == "Company B"
    ), "Latest profile test failed"

    print("Latest profile test passed!")


def test_empty_input():
    """Verify that both functions return empty dictionaries when given an empty list."""
    assert get_latest_permissions([]) == {}
    assert get_latest_profiles([]) == {}

    print("Empty input tests passed!")


def test_empty_crm():
    """Verify that the CRM generates empty CSV files with correct headers when no records are provided."""
    with tempfile.TemporaryDirectory() as temp_dir:
        test_path = Path(temp_dir) / "raw_leads.csv"

        print("Temporary directory:", temp_dir)
        print("Test file path:", test_path)

        raw_fields = [
            "submission_id",
            "full_name",
            "company",
            "email",
            "source",
            "submitted_at",
            "consent_to_contact",
        ]

        write_csv(test_path, [], raw_fields)

        run_crm(test_path)

        contacts_path = test_path.with_name("contacts.csv")
        submissions_path = test_path.with_name("submissions.csv")
        eligible_path = test_path.with_name("eligible_contacts.csv")
        processed_path = test_path.with_name("leads_processed.csv")
        mapping_path = test_path.with_name("contact_id_mapping.csv")

        assert contacts_path.exists(), "Contacts file missing"
        assert submissions_path.exists(), "Submissions file missing"
        assert eligible_path.exists(), "Eligible file missing"

        assert len(load_leads(contacts_path)) == 0
        assert len(load_leads(submissions_path)) == 0
        assert len(load_leads(eligible_path)) == 0

        assert get_csv_headers(contacts_path) == CONTACT_FIELDS
        assert get_csv_headers(submissions_path) == SUBMISSION_FIELDS
        assert get_csv_headers(eligible_path) == CONTACT_FIELDS
        assert get_csv_headers(processed_path) == PROCESSED_FIELDS
        assert get_csv_headers(mapping_path) == CONTACT_ID_FIELDS

        print("CSV header tests passed!")

        print("Empty CRM test passed!")


def test_all_not_allowed():
    """Verify that no contacts are eligible for follow-up when all contacts decline consent."""
    with tempfile.TemporaryDirectory() as temp_dir:
        test_path = Path(temp_dir) / "raw_leads.csv"

        raw_fields = [
            "submission_id",
            "full_name",
            "company",
            "email",
            "source",
            "submitted_at",
            "consent_to_contact",
        ]

        test_rows = [
            {
                "submission_id": "R001",
                "full_name": "Alex Chen",
                "company": "Company A",
                "email": "alex@example.invalid",
                "source": "Google Ads",
                "submitted_at": "2026-11-01T09:00:00Z",
                "consent_to_contact": "false",
            },
            {
                "submission_id": "R002",
                "full_name": "Taylor Wu",
                "company": "Company B",
                "email": "taylor@example.invalid",
                "source": "Meta",
                "submitted_at": "2026-11-02T09:00:00Z",
                "consent_to_contact": "false",
            },
        ]

        write_csv(test_path, test_rows, raw_fields)
        run_crm(test_path)

        contacts_path = test_path.with_name("contacts.csv")
        submissions_path = test_path.with_name("submissions.csv")
        eligible_path = test_path.with_name("eligible_contacts.csv")

        assert len(load_leads(contacts_path)) == 2
        assert len(load_leads(submissions_path)) == 2
        assert len(load_leads(eligible_path)) == 0

        print("All not allowed test passed!")


def test_contact_id_stability():

    with tempfile.TemporaryDirectory() as temp_dir:
        test_path = Path(temp_dir) / "raw_leads.csv"

        original_path = Path(__file__).resolve().parent / "raw_leads.csv"

        test_rows = load_leads(original_path)
        raw_fields = list(test_rows[0].keys())

        write_csv(test_path, test_rows, raw_fields)
        run_crm(test_path)

        mapping_path = test_path.with_name("contact_id_mapping.csv")
        first_mapping = load_leads(mapping_path)

        print("First mapping:", first_mapping)

        test_rows.reverse()

        write_csv(test_path, test_rows, raw_fields)
        run_crm(test_path)

        second_mapping = load_leads(mapping_path)

        print("Second mapping:", second_mapping)

        assert first_mapping == second_mapping, "Contact IDs changed!"

        print("Contact ID stability test passed!")

        new_rows = [
            {
                "submission_id": "R013",
                "full_name": "Aaron Smith",
                "company": "Demo Technology",
                "email": "aaron@example.invalid",
                "source": "Google Ads",
                "submitted_at": "2026-11-15T09:00:00Z",
                "consent_to_contact": "true",
            }
        ]

        write_csv(test_path, new_rows, raw_fields)
        run_crm(test_path)

        third_mapping = load_leads(mapping_path)

        new_contacts = load_leads(test_path.with_name("contacts.csv"))

        assert len(third_mapping) == 8
        assert len(new_contacts) == 1
        assert new_contacts[0]["contact_id"] == "C008"

        print("New contact ID test passed!")

        returning_rows = [
            {
                "submission_id": "R014",
                "full_name": "Alex Chen",
                "company": "North Demo",
                "email": "alex.chen@example.invalid",
                "source": "LinkedIn",
                "submitted_at": "2026-11-16T09:00:00Z",
                "consent_to_contact": "true",
            }
        ]

        write_csv(test_path, returning_rows, raw_fields)
        run_crm(test_path)

        fourth_mapping = load_leads(mapping_path)
        returning_contacts = load_leads(test_path.with_name("contacts.csv"))

        assert len(fourth_mapping) == 8
        assert len(returning_contacts) == 1
        assert returning_contacts[0]["contact_id"] == "C001"

        print("Returning contact test passed!")


if __name__ == "__main__":
    test_normalise_email()
    test_email_status()
    test_permission_withdrawal()
    test_permission_regranted()
    test_permission_out_of_order()
    test_latest_profiles()
    test_empty_input()
    test_empty_crm()
    test_all_not_allowed()
    test_contact_id_stability()
