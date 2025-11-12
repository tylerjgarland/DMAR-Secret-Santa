import pandas as pd
import numpy as np
import random
import string
from datetime import datetime, timedelta

# --- Configuration ---
NUM_ROWS = 200
START_DATE = datetime(2025, 1, 1) # Starting date for timestamps
END_DATE = datetime(2025, 12, 31) # Ending date for timestamps
COUNTRY_CHOICES = ['USA', 'United States', 'Australia', 'Canada', 'United Kingdom', 'Germany', 'France', 'Japan']
YES_NO_CHOICES = ['Yes', 'No']

# --- Helper Functions for Data Generation ---

def generate_timestamp(start_date, end_date):
    """Generates a random timestamp string in 'MM/DD/YYYY HH:MM:SS' format."""
    time_diff = end_date - start_date
    random_seconds = random.randint(0, int(time_diff.total_seconds()))
    random_datetime = start_date + timedelta(seconds=random_seconds)
    return random_datetime.strftime("%m/%d/%Y %H:%M:%S")

def generate_name():
    """Generates a random full name."""
    first_names = ["Alex", "Ben", "Chris", "Dana", "Eli", "Fiona", "Gary", "Holly", "Ian", "Jenna", "Kyle", "Lily", "Mark", "Nora", "Owen", "Paige", "Quinn", "Ryan", "Sara", "Tom", "Uma", "Victor", "Willow", "Xavier", "Yara", "Zane"]
    last_names = ["Smith", "Jones", "Williams", "Brown", "Davis", "Miller", "Wilson", "Moore", "Taylor", "Anderson", "Thomas", "Jackson", "White", "Harris", "Martin", "Garcia", "Rodriguez", "Lewis", "Lee", "Walker"]
    return f"{random.choice(first_names)} {random.choice(last_names)}"

def generate_handle(name):
    """Generates a plausible Instagram handle based on a name."""
    clean_name = name.replace(" ", "").lower()
    options = [
        f"@{clean_name}",
        f"@{clean_name}{random.randint(10, 99)}",
        f"@{name.replace(' ', '_').lower()}",
        "MIA", # Matching some existing values
        f"@{random.choice(['draws', 'paints', 'creat'])}.{random.randint(100, 999)}",
        f"{''.join(random.choices(string.ascii_lowercase, k=random.randint(5, 12)))}" # Random handles
    ]
    return random.choice(options)

def generate_email(name):
    """Generates a plausible email address based on a name."""
    clean_name = name.lower().replace(" ", ".")
    domains = ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "aol.com"]
    return f"{clean_name}{random.choice(['', str(random.randint(1, 99))])}@{random.choice(domains)}"

def generate_address(country):
    """Generates a generic mailing address based on country."""
    street_types = ["Street", "Avenue", "Road", "Lane", "Drive", "Court"]
    city_names = ["Springfield", "Riverside", "Fairview", "Oakland", "Midtown", "Centerville", "Redwood", "Arroyo Grande", "Northfield"]

    if 'US' in country or 'United States' in country:
        # US Address format
        states = ["CA", "NY", "TX", "FL", "VT", "WA", "IL", "PA", "AZ"]
        zip_code = f"{random.randint(10000, 99999)}"
        state = random.choice(states)
        unit = f" apt {random.choice(string.ascii_uppercase)}" if random.random() < 0.3 else ""
        return f"{random.randint(1, 9999)} {random.choice(city_names)} {random.choice(street_types)}{unit}, {random.choice(city_names)} {state} {zip_code}"
    elif 'Australia' in country:
        # Australia Address format
        postcode = f"{random.randint(2000, 7999)}"
        return f"{random.randint(1, 100)} {random.choice(street_types)}, Sydney, NSW, Australia {postcode}"
    elif 'Canada' in country:
        # Canada Address format
        province_codes = ["ON", "QC", "BC", "AB"]
        postal_code_letters = string.ascii_uppercase.replace('D', '').replace('F', '').replace('I', '').replace('O', '').replace('Q', '').replace('U', '').replace('W', '').replace('Z', '')
        postal_code = f"{random.choice(postal_code_letters)}{random.randint(0, 9)}{random.choice(postal_code_letters)} {random.randint(0, 9)}{random.choice(postal_code_letters)}{random.randint(0, 9)}"
        return f"{random.randint(1, 999)} {random.choice(city_names)} {random.choice(street_types)}, {random.choice(province_codes)}, Canada, {postal_code}"
    else:
        # Generic international format
        return f"{random.randint(1, 99)} Main {random.choice(street_types)}, City, Region, {country}, {random.randint(1000, 99999)}"

def generate_phone():
    """Generates a 10-digit phone number as a float or NaN (approx. 70% present)."""
    if random.random() < 0.7:
        # Generate a large integer (10 digits) and convert to float
        return float(random.randint(1000000000, 9999999999))
    else:
        return np.nan

# --- Main Generation Logic ---

data = []
for _ in range(NUM_ROWS):
    name = generate_name()
    country = random.choice(COUNTRY_CHOICES)
    row = {
        'Timestamp': generate_timestamp(START_DATE, END_DATE),
        'Your full name': name,
        'What is your INSTAGRAM handle?': generate_handle(name),
        'What is your email?': generate_email(name),
        'Your FULL mailing address. Please include the street, city, zip code (postal code), unit number, etc. ': generate_address(country),
        'Country of Residence': country,
        'Your phone number (optional)': generate_phone(),
        'Are you willing to ship outside of your country?': random.choice(YES_NO_CHOICES),
        "In case someone isn't matched for any reason, are you willing to be paired with more than one recipient? (If you have 2 pairings, you will send 2 gifts, and receive 2 gifts).": random.choice(YES_NO_CHOICES)
    }
    data.append(row)

df_synthetic = pd.DataFrame(data)

# Save the synthetic data
output_filename = "synthetic_test_data.csv"
df_synthetic.to_csv(output_filename, index=False)

print(f"Synthetic data saved to {output_filename}")