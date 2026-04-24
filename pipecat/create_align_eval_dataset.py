import json
from pathlib import Path

from dotenv import load_dotenv
from langsmith import Client

load_dotenv()

DATASET_NAME = "Voice Agent Satisfaction - Align Eval"
RECORDINGS_DIR = Path(__file__).parent / "recordings"
LABELS_FILE = RECORDINGS_DIR / "labels.json"


def main():
    labels = json.loads(LABELS_FILE.read_text())

    client = Client()

    if client.has_dataset(dataset_name=DATASET_NAME):
        client.delete_dataset(dataset_name=DATASET_NAME)
        print(f"Deleted existing dataset: {DATASET_NAME}")

    dataset = client.create_dataset(
        DATASET_NAME,
        description="Human-labeled satisfaction scores for LLM judge alignment",
    )
    print(f"Created dataset: {DATASET_NAME} ({dataset.id})")

    for filename, score in labels.items():
        wav_bytes = (RECORDINGS_DIR / filename).read_bytes()
        client.create_example(
            inputs={"audio_file": filename},
            outputs={"satisfaction_score": score},
            attachments={"audio_recording": ("audio/wav", wav_bytes)},
            dataset_id=dataset.id,
        )
        print(f"  Added: {filename} → satisfaction_score={score}")

    print(f"\nDone. {len(labels)} examples uploaded to '{DATASET_NAME}'")


if __name__ == "__main__":
    main()
