# CRM Lead Operations & Data Quality Pipeline

## Project Overview

This project is a Python-based data processing pipeline for CRM lead management. It cleans raw lead data, identifies duplicate contacts, manages contact permissions, and generates a list of contacts eligible for automated follow-up.

The project aims to improve CRM data quality, reduce duplicate records and minimise the risk of contacting customers without consent.

## Business Problem

Businesses often collect lead data from multiple marketing channels, such as Google Ads, Meta and LinkedIn.

However, the same potential customer may submit multiple enquiries through different channels, resulting in duplicate contact records in the CRM system.

In addition, missing or incorrectly formatted email addresses and changes in contact permissions can create challenges for marketing automation.

Without effective data management, these issues can lead to inaccurate marketing reports, reduced operational efficiency and an increased risk of contacting customers without consent.

## Key Features

- **Data Cleaning and Standardisation:** Normalises email addresses by removing leading and trailing whitespace and converting them to lowercase.

- **Contact Deduplication:** Identifies duplicate contacts based on normalised email addresses while preserving all original enquiry records.

- **Persistent Contact IDs:** Assigns unique IDs to new contacts and ensures that existing contacts retain their IDs across multiple runs.

- **Consent Management:** Updates contact permissions based on the most recent enquiry for each contact.

- **Follow-up Eligibility:** Identifies contacts who pass email format checks and have given consent for automated follow-up.

- **Data Quality Validation:** Validates data integrity, contact ID consistency and the accuracy of exported files through automated tests.

## Tech Stack

- **Programming Language:** Python
- **Data Storage:** CSV
- **Standard Libraries:** csv, pathlib, tempfile
- **Testing:** Assertion-based unit and integration tests
- **Development Environment:** Visual Studio Code

## Data Processing Workflow

```mermaid
flowchart TD
    A[Raw Lead Data] --> B[Email Normalisation]
    B --> C{Passes Email Format Checks?}

    C -->|No| D[Mark as Unlinked]
    C -->|Yes| E[Contact Deduplication]

    E --> F[Contact Profile Creation]
    F --> G[Persistent Contact ID Assignment]
    G --> H[Consent Management]

    H --> I{Contact Permission Allowed?}
    I -->|Yes| J[Eligible for Follow-up]
    I -->|No| K[Exclude from Follow-up]

    D --> L[CSV Export]
    J --> L
    K --> L

    L --> M[Data Quality Validation]
```

## Project Structure

```text
01-crm-lead-operations/
├── README.md                # Project documentation
├── read_leads.py            # Main CRM data processing pipeline
├── normalise_email.py       # Email normalisation utility
├── test_crm.py              # Unit and integration tests
├── raw_leads.csv            # Synthetic input data
├── leads_processed.csv      # Cleaned and standardised lead records
├── contacts.csv             # Deduplicated contact profiles
├── submissions.csv          # Complete enquiry history
├── eligible_contacts.csv    # Contacts eligible for automated follow-up
└── contact_id_mapping.csv   # Persistent contact ID mappings
```

## How to Run

### Prerequisites

- Python 3.9 or later
- No third-party dependencies are required.

### Run the CRM Pipeline

Ensure that `raw_leads.csv` is located in the project directory.

Run the following command from the project directory:

```bash
python3 read_leads.py
```

> **Note:** After the first run, keep `contact_id_mapping.csv` to ensure that contact IDs remain stable across subsequent runs.

### Run Automated Tests

```bash
python3 test_crm.py
```

## Testing

The project includes unit and integration tests covering the following scenarios:

- Email normalisation and format validation
- Contact permission withdrawal and re-authorisation
- Out-of-order submission processing
- Contact profile updates using the latest non-empty values
- Empty input data handling
- Contact ID stability across multiple runs
- CSV header and data integrity validation
- Empty follow-up list when all contacts decline consent

## Sample Results

The following results were generated using a synthetic dataset of 12 lead submissions.

| Metric | Count |
|---|---:|
| Raw submissions | 12 |
| Processed submissions | 12 |
| Submissions passing email format checks | 10 |
| Unique contacts | 7 |
| Unlinked submissions | 2 |
| Contacts eligible for follow-up | 5 |

The system consolidated 10 submissions that passed email format checks into 7 unique contacts while preserving all 12 original submission records.

## Limitations and Future Improvements

### Identity Resolution

The current system relies on normalised email addresses to identify contacts.
If a user changes their email address, the system may treat them as a new contact.

Future improvements could include verified user accounts or additional identifiers to improve contact matching accuracy.

### Data Storage and Scalability

The current system uses CSV files for data storage, which may limit its ability to handle large datasets and concurrent operations.

The system could be migrated to PostgreSQL to improve scalability, data integrity and concurrency support.

### CRM Integration

The system could integrate with CRM platforms such as HubSpot through APIs to synchronise contact data and automate marketing workflows.
