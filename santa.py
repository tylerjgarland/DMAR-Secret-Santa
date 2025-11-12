import csv
import random

# --- Configuration ---
FILE_PATH = "synthetic_test_data.csv"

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
    # Add more mappings as needed (e.g., UK, United Kingdom, Great Britain -> United Kingdom)
}

def normalize_country(country_name):
    """Normalizes country name to a standard format."""
    return COUNTRY_MAP.get(country_name.strip(), country_name.strip())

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
    # 1. No self-match
    if sender.name == recipient.name:
        return False
    
    # 2. Country Rule (Column H)
    # If the sender is NOT willing to ship abroad, the countries must match.
    if not sender.ships_abroad and sender.country != recipient.country:
        return False
        
    return True

def perform_matching(participants):
    """
    Performs the Secret Santa matching using a two-phase strategy,
    respecting constraints and leveraging multi-pairing.
    """
    if not participants:
        return []

    matches = []
    
    # --- PHASE 1: Attempt Perfect 1:1 Match (Everyone sends 1, receives 1) ---
    
    # Prioritize those who cannot ship abroad (more restrictive) for 1:1 matching
    senders = sorted(participants, key=lambda p: (p.ships_abroad, random.random()))
    recipients = list(participants)
    random.shuffle(recipients) 
    
    # Track available recipients (Recipients can only be matched once in Phase 1)
    available_recipients = {p.name: p for p in recipients}
    
    print("--- Phase 1: Attempting 1:1 Match ---")

    unmatched_senders = []

    for sender in senders:
        best_recipient_match = None
        
        # Check all available recipients in shuffled order
        for recipient_name in list(available_recipients.keys()):
            recipient = available_recipients[recipient_name]
            
            # Check if this recipient hasn't been paired yet AND it's a valid match
            if is_valid_match(sender, recipient):
                best_recipient_match = recipient
                break # Found a match, move to the next sender

        if best_recipient_match:
            # Commit the match
            matches.append((sender.name, best_recipient_match.name))
            sender.sent_count += 1
            best_recipient_match.received_count += 1
            
            # Remove the recipient from the available pool for 1:1 matching
            del available_recipients[best_recipient_match.name]
            
        else:
            # No valid 1:1 match found for this sender
            unmatched_senders.append(sender)
    
    print(f"Phase 1 complete. {len(matches)} initial matches created.")
    
    # --- PHASE 2: Backfill Unmatched Senders and Recipients (Using Column I) ---
    
    # Identify participants who still need to send or receive a gift
    all_participants_map = {p.name: p for p in participants}

    # Identify needed pairings:
    # 1. People who need to receive but haven't (received_count == 0)
    needed_recipients = [p for p in participants if p.received_count == 0]
    # 2. People who need to send but haven't (sent_count == 0)
    needed_senders = [p for p in participants if p.sent_count == 0]
    
    # Also check if any sender from Phase 1 failed to match (should be covered by needed_senders, but good check)
    needed_senders.extend(unmatched_senders)
    needed_senders = list(set(needed_senders)) # Deduplicate
    
    print(f"--- Phase 2: Backfill (Multi-Pairing) ---")
    print(f"People still needing to SEND: {', '.join([p.name for p in needed_senders])}")
    print(f"People still needing to RECEIVE: {', '.join([p.name for p in needed_recipients])}")
    
    # The goal is to match every person in 'needed_senders' with a person 
    # from 'needed_recipients' or, failing that, with a person who 'can_multi_pair'.
    
    # Pool of potential recipients (including those who can receive a second time)
    multi_pair_recipients_pool = needed_recipients + [p for p in participants if p.can_multi_pair and p.name not in [r.name for r in needed_recipients]]
    random.shuffle(multi_pair_recipients_pool)
    
    # Match the remaining 'needed_senders'
    for sender in needed_senders:
        # Check if the sender can multi-send (Column I)
        is_multi_sender = sender.sent_count > 0 and sender.can_multi_pair
        
        # If the sender has already sent a gift, but is in the needed_senders list, 
        # it means they are part of an incomplete loop. They must be able to multi-pair.
        if sender.sent_count > 0 and not sender.can_multi_pair:
             # This should not happen in a correctly formed system, but is a safeguard
             continue 

        best_recipient_match = None
        
        # Iterate through the pool of available multi-pair recipients
        for recipient in multi_pair_recipients_pool:
            
            # The recipient must be willing to multi-receive if they already received one gift
            if recipient.received_count > 0 and not recipient.can_multi_pair:
                continue

            # Skip if this match is already established
            if (sender.name, recipient.name) in matches:
                continue
                
            if is_valid_match(sender, recipient):
                best_recipient_match = recipient
                break

        if best_recipient_match:
            # Commit the backfill match
            matches.append((sender.name, best_recipient_match.name))
            sender.sent_count += 1
            best_recipient_match.received_count += 1
            
            # If this recipient was a 'needed_recipient' (received_count was 0), 
            # remove them from the 'needed' list so they aren't targeted again unless
            # they are also in the 'can_multi_pair' pool.
            if best_recipient_match in needed_recipients:
                needed_recipients.remove(best_recipient_match)
                
            # If the recipient can't multi-pair, remove them from the potential pool entirely
            if not best_recipient_match.can_multi_pair and best_recipient_match.received_count >= 1:
                multi_pair_recipients_pool.remove(best_recipient_match)

        else:
             # If this happens, it means there is an impossible constraint 
             # (e.g., the last unmatched person who can't ship abroad has 
             # only out-of-country people left to gift to).
             print(f"\nFATAL ERROR: Could not find a valid match for {sender.name} even with multi-pairing flexibility.")
             return []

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
            if p.sent_count == 0 or p.received_count == 0:
                status = " (ERROR: Failed to send/receive)"
                all_ok = False
            
            # Check multi-pair compliance
            if not p.can_multi_pair and (p.sent_count > 1 or p.received_count > 1):
                status = " (ERROR: Multi-paired but chose 'No')"
                all_ok = False
                
            print(f"- {name}: Sent: {p.sent_count}, Received: {p.received_count}{status}")
            
        if all_ok:
            print("\nVerification successful: Everyone sends and receives at least one gift, and all constraints were met.")
        else:
            print("\nVerification failed: Some constraints or balance requirements were not met.")
    else:
        print("Matching failed to produce any results.")
    

if __name__ == "__main__":
    main()