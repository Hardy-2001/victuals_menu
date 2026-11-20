import sqlite3


def purge_belmedicare_cache():
    # Connect directly onto your single db file
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()

    print("⏳ Beginning database structural cache purge...")

    # Drop all tables built under this app to prevent "already exists" errors
    tables_to_drop = [
        'belmedicare_inpatientwardadmission',
        'belmedicare_pharmacydispensaryinventory',
        'belmedicare_patientbillinginvoice',
        'belmedicare_laboratoryradiologymanifest',
        'belmedicare_doctorconsultationsuite',
        'belmedicare_nursingstationintake',
        'belmedicare_doctorappointmentmanifest',
        'belmedicare_patientemrprofile',
        'belmedicare_clinicalstaffprofile',
        'belmedicare_belmedicarehospitalprofile',
        'belmedicare_belmedicarehospitaltenant'
    ]

    for table in tables_to_drop:
        cursor.execute(f"DROP TABLE IF EXISTS {table};")

    # Wipe out Django's internal migration history log row entries for this app
    cursor.execute("DELETE FROM django_migrations WHERE app='belmedicare';")

    conn.commit()
    conn.close()
    print("💥 SUCCESS: All corrupted cache records and old tables completely dropped from db.sqlite3!")


if __name__ == '__main__':
    purge_belmedicare_cache()
