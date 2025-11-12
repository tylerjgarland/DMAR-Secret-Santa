import csv
import random

# --- Configuration ---
FILE_PATH = "synthetic_test_data.csv" 
# If you are using the other file, change the line above to:
# FILE_PATH = "Secret Santa TEster - Sheet1.csv"

# Column indices (0-based) based on the provided CSV header:
# Your full name (1), Country of Residence (5), Are you willing to ship outside of your country? (7)
COL_NAME = 1
COL_COUNTRY = 5
COL_SHIPS_ABROAD = 7

# Note: Column 8 (Multi-Pair) is explicitly ignored in this version.

# Mapping for normalizing country names for consistent comparison
COUNTRY_MAP = {
    # Variations of United States
    "USA": "United States",
    "US": "United States",
    "United States of America": "United States",
    "United States": "United States",
    
    # Variations of Australia
    "Australia": "Australia",
    "AUS": "Australia",
    
    # Other countries found in the sample data
    "Canada": "Canada",
    "CAN": "Canada",
    "United Kingdom": "United Kingdom",
    "UK": "United Kingdom",
    "Great Britain": "United Kingdom",
    "France": "France",
    "Germany": "Germany",
}

def normalize_country(country_name):
    """Normalizes country name to a standard format."""
    normalized = country_name.strip().upper() 
    for key, value in COUNTRY_MAP.items():
        if normalized == key.upper():
            return value
    return country_name.strip() # Return original if no match found

class Participant:
    """Represents a Secret Santa participant for 1:1 matching."""
    def __init__(self, name, country, ships_abroad):
        self.name = name.strip()
        self.country = country
        self.ships_abroad = ships_abroad
        
        # In the strict 1:1 version, counts must equal 1
        self.sent_count = 0
        self.received_count = 0

    def __repr__(self):
        return f"Participant('{self.name}', {self.country})"

def load_participants(filepath):
    """Loads and preprocesses participants from the CSV file (ignoring multi-pair column)."""
    participants = []
    try:
        with open(filepath, mode='r', encoding='utf-8') as file:
            reader = csv.reader(file)
            header = next(reader) # Skip header row

            # Find the max column index needed for safety
            max_col_index = max(COL_NAME, COL_COUNTRY, COL_SHIPS_ABROAD)
            
            for row in reader:
                # Basic check to skip empty rows
                if not any(row):
                    continue
                
                # Ensure the row is long enough
                if len(row) < max_col_index + 1:
                    continue
                    
                name = row[COL_NAME]
                country_raw = row[COL_COUNTRY]
                
                # Normalize values
                country = normalize_country(country_raw)
                ships_abroad = row[COL_SHIPS_ABROAD].strip().lower() == 'yes'

                # Only include required columns for this strict version
                participants.append(Participant(name, country, ships_abroad))
        
        if not participants:
            print("Error: No participants found in the CSV file after header.")
        return participants

    except FileNotFoundError:
        print(f"Error: The file '{filepath}' was not found.")
        return []
    except IndexError:
        print(f"Error: CSV row is missing expected data (check column indices).")
        return []
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return []

def is_valid_match(sender, recipient):
    """Checks if a match satisfies the constraints (no self-match, country rule)."""
    # 1. No self-match (check reference equality for safety)
    if sender is recipient:
        return False
    
    # 2. Country Rule (Column H)
    # If the sender is NOT willing to ship abroad, the countries must match.
    if not sender.ships_abroad and sender.country != recipient.country:
        return False
        
    return True

def perform_matching(participants):
    """
    Performs the Secret Santa matching, enforcing a strict 1:1 match.
    """
    if not participants:
        return []
    
    # A strict 1:1 match is mathematically impossible with an odd number of participants
    if len(participants) % 2 != 0:
        print(f"\nFATAL ERROR: Strict 1:1 matching requires an even number of participants. Found {len(participants)}.")
        return []


    matches = []
    
    print("--- Matching Algorithm: Strict 1:1 Greedy (No Multi-Pairing) ---")

    max_attempts = len(participants) * 5 # Fail-safe loop counter
    attempt_count = 0
    
    while True:
        # Get senders who still need to send a gift (p.sent_count == 0)
        senders_needing_match = [p for p in participants if p.sent_count == 0]
        
        if not senders_needing_match:
            break # Success: Everyone has sent exactly one gift

        if attempt_count > max_attempts:
            print("\nFATAL ERROR: Matching loop exceeded maximum attempts. Constraints are too restrictive for a 1:1 match.")
            return []
            
        # Prioritize the most constrained sender: those who can't ship abroad first.
        senders_needing_match.sort(key=lambda p: (p.ships_abroad, random.random()))
        
        sender = senders_needing_match[0] # The most constrained sender

        # --- RECIPIENT SEARCH: STRICT 1:1 ---
        
        candidates = []
        
        # Build candidate list: only recipients who have received_count == 0
        for recipient in participants:
            if recipient.received_count == 0 and is_valid_match(sender, recipient):
                # Ensure the sender hasn't already been matched to this recipient
                if (sender.name, recipient.name) not in matches:
                    candidates.append(recipient)
        
        best_recipient_match = None

        if candidates:
            # Randomly select a valid, un-matched, one-time recipient
            best_recipient_match = random.choice(candidates)
        
        # --- COMMIT MATCH ---
        if best_recipient_match:
            matches.append((sender.name, best_recipient_match.name))
            sender.sent_count += 1
            best_recipient_match.received_count += 1
            
        else:
            # This is the fatal, unsolvable constraint scenario for 1:1
            print(f"\nFATAL ERROR: Could not find a valid 1:1 match for the sender, {sender.name} (Country: {sender.country}, Ship Abroad: {'Yes' if sender.ships_abroad else 'No'}). Check your constraints or switch to a multi-pair option.")
            return []
            
        attempt_count += 1

    print(f"Matching complete in {attempt_count} iterations.")
    return matches

def main():
    participants = load_participants(FILE_PATH)
    
    if not participants:
        return
    
    print(f"Successfully loaded {len(participants)} participants.")
    print("-" * 40)
    
    # Print participant summary (multi-pair column is omitted)
    print("Participant Summary (Normalized Country, Ship Abroad (H)):")
    for p in participants:
        print(f"- {p.name.ljust(20)} | Country: {p.country.ljust(15)} | Ship Abroad: {'Yes' if p.ships_abroad else 'No'}")
    print("-" * 40)


    # Perform the matching
    final_matches = perform_matching(participants)

    print("\n" + "=" * 40)
    print("FINAL STRICT 1:1 SECRET SANTA MATCHES")
    print("=" * 40)
    
    if final_matches:
        for sender, recipient in final_matches:
            print(f"🎁 {sender} will send a gift to 🎅 {recipient}")
        print("\n" + "=" * 40)
        
        # Verify counts: MUST BE 1:1
        all_ok = True
        all_participants_map = {p.name: p for p in participants}
        print("\nVerification of Sent/Received Gifts (Must be 1:1):")
        
        for name, p in all_participants_map.items():
            status = ""
            
            if p.sent_count != 1 or p.received_count != 1:
                status = " (ERROR: Failed 1:1 match)"
                all_ok = False
            
            if status:
                print(f"- {name}: Sent: {p.sent_count}, Received: {p.received_count}{status}")
            
        if all_ok:
            print("\nVerification successful: All participants sent exactly 1 gift and received exactly 1 gift.")
        else:
            print("\nVerification failed: Not all participants achieved a strict 1:1 match. This typically happens when constraints are too restrictive.")
    else:
        print("Matching failed to produce any results.")
    

if __name__ == "__main__":
    main()