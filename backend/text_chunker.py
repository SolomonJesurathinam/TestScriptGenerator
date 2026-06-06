import sys
from pathlib import Path

def recursive_split_text(text: str, chunk_size: int, chunk_overlap: int, separators: list[str] = None) -> list[str]:
    """
    Recursively splits text into chunks of max chunk_size using a priority list of separators.
    Preserves structural borders (paragraphs, lines, sentences) and includes overlap.
    """
    if separators is None:
        # Priority: Paragraphs -> Newlines/Table rows -> Sentences -> Words -> Characters
        separators = ["\n\n", "\n", ". ", " ", ""]
        
    if len(text) <= chunk_size:
        return [text]
        
    # Find the highest priority separator present in the text
    selected_sep = separators[-1]
    for sep in separators:
        if sep in text:
            selected_sep = sep
            break
            
    # Split text by the selected separator
    if selected_sep:
        splits = text.split(selected_sep)
    else:
        splits = list(text)
        
    chunks = []
    current_chunk = []
    current_len = 0
    
    for split in splits:
        split_len = len(split)
        
        # If a single split block is larger than the chunk_size, split it recursively
        if split_len > chunk_size:
            # Flush current accumulator first
            if current_chunk:
                chunks.append(selected_sep.join(current_chunk))
                current_chunk = []
                current_len = 0
                
            # Run recursive split on the oversized segment using lower priority separators
            remaining_seps = [s for s in separators if s != selected_sep]
            sub_chunks = recursive_split_text(split, chunk_size, chunk_overlap, remaining_seps)
            chunks.extend(sub_chunks)
        else:
            # Calculate length if we add this split to current accumulator
            # Add length of the separator itself if the accumulator is not empty
            added_len = split_len + (len(selected_sep) if current_chunk else 0)
            
            if current_len + added_len > chunk_size:
                # Flush current accumulator
                if current_chunk:
                    chunks.append(selected_sep.join(current_chunk))
                
                # Build the overlap segment from the end of the current accumulator
                overlap_chunk = []
                overlap_len = 0
                for item in reversed(current_chunk):
                    item_added_len = len(item) + (len(selected_sep) if overlap_chunk else 0)
                    if overlap_len + item_added_len <= chunk_overlap:
                        overlap_chunk.insert(0, item)
                        overlap_len += item_added_len
                    else:
                        break
                current_chunk = overlap_chunk
                current_len = overlap_len
                
            current_chunk.append(split)
            current_len += split_len + (len(selected_sep) if len(current_chunk) > 1 else 0)
            
    if current_chunk:
        chunks.append(selected_sep.join(current_chunk))
        
    return chunks

def chunk_content(text: str, source_type: str, chunk_size: int = 600, chunk_overlap: int = 120) -> list[str]:
    """
    Splits text into chunks depending on its source type.
    - Jira tickets and AOM diagrams are kept as single unified chunks.
    - Guidelines/Specifications are recursively chunked with overlap.
    """
    if not text or not text.strip():
        return []
        
    source_type = source_type.lower()
    
    # 1. Jira issues and AOM JSON maps are kept as one chunk to maintain full context
    if source_type in ["jira", "aom"]:
        return [text.strip()]
        
    # 2. Guidelines (PDF, Word, TXT, Confluence) are recursively chunked
    raw_chunks = recursive_split_text(text, chunk_size, chunk_overlap)
    
    # Filter out empty or whitespace-only chunks
    return [c.strip() for c in raw_chunks if c.strip()]

if __name__ == "__main__":
    # Test execution
    test_text = (
        "Heading 1: User Login Rules\n\n"
        "Paragraph 1: All forms must validate inputs. Card numbers should be checked using Luhn algorithm. "
        "CVV must be 3 digits long for Visa/Mastercard and 4 digits for American Express. Expire date must be future.\n\n"
        "Paragraph 2: If a user enters an incorrect password more than 5 times consecutively, "
        "their account must be locked for 15 minutes. The user must receive an email notification."
    )
    
    print("--- Test Chunking (Size: 150, Overlap: 30) ---")
    chunks = chunk_content(test_text, "guideline", chunk_size=150, chunk_overlap=30)
    for i, chunk in enumerate(chunks):
        print(f"\n[Chunk {i+1} - Length: {len(chunk)}]")
        print(chunk)
        print("-" * 30)
