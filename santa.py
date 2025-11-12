import csv
import random

# --- Configuration ---
FILE_PATH = "synthetic_test_data.csv" # Changed default to the synthetic file for the user's test case
# If you are using the other file, change the line above to:
# FILE_PATH = "Secret Santa TEster - Sheet1.csv"

# Column indices (0-based) based on the provided CSV header:
# Timestamp (0), Your full name (1), ..., Country of Residence (5), 
# Are you willing to ship outside of your country? (7), 
# In case someone isn't matched... are you willing to be paired with more than one recipient? (8)
COL_NAME = 1
COL_COUNTRY = 5
COL_SHIPS_ABROAD = 7
COL_MULTI_PAIR = 8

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
    # Convert to upper case before lookup for robustness, then use .get()
    normalized = country_name.strip().upper() 
    for key, value in COUNTRY_MAP.items():
        if normalized == key.upper():
            return value
    return country_name.strip() # Return original if no match found

class Participant:
    """Represents a Secret Santa participant."""
    def __init__(self, name, country, ships_abroad, can_multi_pair):
        self.name = name.strip()
        self.country = country
        self.ships_abroad = ships_abroad
        self.can_multi_pair = can_multi_pair
        
        # Track counts for pairing flexibility
        self.sent_count = 0
        self.received_count = 0

    def __repr__(self):
        return f"Participant('{self.name}', {self.country})"

def load_participants(filepath):
    """Loads and preprocesses participants from the CSV file."""
    participants = []
    try:
        with open(filepath, mode='r', encoding='utf-8') as file:
            reader = csv.reader(file)
            header = next(reader) # Skip header row

            for row in reader:
                # Basic check to skip empty rows
                if not any(row):
                    continue
                
                # Ensure the row is long enough before trying to access the indices
                if len(row) < max(COL_NAME, COL_COUNTRY, COL_SHIPS_ABROAD, COL_MULTI_PAIR) + 1:
                    # Skipping row due to insufficient columns
                    continue
                    
                name = row[COL_NAME]
                country_raw = row[COL_COUNTRY]
                
                # Normalize values
                country = normalize_country(country_raw)
                ships_abroad = row[COL_SHIPS_ABROAD].strip().lower() == 'yes'
                can_multi_pair = row[COL_MULTI_PAIR].strip().lower() == 'yes'

                participants.append(Participant(name, country, ships_abroad, can_multi_pair))
        
        if not participants:
            print("Error: No participants found in the CSV file after header.")
        return participants

    except FileNotFoundError:
        print(f"Error: The file '{filepath}' was not found.")
        return []
    except IndexError:
        print(f"Error: CSV row is missing expected data (check column indices).")
        print(f"Please ensure the file has at least {max(COL_NAME, COL_COUNTRY, COL_SHIPS_ABROAD, COL_MULTI_PAIR) + 1} columns.")
        return []
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return []

