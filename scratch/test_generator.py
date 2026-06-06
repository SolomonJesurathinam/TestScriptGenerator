import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.generator import generate_test_scripts

def main():
    print("=== GraphRAG Manual Test Script Generator Test Runner ===")
    
    # Test Ticket 1: KAN-4 (User Authentication)
    ticket_key_1 = "KAN-4"
    print(f"\n1. Generating test cases for: {ticket_key_1}...")
    try:
        output_1 = generate_test_scripts(ticket_key_1)
        
        # Save output to scratch directory
        output_path_1 = Path(__file__).resolve().parent / f"generated_test_cases_{ticket_key_1}.md"
        with open(output_path_1, "w", encoding="utf-8") as f:
            f.write(output_1)
        print(f"Success! Generated test cases saved to: {output_path_1}")
        print("\nPreview of KAN-4 generated test cases:")
        # Print first 500 characters
        print(output_1[:800])
        print("...\n" + "-"*80)
    except Exception as e:
        print(f"Error generating test cases for {ticket_key_1}: {e}")
        
    # Test Ticket 2: KAN-6 (Credit Card Payment & PCI compliance check)
    ticket_key_2 = "KAN-6"
    print(f"\n2. Generating test cases for: {ticket_key_2}...")
    try:
        output_2 = generate_test_scripts(ticket_key_2)
        
        # Save output to scratch directory
        output_path_2 = Path(__file__).resolve().parent / f"generated_test_cases_{ticket_key_2}.md"
        with open(output_path_2, "w", encoding="utf-8") as f:
            f.write(output_2)
        print(f"Success! Generated test cases saved to: {output_path_2}")
        print("\nPreview of KAN-6 generated test cases:")
        # Print first 500 characters
        print(output_2[:800])
        print("...\n" + "-"*80)
    except Exception as e:
        print(f"Error generating test cases for {ticket_key_2}: {e}")

if __name__ == "__main__":
    main()
