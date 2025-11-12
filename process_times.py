"""Process raw HHMMSS-like timestamps from a CSV file."""

from __future__ import annotations

import argparse
import csv
import importlib.util
from pathlib import Path
from typing import Iterable, List, Tuple


def _parse_time(raw: str) -> Tuple[str, int]:
    """Normalize a raw HHMMSS-like value to hh:mm:ss and total seconds."""

    normalized = raw.strip()
    padded = normalized.zfill(6)

    hours = int(padded[0:2])
    minutes = int(padded[2:4])
    seconds = int(padded[4:6])

    hhmmss = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    total_seconds = hours * 3600 + minutes * 60 + seconds

    return hhmmss, total_seconds


def _compute_rows(rows: Iterable[Tuple[str, str]]) -> List[Tuple[str, str, int, int]]:
    processed: List[Tuple[str, str, int, int]] = []
    previous_seconds: int | None = None

    for row_label, raw_time in rows:
        hhmmss, total_seconds = _parse_time(raw_time)

        if previous_seconds is None:
            delta = 0
        else:
            delta = total_seconds - previous_seconds

        processed.append((row_label, hhmmss, total_seconds, delta))
        previous_seconds = total_seconds

    return processed


def _read_input(path: Path) -> List[Tuple[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if "row" not in reader.fieldnames or "time_121_126_raw" not in reader.fieldnames:
            raise ValueError("Input CSV must contain 'row' and 'time_121_126_raw' columns")
        return [(line["row"], line["time_121_126_raw"]) for line in reader]


def _write_output(path: Path, rows: Iterable[Tuple[str, str, int, int]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["row", "hhmmss", "seconds", "delta_s"])
        for row_label, hhmmss, total_seconds, delta in rows:
            writer.writerow([row_label, hhmmss, total_seconds, delta])


def _maybe_plot(output_path: Path, rows: Iterable[Tuple[str, str, int, int]]) -> None:
    spec = importlib.util.find_spec("matplotlib")
    if spec is None:
        return

    import matplotlib.pyplot as plt  # type: ignore

    seconds = [total_seconds for _, _, total_seconds, _ in rows]
    deltas = [delta for _, _, _, delta in rows]

    plt.figure(figsize=(8, 4.5))
    plt.scatter(seconds, deltas)
    plt.xlabel("seconds")
    plt.ylabel("delta_s")
    plt.title("Delta between consecutive timestamps")
    plt.tight_layout()

    image_path = output_path.parent / "scatter.png"
    plt.savefig(image_path)
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Process raw HHMMSS-like timestamps from CSV.")
    parser.add_argument("--input", required=True, help="Path to input CSV file")
    parser.add_argument("--output", required=True, help="Path to output CSV file")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    raw_rows = _read_input(input_path)
    processed_rows = _compute_rows(raw_rows)
    _write_output(output_path, processed_rows)
    _maybe_plot(output_path, processed_rows)


if __name__ == "__main__":
    main()