def is_valid_match(sender, recipient):
    """Checks if a match satisfies all constraints."""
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
    Performs the Secret Santa matching using an iterative randomized greedy approach 
    with strong priority for 1:1 matching.
    """
    if not participants:
        return []

    matches = []
    
    print("--- Matching Algorithm: Iterative Greedy (Priority-Enforced) ---")

    # The master list of participants remains static, but we dynamically track their counts.
    
    max_attempts = len(participants) * 5 # Fail-safe loop counter
    attempt_count = 0
    
    while True:
        # Get senders who still need to send a gift (p.sent_count == 0)
        senders_needing_match = [p for p in participants if p.sent_count == 0]
        
        if not senders_needing_match:
            break # Success: Everyone has sent at least one gift

        if attempt_count > max_attempts:
            print("\nFATAL ERROR: Matching loop exceeded maximum attempts. Constraints likely impossible to resolve.")
            return []
            
        # Prioritize the most constrained sender: those who can't ship abroad first.
        # Random sort is added for fairness among equal constraints.
        senders_needing_match.sort(key=lambda p: (p.ships_abroad, random.random()))
        
        sender = senders_needing_match[0] # The most constrained sender

        # --- RECIPIENT SEARCH: TWO-TIER PRIORITY ---
        
        # TIER 1: Primary Targets (must receive a gift)
        primary_candidates = []
        # TIER 2: Secondary Targets (multi-pair volunteers)
        secondary_candidates = []
        
        # Build candidate lists from all participants
        for recipient in participants:
            if not is_valid_match(sender, recipient):
                continue
            
            # Ensure the sender hasn't already been matched to this recipient
            if (sender.name, recipient.name) in matches:
                continue
                
            if recipient.received_count == 0:
                primary_candidates.append(recipient)
            elif recipient.can_multi_pair and recipient.received_count >= 1:
                secondary_candidates.append(recipient)
        
        best_recipient_match = None

        # 1. Try TIER 1: Match with someone who hasn't received a gift yet
        if primary_candidates:
            best_recipient_match = random.choice(primary_candidates)
            
        # 2. If TIER 1 failed (no valid 1:1 match), try TIER 2: Use a multi-pair volunteer
        elif secondary_candidates:
            # Randomize TIER 2 candidates to distribute the backfill load
            best_recipient_match = random.choice(secondary_candidates)
        
        # --- COMMIT MATCH ---
        if best_recipient_match:
            matches.append((sender.name, best_recipient_match.name))
            sender.sent_count += 1
            best_recipient_match.received_count += 1
            
        else:
            # This is the fatal, unsolvable constraint scenario
            print(f"\nFATAL ERROR: Could not find a valid match for the most constrained sender, {sender.name} (Country: {sender.country}, Ship Abroad: {'Yes' if sender.ships_abroad else 'No'}). No recipient meets constraints.")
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
    
    # Print participant summary
    print("Participant Summary (Normalized Country, Ship Abroad (H), Multi-Pair (I)):")
    for p in participants:
        print(f"- {p.name.ljust(20)} | Country: {p.country.ljust(15)} | Ship Abroad: {'Yes' if p.ships_abroad else 'No'} | Multi-Pair: {'Yes' if p.can_multi_pair else 'No'}")
    print("-" * 40)


    # Perform the matching
    final_matches = perform_matching(participants)

    print("\n" + "=" * 40)
    print("FINAL SECRET SANTA MATCHES")
    print("=" * 40)
    
    if final_matches:
        for sender, recipient in final_matches:
            print(f"🎁 {sender} will send a gift to 🎅 {recipient}")
        print("\n" + "=" * 40)
        
        # Verify counts for everyone
        all_ok = True
        all_participants_map = {p.name: p for p in participants}
        print("\nVerification of Sent/Received Gifts:")
        
        # Check if everyone has been matched (sends 1)
        if any(p.sent_count == 0 for p in participants):
            all_ok = False
            # Find the sender(s) who failed to send a gift (should be impossible with the loop logic)
            # print("FATAL VERIFICATION ERROR: Not everyone sent a gift.")

        # Check if everyone received at least 1 gift
        if any(p.received_count == 0 for p in participants):
             all_ok = False
             # Find the recipient(s) who failed to receive a gift
             # print("FATAL VERIFICATION ERROR: Not everyone received a gift.")

        
        for name, p in all_participants_map.items():
            status = ""
            
            # Rule 1: Everyone must send and receive at least one gift
            if p.sent_count == 0 or p.received_count == 0:
                status = " (ERROR: Failed to send/receive)"
                # all_ok flag already set above
            
            # Rule 2: Check multi-pair compliance (Column I)
            # If the person said 'No' to multi-pair, they must have exactly one of each.
            if not p.can_multi_pair and (p.sent_count > 1 or p.received_count > 1):
                status = f" (ERROR: Multi-paired but chose 'No'. Sent: {p.sent_count}, Received: {p.received_count})"
                all_ok = False
            
            # Rule 3: Balance check for those who CAN multi-pair (p.can_multi_pair == True)
            # Warning if they were used for backfilling but didn't have a perfect 1:1 balance
            if p.can_multi_pair and (p.sent_count > 1 or p.received_count > 1):
                 # Only warn if total sent != total received OR if they received more than one
                 if p.sent_count != p.received_count:
                     status = f" (Warning: Multi-paired imbalance. Sent: {p.sent_count}, Received: {p.received_count})"


            if status:
                print(f"- {name}: Sent: {p.sent_count}, Received: {p.received_count}{status}")
            
        if all_ok:
            print("\nVerification successful: Everyone sends and receives at least one gift, and all constraints were met.")
        else:
            print("\nVerification failed: Some constraints or balance requirements were not met. Review the ERROR messages above.")
    else:
        print("Matching failed to produce any results.")
    

if __name__ == "__main__":
    main()