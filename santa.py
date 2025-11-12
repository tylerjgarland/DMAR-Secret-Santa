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
                    print(f"Skipping row due to insufficient columns: {row}")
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

def is_valid_match(sender, recipient, existing_matches):
    """Checks if a match satisfies all constraints."""
    # 1. No self-match
    if sender is recipient:
        return False
    
    # 2. Country Rule (Column H)
    # If the sender is NOT willing to ship abroad, the countries must match.
    if not sender.ships_abroad and sender.country != recipient.country:
        return False
        
    # 3. Check for immediate circular match (A->B, B->A) which is typically undesirable
    # if recipient.sent_count > 0 and (recipient.name, sender.name) in existing_matches:
    #     return False 
        
    return True

def get_available_recipients(participants, matches):
    """
    Returns a list of potential recipients, prioritized by those needing a gift (received_count == 0).
    """
    available = []
    
    # 1. Add everyone needing a first gift (Highest Priority)
    needed_recipients = [p for p in participants if p.received_count == 0]
    
    # 2. Add multi-pair volunteers who have already received one gift (Lowest Priority for backfill)
    multi_recipients = [p for p in participants if p.received_count > 0 and p.can_multi_pair]
    
    # Combine and shuffle the multi-recipients to distribute the load
    available.extend(needed_recipients)
    random.shuffle(multi_recipients)
    available.extend(multi_recipients)
    
    return available

def perform_matching(participants):
    """
    Performs the Secret Santa matching using an iterative randomized greedy approach.
    """
    if not participants:
        return []

    matches = []
    
    print("--- Matching Algorithm: Iterative Greedy ---")

    # Sort senders by strictness (No ship abroad = most restrictive, placed first)
    senders = sorted(participants, key=lambda p: (p.ships_abroad, random.random()))
    
    # Map for quick lookup during backfill cleanup
    participant_map = {p.name: p for p in participants}

    # Loop as long as there are people who still need to send a gift (sent_count < 1)
    # We use a while True loop with an escape condition to handle the dynamic nature.
    
    max_attempts = len(participants) * 5 # Fail-safe loop counter
    attempt_count = 0
    
    # The master list of recipients will be managed inside the loop for dynamic pruning
    
    while True:
        senders_needing_match = [p for p in participants if p.sent_count == 0]
        
        if not senders_needing_match:
            break # Everyone has sent at least one gift, match complete

        if attempt_count > max_attempts:
            print("\nFATAL ERROR: Matching loop exceeded maximum attempts. Constraints likely impossible to resolve.")
            return []
            
        # Re-sort senders to ensure most restrictive are prioritized in this iteration
        # Only consider those who haven't sent a gift yet.
        senders_needing_match = sorted(senders_needing_match, key=lambda p: (p.ships_abroad, random.random()))
        
        # Get the highest priority sender
        sender = senders_needing_match[0]
        
        # Build and shuffle the available recipients pool for this attempt
        search_pool = get_available_recipients(participants, matches)
        random.shuffle(search_pool) 
        
        best_recipient_match = None
        
        for recipient in search_pool:
            
            # Check if recipient has already received their maximum (1) if they are NOT multi-pair
            if recipient.received_count >= 1 and not recipient.can_multi_pair:
                continue
                
            # Check constraints and prevent same-match re-use
            if is_valid_match(sender, recipient, matches) and (sender.name, recipient.name) not in matches:
                
                # Check if this recipient is needed as a primary recipient (received_count == 0)
                # OR if the recipient is a volunteer (can_multi_pair == True)
                if recipient.received_count == 0 or recipient.can_multi_pair:
                    best_recipient_match = recipient
                    break
        
        if best_recipient_match:
            # Commit the match
            matches.append((sender.name, best_recipient_match.name))
            sender.sent_count += 1
            best_recipient_match.received_count += 1
            
            # Remove the current sender from the `senders` list if they have now sent 1 gift.
            # (No need to explicitly remove, the while loop condition handles it)
            
        else:
            # IMPOSSIBLE SCENARIO: The single most constrained sender cannot find ANY valid recipient
            print(f"\nFATAL ERROR: Could not find a valid match for the most constrained sender, {sender.name}.")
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
        for name, p in all_participants_map.items():
            status = ""
            
            # Rule 1: Everyone must send and receive at least one gift
            if p.sent_count == 0 or p.received_count == 0:
                status = " (ERROR: Failed to send/receive)"
                all_ok = False
            
            # Rule 2: Check multi-pair compliance (Column I)
            # If the person said 'No' to multi-pair, they must have exactly one of each.
            if not p.can_multi_pair and (p.sent_count > 1 or p.received_count > 1):
                status = f" (ERROR: Multi-paired but chose 'No'. Sent: {p.sent_count}, Received: {p.received_count})"
                all_ok = False
            
            # Rule 3: Balance check for those who CAN multi-pair (p.can_multi_pair == True)
            # This is not a hard error but signals imbalance if total sent != total received
            if p.can_multi_pair and p.sent_count != p.received_count:
                 # Only flag if there are leftovers from the primary 1:1 matching that require backfilling
                 if p.sent_count > 1 or p.received_count > 1:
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