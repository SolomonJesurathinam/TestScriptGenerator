import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.generator import generate_test_scripts

def main():
    print("--- Running Test Generation for KAN-2 (Login User Story) ---")
    try:
        output = generate_test_scripts("KAN-2")
        print("\n=== GENERATED TEST CASES ===")
        print(output)
    except Exception as e:
        print("Error running generator:", e)

if __name__ == "__main__":
    main()
