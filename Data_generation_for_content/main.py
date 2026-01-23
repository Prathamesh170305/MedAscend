import os
import sys
from config import OUTPUT_VAULT

# Import your worker modules (We will write these next)
# Note: These imports might fail until we write the files, that's okay for now.
from modules import s1_deep_learn
# from modules import s2_revise_mode
# from modules import s3_memory_forge
# from modules import s4_exam_intel
# from modules import s5_practice_mcqs

def create_topic_folder(topic_name):
    """
    Automatically creates the subtopic folder structure.
    Example: output_vault/Cardiac_Cycle/
    """
    # Clean the name (replace spaces with underscores)
    safe_name = topic_name.strip().replace(" ", "_")
    topic_path = os.path.join(OUTPUT_VAULT, safe_name)
    diagrams_path = os.path.join(topic_path, "diagrams")
    
    # Create the folders
    os.makedirs(topic_path, exist_ok=True)
    os.makedirs(diagrams_path, exist_ok=True)
    
    print(f"📂 Created Workspace: {topic_path}")
    return topic_path, diagrams_path

def run_pipeline(topic_name, raw_text):
    print(f"\n🚀 STARTING PIPELINE FOR: {topic_name}")
    print("="*50)

    # Step 0: Create the Automatic Folder
    topic_path, diagrams_path = create_topic_folder(topic_name)

    # Step 1: Deep Learn Mode (The Foundation)
    # We pass the paths so S1 knows exactly where to save the PDF and Diagrams
    print("\n[1/5] Running Deep Learn Module...")
    try:
        deep_learn_data = s1_deep_learn.run(topic_name, raw_text, topic_path, diagrams_path)
        print("✅ Deep Learn PDF Generated.")
    except Exception as e:
        print(f"❌ Error in Deep Learn Module: {e}")
        return # Stop if the foundation fails

    # Step 2: Revise Mode (Dependent on Step 1)
    # print("\n[2/5] Running Revise Mode Module...")
    # s2_revise_mode.run(deep_learn_data, topic_path)

    # ... (Other steps will follow)

    print("\n" + "="*50)
    print(f"✨ Pipeline Finished! Check folder: {topic_path}")

if __name__ == "__main__":
    # FOR TESTING: You can run this file directly
    test_topic = "Cardiac Cycle"
    test_text = """[Paste your book text here for testing later]"""
    
    # run_pipeline(test_topic, test_text)
    print("Main.py is ready. Import modules to run.")